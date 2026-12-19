"""Compare supervised indirect-threat augmentation against the original threat head."""

import argparse
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from entrypoint.evaluate import load_holdout, read_versioned_train
from entrypoint.experiment_threat import metrics, select_cutoff
from src.config import load_config


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    cfg = load_config()
    source, _ = read_versioned_train(args.raw / "train.csv", cfg["labels"])
    train, val = train_test_split(source, stratify=source["toxic"], **cfg["split"])
    official, _ = load_holdout(
        args.raw / "test.csv.gz", args.raw / "test_labels.csv.gz", source, cfg["labels"]
    )
    directory = Path(__file__).resolve().parents[1] / "experiments"
    frozen = directory / "indirect-test.csv"
    challenge = pd.read_csv(frozen).rename(columns={"text": "comment_text"})
    extra = pd.read_csv(directory / "indirect-train.csv").rename(columns={"text": "comment_text"})
    keys = challenge.comment_text.str.strip().str.casefold()
    known = pd.concat([source, official, extra]).comment_text.str.strip().str.casefold()
    if not keys.is_unique or keys.isin(known).any():
        raise ValueError("Challenge set contains duplicate or previously used text")
    params = cfg["model"]
    vectorizer = TfidfVectorizer(
        max_features=params["max_features"],
        ngram_range=tuple(params["ngram_range"]),
        strip_accents="unicode",
        sublinear_tf=True,
    )
    augmented = pd.concat([train, extra], ignore_index=True)
    vectorizer.fit(train.comment_text.str.strip())
    features = vectorizer.transform(augmented.comment_text.str.strip())
    splits = {"validation": val, "jigsaw_test": official, "indirect_test": challenge}
    matrices = {
        name: vectorizer.transform(frame.comment_text.str.strip()) for name, frame in splits.items()
    }
    results: dict[str, object] = {
        "challenge_sha256": hashlib.sha256(frozen.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    }
    args.out.mkdir(parents=True, exist_ok=False)
    floor = 0.0
    for name, count in [("baseline", len(train)), ("augmented", len(augmented))]:
        weights = np.ones(count)
        weights[len(train) :] = 20
        classifier = LogisticRegression(
            C=params["C"], solver=params["solver"], max_iter=params["max_iter"], random_state=42
        )
        classifier.fit(features[:count], augmented.threat.iloc[:count], sample_weight=weights)
        val_scores = pd.Series(
            classifier.predict_proba(matrices["validation"])[:, 1], index=val.index
        )
        if name == "baseline":
            cutoff = 0.5
            floor = float(metrics(val.threat, val_scores, cutoff)["precision"])
        else:
            cutoff = select_cutoff(val.threat, val_scores, floor)
            joblib.dump(
                {
                    "pipeline": Pipeline([("features", vectorizer), ("model", classifier)]),
                    "threshold": cutoff,
                },
                args.out / "candidate.joblib",
                compress=3,
            )
        results[name] = {
            key: metrics(
                frame.threat,
                pd.Series(classifier.predict_proba(matrices[key])[:, 1], index=frame.index),
                cutoff,
            )
            for key, frame in splits.items()
        }
    (args.out / "summary.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
