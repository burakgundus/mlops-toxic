"""Check that reference, control and intentionally shifted slices are distinct."""

import pandas as pd
import pytest

pytest.importorskip("evidently")

from entrypoint.drift_report import FEATURES, THRESHOLD, compare, demo_samples  # noqa: E402


def test_samples_are_disjoint_and_reproducible() -> None:
    validation = pd.DataFrame({"id": list(range(40)), "comment_text": ["short", "long " * 20] * 20})
    groups = demo_samples(validation, size=5)
    ids = [row_id for group in groups.values() for row_id in group["id"]]
    assert len(set(ids)) == len(ids) == 15
    assert groups["short_comments"]["comment_text"].eq("short").all()
    assert all(group.equals(groups[name]) for name, group in demo_samples(validation, 5).items())


def test_evidently_distinguishes_identical_and_shifted_distributions() -> None:
    reference = pd.DataFrame(
        {FEATURES[0]: ["1-40", "41-100", "101-250"] * 100, FEATURES[1]: [0.1, 0.5, 0.9] * 100}
    )
    shifted = reference.assign(comment_length_band="1-40")
    _, control = compare(reference.copy(), reference)
    _, distances = compare(shifted, reference)
    assert control == {feature: 0.0 for feature in FEATURES}
    assert distances[FEATURES[0]] >= THRESHOLD
    assert distances[FEATURES[1]] == 0.0
