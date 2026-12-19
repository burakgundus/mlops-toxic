"""Audit existing threat predictions and evaluate a word/character TF-IDF candidate."""

import argparse
import hashlib
import json
from pathlib import Path

import joblib
import mlflow.pyfunc
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline

from entrypoint.evaluate import (
    load_holdout,
    predict,
    read_versioned_train,
    select_threshold,
    threshold_metrics,
)
from src.config import load_config
from src.pipelines.toxic_classifier import DECISION_THRESHOLD

LABEL = "threat"
HOLDOUT_HASHES = (
    "40cd6891a0f9c33368943b1374c7efbdd1bb3b24cd8bea71429b9e8099383a70",
    "cea0ae020fdd45fccad581a30494c93b47b3af70fc9b0bec4be9a3e50ccf54cc",
)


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


def select_cutoff(truth: pd.Series, scores: pd.Series, precision_floor: float) -> float:
    precision, recall, thresholds = precision_recall_curve(truth, scores)
    eligible = np.flatnonzero((precision[:-1] >= precision_floor) & (recall[:-1] > 0))
    if not eligible.size:
        raise ValueError("No validation cutoff reaches the minimum precision.")
    best = max(eligible, key=lambda i: (recall[i], precision[i], thresholds[i]))
    return float(thresholds[best])


def audit(holdout: pd.DataFrame, baseline: pd.DataFrame) -> tuple[dict[str, object], pd.DataFrame]:
    threat = baseline[LABEL]
    missed = holdout[LABEL].eq(1) & threat.lt(DECISION_THRESHOLD)
    other_flag = baseline.drop(columns=LABEL).ge(DECISION_THRESHOLD).any(axis=1)
    bounds = [(0, 0.05), (0.05, 0.1), (0.1, 0.25), (0.25, 0.5)]
    lengths = holdout["comment_text"].str.len()
    examples = (
        holdout.loc[missed, ["id", "comment_text"]]
        .assign(score=threat, other_flag=other_flag)
        .sort_values("score")
    )
    # Save local review rows only, with no published excerpts.
    return {
        "missed": int(missed.sum()),
        "flagged_by_another_label": int((missed & other_flag).sum()),
        "unflagged_by_all_labels": int((missed & ~other_flag).sum()),
        "score_bands": {
            f"[{low}, {high})": int((missed & threat.ge(low) & threat.lt(high)).sum())
            for low, high in bounds
        },
        "median_chars_missed": float(lengths.loc[missed].median()),
        "median_chars_detected": float(
            lengths.loc[holdout[LABEL].eq(1) & threat.ge(DECISION_THRESHOLD)].median()
        ),
    }, examples


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, required=True)
    parser.add_argument("--test", type=Path, required=True)
    parser.add_argument("--test-labels", type=Path, required=True)
    parser.add_argument("--baseline", help="Existing MLflow run, model URI or artifact directory.")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    for file, expected in zip((args.test, args.test_labels), HOLDOUT_HASHES, strict=True):
        with file.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError(f"Unexpected holdout data checksum for {file.name}.")

    config = load_config()
    labels = config["labels"]
    data, md5 = read_versioned_train(args.train, labels)
    train, validation = train_test_split(data, stratify=data["toxic"], **config["split"])
    train = train.reset_index(drop=True)
    validation = validation.reset_index(drop=True)
    holdout, excluded = load_holdout(args.test, args.test_labels, data, labels)
    holdout = holdout.reset_index(drop=True)
    if args.baseline:
        baseline = mlflow.pyfunc.load_model(args.baseline)
        baseline_validation = predict(baseline, validation, labels)[LABEL]
        baseline_test_scores = predict(baseline, holdout, labels)
        baseline_run = baseline.metadata.run_id
    else:
        baseline_config = config["model"]
        vectorizer = TfidfVectorizer(
            max_features=baseline_config["max_features"],
            ngram_range=tuple(baseline_config["ngram_range"]),
            sublinear_tf=True,
            strip_accents="unicode",
            lowercase=True,
        )
        train_features = vectorizer.fit_transform(train["comment_text"].str.strip())
        val_features = vectorizer.transform(validation["comment_text"].str.strip())
        test_features = vectorizer.transform(holdout["comment_text"].str.strip())
        models = {
            label: LogisticRegression(
                C=baseline_config["C"],
                solver=baseline_config["solver"],
                max_iter=baseline_config["max_iter"],
                random_state=config["split"]["random_state"],
            ).fit(train_features, train[label])
            for label in labels
        }
        baseline_validation = pd.Series(models[LABEL].predict_proba(val_features)[:, 1])
        baseline_test_scores = pd.DataFrame(
            {label: model.predict_proba(test_features)[:, 1] for label, model in models.items()}
        )
        baseline_run = "retrained from the repository baseline configuration"
    audit_result, misses = audit(holdout, baseline_test_scores)
    fixed_validation = metrics(validation[LABEL], baseline_validation, DECISION_THRESHOLD)
    print("Baseline audit:", json.dumps(audit_result), flush=True)

    model = Pipeline(
        [
            (
                "tfidf",
                FeatureUnion(
                    [
                        (
                            "word",
                            TfidfVectorizer(
                                ngram_range=(1, 2), max_features=50000, sublinear_tf=True
                            ),
                        ),
                        (
                            "char",
                            TfidfVectorizer(
                                analyzer="char",
                                ngram_range=(3, 5),
                                max_features=50000,
                                sublinear_tf=True,
                            ),
                        ),
                    ]
                ),
            ),
            (
                "logreg",
                LogisticRegression(
                    C=4.0,
                    solver="liblinear",
                    class_weight={0: 1.0, 1: 4.0},
                    random_state=42,
                    max_iter=1000,
                ),
            ),
        ]
    )
    model.fit(train["comment_text"].str.strip(), train[LABEL])
    validation_scores = pd.Series(model.predict_proba(validation["comment_text"].str.strip())[:, 1])
    precision_floor = float(fixed_validation["precision"])
    candidate_cutoff = select_cutoff(validation[LABEL], validation_scores, precision_floor)
    baseline_cutoff = select_cutoff(validation[LABEL], baseline_validation, precision_floor)
    candidate_test = pd.Series(model.predict_proba(holdout["comment_text"].str.strip())[:, 1])
    fixed = metrics(holdout[LABEL], baseline_test_scores[LABEL], DECISION_THRESHOLD)
    candidate = metrics(holdout[LABEL], candidate_test, candidate_cutoff)
    baseline_retuned = metrics(holdout[LABEL], baseline_test_scores[LABEL], baseline_cutoff)
    report = {
        "baseline_source": baseline_run,
        "source_train_md5": md5,
        "holdout_scored": len(holdout),
        "holdout_unscored": excluded,
        "train_rows": len(train),
        "validation_rows": len(validation),
        "validation_positive": int(validation[LABEL].sum()),
        "validation_precision_floor": precision_floor,
        "validation_candidate_cutoff_metrics": metrics(
            validation[LABEL], validation_scores, candidate_cutoff
        ),
        "validation_baseline_retuned_metrics": metrics(
            validation[LABEL], baseline_validation, baseline_cutoff
        ),
        "baseline_error_audit": audit_result,
        "test_baseline_at_0_5": fixed,
        "test_baseline_validation_selected": baseline_retuned,
        "test_candidate_validation_selected": candidate,
        "test_candidate_at_0_5": metrics(holdout[LABEL], candidate_test, DECISION_THRESHOLD),
        "test_candidate_validation_f1_selected": metrics(
            holdout[LABEL], candidate_test, select_threshold(validation[LABEL], validation_scores)
        ),
        "acceptance_checks": {
            "recall_higher_than_live": candidate["recall"] > fixed["recall"],
            "precision_at_least_live": candidate["precision"] >= fixed["precision"],
            "f1_at_least_live": candidate["f1"] >= fixed["f1"],
        },
    }
    args.out.mkdir(parents=True, exist_ok=False)
    joblib.dump(
        {"pipeline": model, "threshold": candidate_cutoff}, args.out / "threat.joblib", compress=3
    )
    misses.assign(candidate_score=candidate_test).to_csv(args.out / "missed-local.csv", index=False)
    (args.out / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
