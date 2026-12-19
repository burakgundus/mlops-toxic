"""Fit an isolated review classifier and quantify its false-alert cost on Jigsaw."""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import FeatureUnion, Pipeline

from entrypoint.evaluate import load_holdout, read_versioned_train, select_threshold
from entrypoint.experiment_threat import metrics
from src.config import load_config


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    directory = Path(__file__).resolve().parents[1] / "experiments"
    train = pd.read_csv(directory / "indirect-train.csv")
    test = pd.read_csv(directory / "indirect-test.csv")
    model = Pipeline(
        [
            (
                "features",
                FeatureUnion(
                    [
                        (
                            "char",
                            TfidfVectorizer(
                                analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True
                            ),
                        ),
                        ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
                    ]
                ),
            ),
            ("classifier", LogisticRegression(class_weight="balanced", C=2, random_state=42)),
        ]
    )
    folds = StratifiedKFold(n_splits=4, shuffle=True, random_state=42)
    oof = pd.Series(
        cross_val_predict(model, train.text, train.threat, cv=folds, method="predict_proba")[:, 1]
    )
    cutoff = select_threshold(train.threat, oof)
    model.fit(train.text, train.threat)
    labels = load_config()["labels"]
    source, _ = read_versioned_train(args.raw / "train.csv", labels)
    official, _ = load_holdout(
        args.raw / "test.csv.gz", args.raw / "test_labels.csv.gz", source, labels
    )
    overlap = train.text.str.strip().str.casefold()
    if pd.concat([test.text, official.comment_text]).str.strip().str.casefold().isin(overlap).any():
        raise ValueError("Text shared between training and evaluation")
    results = {"training_out_of_fold": metrics(train.threat, oof, cutoff)}
    for key, texts, truth in [
        ("indirect_test", test.text, test.threat),
        ("jigsaw_test", official.comment_text, official.threat),
    ]:
        scores = np.concatenate(
            [model.predict_proba(texts.iloc[n : n + 256])[:, 1] for n in range(0, len(texts), 256)]
        )
        results[key] = metrics(truth, pd.Series(scores, index=truth.index), cutoff)
    args.out.mkdir(parents=True, exist_ok=False)
    joblib.dump({"pipeline": model, "threshold": cutoff}, args.out / "review.joblib", compress=3)
    (args.out / "summary.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
