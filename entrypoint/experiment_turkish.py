"""Train and evaluate a small Turkish OffensEval Subtask A model."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline

from entrypoint.evaluate import select_threshold, threshold_metrics

SOURCE = "https://coltekin.github.io/offensive-turkish/offenseval2020-turkish.zip"
SHA256 = "7977e96255dbc9b8d14893f1b14cbe3dec53c70358503c062c5a59720ec9c2f2"
TRAIN = "offenseval-tr-training-v1/offenseval-tr-training-v1.tsv"
TEST = "offenseval-tr-testset-v1/offenseval-tr-testset-v1.tsv"
TEST_LABELS = "offenseval-tr-testset-v1/offenseval-tr-labela-v1.tsv"


def metrics(truth: pd.Series, scores: pd.Series, threshold: float) -> dict[str, float | int]:
    predicted = scores.ge(threshold)
    return {
        **threshold_metrics(truth, scores, threshold),
        "support": int(truth.sum()),
        "true_positive": int((predicted & truth.eq(1)).sum()),
        "false_positive": int((predicted & truth.eq(0)).sum()),
        "roc_auc": float(roc_auc_score(truth, scores)),
        "average_precision": float(average_precision_score(truth, scores)),
    }


def load_data(archive: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    with archive.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != SHA256:
            raise ValueError("OffensEval archive checksum mismatch.")
    with ZipFile(archive) as bundle:
        with bundle.open(f"offenseval2020-turkish/{TRAIN}") as source:
            training = pd.read_csv(source, sep="\t", quoting=csv.QUOTE_NONE, dtype={"id": str})
        with bundle.open(f"offenseval2020-turkish/{TEST}") as source:
            test = pd.read_csv(source, sep="\t", quoting=csv.QUOTE_NONE, dtype={"id": str})
        with bundle.open(f"offenseval2020-turkish/{TEST_LABELS}") as source:
            labels = pd.read_csv(source, names=["id", "subtask_a"], dtype={"id": str})
    test = test.merge(labels, on="id", how="outer", validate="one_to_one", indicator=True)
    if not test["_merge"].eq("both").all() or set(training["id"]) & set(test["id"]):
        raise ValueError("Test labels do not match or test IDs overlap with official training.")
    for frame in (training, test):
        if not frame["subtask_a"].isin(["OFF", "NOT"]).all() or frame["tweet"].isna().any():
            raise ValueError("Expected text and valid OffensEval binary labels.")
        frame["tweet"] = frame["tweet"].str.replace(r"\s+", " ", regex=True).str.strip()
        frame["offensive"] = frame["subtask_a"].eq("OFF").astype(int)
        frame["dedup_key"] = frame["tweet"].str.casefold()
    return training, test


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    official_train, test = load_data(args.archive)
    unique = official_train.drop_duplicates(subset="dedup_key")
    training, validation = train_test_split(
        unique, test_size=0.2, random_state=42, stratify=unique["offensive"]
    )
    model = Pipeline(
        [
            (
                "features",
                FeatureUnion(
                    [
                        (
                            "word",
                            TfidfVectorizer(
                                ngram_range=(1, 2), max_features=30000, sublinear_tf=True
                            ),
                        ),
                        (
                            "char",
                            TfidfVectorizer(
                                analyzer="char",
                                ngram_range=(3, 5),
                                max_features=30000,
                                sublinear_tf=True,
                            ),
                        ),
                    ]
                ),
            ),
            (
                "classifier",
                LogisticRegression(
                    C=2.0,
                    solver="liblinear",
                    class_weight="balanced",
                    max_iter=500,
                    random_state=42,
                ),
            ),
        ]
    )
    model.fit(training["tweet"], training["offensive"])
    val_scores = pd.Series(model.predict_proba(validation["tweet"])[:, 1], index=validation.index)
    cutoff = select_threshold(validation["offensive"], val_scores)
    test_scores = pd.Series(model.predict_proba(test["tweet"])[:, 1], index=test.index)
    disjoint = ~test["dedup_key"].isin(official_train["dedup_key"])
    report = {
        "source": SOURCE,
        "source_sha256": SHA256,
        "label_map": {"NOT": 0, "OFF": 1},
        "official_train_rows": len(official_train),
        "train_rows_after_dedup_and_split": len(training),
        "validation_rows": len(validation),
        "official_test_rows": len(test),
        "test_rows_overlapping_normalized_training_text": int((~disjoint).sum()),
        "validation": metrics(validation["offensive"], val_scores, cutoff),
        "official_test": metrics(test["offensive"], test_scores, cutoff),
        "disjoint_test_rows": int(disjoint.sum()),
        "disjoint_test": metrics(
            test.loc[disjoint, "offensive"], test_scores.loc[disjoint], cutoff
        ),
    }
    args.out.mkdir(parents=True, exist_ok=False)
    joblib.dump(
        {"pipeline": model, "threshold": cutoff}, args.out / "turkish-offensive.joblib", compress=3
    )
    (args.out / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
