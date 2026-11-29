"""Compare two reproducible Jigsaw validation samples with a fixed reference."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import mlflow
import pandas as pd
import yaml
from evidently import DataDefinition, Dataset, Report
from evidently.core.report import Snapshot
from evidently.metrics import ValueDrift
from sklearn.model_selection import train_test_split

from entrypoint.evaluate import predict
from src.config import load_config

SAMPLE_SIZE = 1000
SAMPLE_SEED = 42
SHORT_COMMENT_LIMIT = 40
METHOD = "jensenshannon"
THRESHOLD = 0.3
LENGTH_BANDS = ["1-40", "41-100", "101-250", "251-1000", "1001+"]
FEATURES = ("comment_length_band", "toxic_score")
DVC_POINTER = Path(__file__).resolve().parents[1] / "data/01-raw/train.csv.dvc"


def read_source(path: Path) -> tuple[pd.DataFrame, str]:
    expected = yaml.safe_load(DVC_POINTER.read_text(encoding="utf-8"))["outs"][0]["md5"]
    with path.open("rb") as source:
        checksum = hashlib.file_digest(source, "md5").hexdigest()
        if checksum != expected:
            raise ValueError("Input MD5 does not match the versioned Jigsaw train.csv in DVC.")
        source.seek(0)
        frame = pd.read_csv(source, usecols=["id", "comment_text", "toxic"], dtype={"id": str})
    if frame["id"].isna().any() or not frame["id"].is_unique:
        raise ValueError("Expected one stable Jigsaw ID per row.")
    return frame, checksum


def demo_samples(validation: pd.DataFrame, size: int = SAMPLE_SIZE) -> dict[str, pd.DataFrame]:
    shuffled = (
        validation.dropna(subset=["comment_text"])
        .assign(comment_text=lambda frame: frame["comment_text"].str.strip())
        .loc[lambda frame: frame["comment_text"].ne("")]
        .sample(frac=1, random_state=SAMPLE_SEED)
    )
    reference = shuffled.iloc[:size]
    control = shuffled.iloc[size : 2 * size]
    remainder = shuffled.iloc[2 * size :]
    shifted = remainder.loc[remainder["comment_text"].str.len() <= SHORT_COMMENT_LIMIT].head(size)
    groups = {"reference": reference, "control": control, "short_comments": shifted}
    if any(len(group) != size for group in groups.values()):
        raise ValueError("Validation data has too few eligible comments for the three samples.")
    return groups


def compare(current: pd.DataFrame, reference: pd.DataFrame) -> tuple[Snapshot, dict[str, float]]:
    definition = DataDefinition(categorical_columns=[FEATURES[0]], numerical_columns=[FEATURES[1]])
    report = Report(
        [ValueDrift(column=name, method=METHOD, threshold=THRESHOLD) for name in FEATURES]
    ).run(
        current_data=Dataset.from_pandas(current, data_definition=definition),
        reference_data=Dataset.from_pandas(reference, data_definition=definition),
    )
    distances = {
        metric["config"]["column"]: float(metric["value"]) for metric in report.dict()["metrics"]
    }
    if set(distances) != set(FEATURES) or not all(math.isfinite(v) for v in distances.values()):
        raise ValueError("Evidently must report a finite distance for both monitored features.")
    return report, distances


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, required=True, help="DVC-versioned Jigsaw train.csv")
    parser.add_argument("--model-uri", required=True, help="Exact MLflow model version or artifact")
    parser.add_argument(
        "--output", type=Path, required=True, help="New directory for HTML and JSON"
    )
    args = parser.parse_args()
    if args.output.exists():
        parser.error("--output must be a new directory")

    config = load_config()
    source, checksum = read_source(args.train)
    _, validation = train_test_split(source, stratify=source["toxic"], **config["split"])
    groups = demo_samples(validation)
    mlflow.set_tracking_uri(config["mlflow"]["tracking_uri"])
    model = mlflow.pyfunc.load_model(args.model_uri)
    frames: dict[str, pd.DataFrame] = {}
    samples = {}
    for name, group in groups.items():
        lengths = group["comment_text"].str.len().reset_index(drop=True)
        frames[name] = pd.DataFrame(
            {
                FEATURES[0]: pd.cut(
                    lengths, bins=[0, 40, 100, 250, 1000, float("inf")], labels=LENGTH_BANDS
                ).astype(str),
                FEATURES[1]: predict(model, group, config["labels"])["toxic"],
            }
        )
        samples[name] = {
            "rows": len(group),
            "ids_sha256": hashlib.sha256("\n".join(group["id"]).encode()).hexdigest(),
            "median_characters": float(lengths.median()),
        }

    args.output.mkdir(parents=True)
    comparisons = {}
    for name in ("control", "short_comments"):
        report, distances = compare(frames[name], frames["reference"])
        report.save_html(str(args.output / f"{name}.html"))
        drifted = [feature for feature, distance in distances.items() if distance >= THRESHOLD]
        comparisons[name] = {
            "distances": distances,
            "drifted_features": drifted,
            "status": "review_required" if drifted else "within_threshold",
        }
    summary = {
        "source": "Jigsaw train.csv validation subset",
        "source_dvc_md5": checksum,
        "validation_rows": len(validation),
        "split": config["split"],
        "sample_seed": SAMPLE_SEED,
        "short_comment_limit": SHORT_COMMENT_LIMIT,
        "model_uri": args.model_uri,
        "model_run_id": model.metadata.run_id,
        "method": METHOD,
        "distance_threshold": THRESHOLD,
        "samples": samples,
        "comparisons": comparisons,
    }
    output = json.dumps(summary, indent=2)
    (args.output / "summary.json").write_text(output + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
