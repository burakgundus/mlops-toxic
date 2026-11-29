"""Evaluate a baseline pyfunc model on the labeled Jigsaw competition test set."""

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import mlflow
import numpy as np
import pandas as pd
import yaml
from sklearn.metrics import precision_recall_curve, precision_recall_fscore_support, roc_auc_score
from sklearn.model_selection import train_test_split

from src.config import load_config
from src.pipelines.toxic_classifier import DECISION_THRESHOLD

DVC_POINTER = Path(__file__).resolve().parents[1] / "data/01-raw/train.csv.dvc"


def read_versioned_train(path: Path, labels: list[str]) -> tuple[pd.DataFrame, str]:
    expected = yaml.safe_load(DVC_POINTER.read_text(encoding="utf-8"))["outs"][0]["md5"]
    with path.open("rb") as source:
        checksum = hashlib.file_digest(source, "md5").hexdigest()
        if checksum != expected:
            raise ValueError("Input MD5 does not match the versioned Jigsaw train.csv in DVC.")
        source.seek(0)
        frame = pd.read_csv(source, usecols=["id", "comment_text", *labels], dtype={"id": str})
    if frame["id"].isna().any() or not frame["id"].is_unique:
        raise ValueError("Expected one stable Jigsaw ID per row.")
    return frame, checksum


def load_holdout(
    test_path: Path, labels_path: Path, train: pd.DataFrame, labels: list[str]
) -> tuple[pd.DataFrame, int]:
    comments = pd.read_csv(test_path, usecols=["id", "comment_text"])
    targets = pd.read_csv(labels_path, usecols=["id", *labels])
    if comments["id"].isna().any() or targets["id"].isna().any():
        raise ValueError("Test IDs must be present in both input files.")
    test = comments.merge(targets, on="id", how="outer", validate="one_to_one", indicator=True)
    if not test["_merge"].eq("both").all() or test["comment_text"].isna().any():
        raise ValueError("Test comments and labels must match one-to-one by ID.")
    if test["id"].isin(train["id"]).any():
        raise ValueError("Test IDs overlap with train.csv.")
    if not test[labels].isin([-1, 0, 1]).all().all():
        raise ValueError("Unexpected Jigsaw labels. Expected -1, 0 or 1.")
    scored = test[labels].ne(-1).all(axis=1)
    if (test[labels].ne(-1).any(axis=1) != scored).any():
        raise ValueError("Expected either six scored labels or six -1 values per row.")
    return test.loc[scored].copy(), int((~scored).sum())


def threshold_metrics(
    truth: pd.Series, probabilities: pd.Series, threshold: float
) -> dict[str, float | int]:
    predicted = probabilities >= threshold
    precision, recall, f1, _ = precision_recall_fscore_support(
        truth, predicted, average="binary", zero_division=0
    )
    return {
        "threshold": threshold,
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "predicted_positive": int(predicted.sum()),
    }


def select_threshold(truth: pd.Series, probabilities: pd.Series) -> float:
    precision, recall, thresholds = precision_recall_curve(truth, probabilities)
    total = precision[:-1] + recall[:-1]
    f1 = np.divide(
        2 * precision[:-1] * recall[:-1], total, out=np.zeros_like(total), where=total != 0
    )
    # Prefer the higher threshold when candidates have the same F1.
    return float(thresholds[np.flatnonzero(f1 == f1.max())[-1]])


def predict(model: Any, comments: pd.DataFrame, labels: list[str]) -> pd.DataFrame:
    text = comments["comment_text"].str.strip().reset_index(drop=True)
    scores = model.predict(pd.DataFrame({"comment_text": text}))
    if (
        not isinstance(scores, pd.DataFrame)
        or len(scores) != len(comments)
        or set(scores.columns) != set(labels)
    ):
        raise ValueError("Expected six scores per comment from the baseline pyfunc model.")
    values = scores.to_numpy()
    if not np.isfinite(values).all() or ((values < 0) | (values > 1)).any():
        raise ValueError("Model scores must be finite and between zero and one.")
    return scores.reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-uri", required=True, help="Explicit model version or local path.")
    parser.add_argument("--test", type=Path, required=True, help="Jigsaw test.csv[.gz]")
    parser.add_argument(
        "--test-labels", type=Path, required=True, help="Jigsaw test_labels.csv[.gz]"
    )
    parser.add_argument(
        "--compare-validation-thresholds",
        action="store_true",
        help="For baseline models only. Rebuild the configured validation split to select thresholds.",
    )
    args = parser.parse_args()
    cfg = load_config()
    labels: list[str] = cfg["labels"]
    train = pd.read_csv(cfg["data"]["raw_path"], usecols=["id", "comment_text", *labels])
    if train.empty or train["id"].isna().any() or not train["id"].is_unique:
        raise ValueError("Expected unique train IDs.")
    test, excluded = load_holdout(args.test, args.test_labels, train, labels)
    mlflow.set_tracking_uri(cfg["mlflow"]["tracking_uri"])
    model = mlflow.pyfunc.load_model(args.model_uri)

    thresholds: dict[str, dict[str, float | int]] = {}
    if args.compare_validation_thresholds:
        _, validation = train_test_split(train, stratify=train["toxic"], **cfg["split"])
        validation = validation.reset_index(drop=True)
        val_scores = predict(model, validation, labels)
        for label in labels:
            cutoff = select_threshold(validation[label], val_scores[label])
            thresholds[label] = threshold_metrics(validation[label], val_scores[label], cutoff)

    test = test.reset_index(drop=True)
    test_scores = predict(model, test, labels)
    results = []
    for label in labels:
        truth = test[label]
        scores = test_scores[label]
        result = {
            "label": label,
            "support": int(truth.sum()),
            "roc_auc": float(roc_auc_score(truth, scores)),
            "fixed": threshold_metrics(truth, scores, DECISION_THRESHOLD),
        }
        if args.compare_validation_thresholds:
            result["validation_selected"] = thresholds[label]
            result["exploratory_test"] = threshold_metrics(
                truth, scores, float(thresholds[label]["threshold"])
            )
        results.append(result)

    report = {
        "model_uri": args.model_uri,
        "run_id": model.metadata.run_id,
        "dataset": "Jigsaw Toxic Comment Classification Challenge official competition test split",
        "scored_rows": len(test),
        "unscored_rows_excluded": excluded,
        "labels": results,
    }
    if args.compare_validation_thresholds:
        report["threshold_selection"] = {
            "dataset": "validation subset of train.csv",
            "split": cfg["split"],
            "stratify": "toxic",
            "criterion": "maximum per-label F1 (ties prefer higher threshold)",
        }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
