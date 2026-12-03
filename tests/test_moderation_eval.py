import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from analyze_moderation_eval import SEVERITIES, weighted_kappa  # noqa: E402


def test_weighted_kappa_perfect_agreement_is_one():
    a = ["None", "Low", "Medium", "High", "None"]
    assert weighted_kappa(a, a, SEVERITIES) == pytest.approx(1.0)


def test_weighted_kappa_penalizes_far_errors_more():
    gold = ["None", "None", "High", "High"]
    near = ["None", "Low", "High", "Medium"]   # off by one level
    far = ["None", "High", "High", "None"]     # off by three levels
    assert weighted_kappa(gold, near, SEVERITIES) > weighted_kappa(gold, far, SEVERITIES)


def test_weighted_kappa_known_value():
    # Hand-computed: 2x2 use of the scale with one disagreement of one level
    gold = ["None", "None", "Low", "Low"]
    pred = ["None", "Low", "Low", "Low"]
    assert weighted_kappa(gold, pred, SEVERITIES) == pytest.approx(0.5)
