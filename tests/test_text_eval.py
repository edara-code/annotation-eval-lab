import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from analyze_text_eval import clean_span, locate, ner_scores, prf  # noqa: E402


def test_clean_span_trims_punctuation_and_possessive():
    text = "Call Dr. Lee's office."
    s = text.index("Dr.")
    assert text[slice(*clean_span(text, s, s + len("Dr. Lee's")))] == "Dr. Lee"
    t2 = "Remind me tomorrow."
    s2 = t2.index("tomorrow")
    assert t2[slice(*clean_span(t2, s2, len(t2)))] == "tomorrow"


def test_locate_uses_each_occurrence_once():
    text = "Play jazz, then more jazz."
    first = locate(text, "jazz", set())
    second = locate(text, "jazz", {first})
    assert first != second and text[slice(*second)] == "jazz"


def test_prf_known_values():
    p, r, f = prf(8, 10, 16)
    assert (p, r) == (0.8, 0.5)
    assert f == pytest.approx(2 * 0.8 * 0.5 / 1.3)
    assert prf(0, 0, 0) == (0.0, 0.0, 0.0)


def test_ner_scores_exact_partial_and_errors():
    texts = {"t1": "Weather this weekend in Seattle"}
    w = texts["t1"].index("weekend")
    tw = texts["t1"].index("this weekend")
    sea = texts["t1"].index("Seattle")
    gold = {"t1": {"entities": [(w, w + 7, "DATE"), (sea, sea + 7, "LOCATION")]}}
    pred = {"t1": {"entities": [(tw, tw + 12, "DATE"), (sea, sea + 7, "LOCATION")]}}
    per_type, rows = ner_scores(gold, pred, texts, ["t1"])
    assert per_type["LOCATION"]["exact"] == 1
    assert per_type["DATE"]["exact"] == 0 and per_type["DATE"]["partial"] == 1
    assert rows == [["t1", "weekend", "DATE", "this weekend", "DATE", "boundary"]]
