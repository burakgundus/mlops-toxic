"""Train one threat-weighted candidate and compare it to a frozen model on Jigsaw."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import mlflow
import mlflow.pyfunc
import pandas as pd
from mlflow.tracking import MlflowClient
from sklearn.metrics import roc_auc_score

from entrypoint.evaluate import load_holdout, predict, read_versioned_train, threshold_metrics
from src.config import load_config
from src.pipelines import feature_eng_pipeline, training_pipeline
from src.pipelines.toxic_classifier import DECISION_THRESHOLD

THREAT_POSITIVE_WEIGHT = 4.0


def score_model(
    model: Any, holdout: pd.DataFrame, labels: list[str]
) -> dict[str, dict[str, float | int]]:
    scores = predict(model, holdout, labels)
    return {
        label: {
            **threshold_metrics(holdout[label], scores[label], DECISION_THRESHOLD),
            "support": int(holdout[label].sum()),
            "roc_auc": float(roc_auc_score(holdout[label], scores[label])),
            "false_positives": int(
                ((scores[label] >= DECISION_THRESHOLD) & holdout[label].eq(0)).sum()
            ),
        }
        for label in labels
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, required=True)
    parser.add_argument("--test", type=Path, required=True)
    parser.add_argument("--test-labels", type=Path, required=True)
    parser.add_argument("--baseline-uri", required=True, help="Frozen model version or artifact")
    parser.add_argument("--output", type=Path, required=True, help="New comparison JSON file")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("--output must be a new file")

    cfg = load_config()
    labels = cfg["labels"]
    train, checksum = read_versioned_train(args.train, labels)
    holdout, excluded = load_holdout(args.test, args.test_labels, train, labels)
    holdout = holdout.reset_index(drop=True)
    if not feature_eng_pipeline.validate(train, labels):
        raise SystemExit("Candidate training data did not pass Great Expectations.")

    mlflow.set_tracking_uri(cfg["mlflow"]["tracking_uri"])
    baseline = mlflow.pyfunc.load_model(args.baseline_uri)
    # Keep features for this experiment separate from the normal training directory.
    with TemporaryDirectory(prefix="toxic-candidate-") as features_dir:
        cfg["data"]["features_dir"] = features_dir
        feature_eng_pipeline.build_features(feature_eng_pipeline.preprocess(train), cfg)
        model_info = training_pipeline.run(cfg, threat_positive_weight=THREAT_POSITIVE_WEIGHT)

    candidate_name = f"{cfg['mlflow']['registered_model_name']}-candidate"
    candidate_uri = f"models:/{candidate_name}/{model_info.registered_model_version}"
    candidate = mlflow.pyfunc.load_model(candidate_uri)
    baseline_metrics = score_model(baseline, holdout, labels)
    candidate_metrics = score_model(candidate, holdout, labels)
    baseline_f1 = sum(item["f1"] for item in baseline_metrics.values()) / len(labels)
    candidate_f1 = sum(item["f1"] for item in candidate_metrics.values()) / len(labels)
    checks = {
        "threat_recall_improved": candidate_metrics["threat"]["recall"]
        > baseline_metrics["threat"]["recall"],
        "threat_precision_preserved": candidate_metrics["threat"]["precision"]
        >= baseline_metrics["threat"]["precision"],
        "macro_f1_preserved": candidate_f1 >= baseline_f1,
    }
    decision = "eligible_for_manual_review" if all(checks.values()) else "keep_baseline"
    test_hashes = {}
    for key, path in {"test": args.test, "test_labels": args.test_labels}.items():
        with path.open("rb") as source:
            test_hashes[key] = hashlib.file_digest(source, "sha256").hexdigest()
    report = {
        "dataset": "Jigsaw official competition test split",
        "scored_rows": len(holdout),
        "unscored_rows_excluded": excluded,
        "training_dvc_md5": checksum,
        "test_sha256": test_hashes,
        "threshold": DECISION_THRESHOLD,
        "candidate_threat_positive_weight": THREAT_POSITIVE_WEIGHT,
        "baseline": {
            "model_uri": args.baseline_uri,
            "run_id": baseline.metadata.run_id,
            "macro_f1": baseline_f1,
            "labels": baseline_metrics,
        },
        "candidate": {
            "model_uri": candidate_uri,
            "run_id": candidate.metadata.run_id,
            "macro_f1": candidate_f1,
            "labels": candidate_metrics,
        },
        "checks": checks,
        "decision": decision,
    }
    client = MlflowClient()
    client.log_dict(model_info.run_id, report, "holdout-comparison.json")
    client.set_tag(model_info.run_id, "holdout_decision", decision)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as result:
        json.dump(report, result, indent=2)
        result.write("\n")
    print(f"{decision}: {args.output}")


if __name__ == "__main__":
    main()
