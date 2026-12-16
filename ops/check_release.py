"""Check the pinned revision and a repeatable moderation request."""

import argparse
import json
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_url")
    parser.add_argument("revision")
    parser.add_argument("--wait", type=int, default=300, help="Readiness deadline in seconds")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    deadline = time.monotonic() + args.wait
    observed_revision = None
    while time.monotonic() < deadline:
        try:
            with urlopen(base + "/ready", timeout=10) as response:
                observed_revision = response.headers.get("X-Source-Revision")
                status = json.load(response)
                if status["model_loaded"] and observed_revision == args.revision:
                    break
        except (OSError, URLError, ValueError, KeyError):
            pass
        time.sleep(5)
    else:
        raise SystemExit(
            f"Revision {args.revision} never became ready. Observed {observed_revision}."
        )

    root = Path(__file__).resolve().parents[1]
    sample = (root / "examples/ornek-yorumlar.json").read_bytes()
    baseline = json.loads((root / "docs/evidence/panel-demo.json").read_text(encoding="utf-8"))
    request = Request(
        base + "/predict/batch",
        data=sample,
        headers={"Content-Type": "application/json"},
    )
    with urlopen(base + "/", timeout=10) as response:
        if b"Yorum analizi" not in response.read():
            raise SystemExit("Moderation panel was not served.")
    with urlopen(request, timeout=20) as response:
        observed = json.load(response)["results"]
    if observed != baseline["results"]:
        raise SystemExit("Sample predictions differ from the pinned model baseline.")
    for text, flagged in [("Yardımın için teşekkürler.", False), ("Sen tam bir aptalsın.", True)]:
        probe = Request(
            base + "/predict/tr",
            data=json.dumps({"text": text}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(probe, timeout=20) as response:
            result = json.load(response)
        if (
            not 0 <= result["offensive_score"] <= 1
            or not 0.5336 < result["threshold"] < 0.5337
            or result["flagged"] is not flagged
        ):
            raise SystemExit("Turkish pilot smoke prediction failed.")
    print(f"Revision {args.revision} ready: panel and all {len(observed)} predictions verified.")


if __name__ == "__main__":
    main()
