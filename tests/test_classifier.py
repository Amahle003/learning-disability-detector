import pytest

from app.assessment import QUESTIONS, classify
from app.assessment.classifier import band_for


def uniform(levels):
    return {q["id"]: levels.get(q["domain"], 0) for q in QUESTIONS}


def test_question_bank_shape():
    assert len(QUESTIONS) == 30
    assert len({q["id"] for q in QUESTIONS}) == 30


def test_all_never_is_low_risk():
    r = classify(uniform({}))
    assert r["risk_level"] == "low"
    assert r["profile"] == []
    assert r["primary_domain"] is None


def test_everything_very_often_is_high_with_combined_adhd():
    r = classify({q["id"]: 4 for q in QUESTIONS})
    assert r["risk_level"] == "high"
    assert set(r["elevated"]) == {"reading", "writing", "maths", "attention", "hyperactivity"}
    assert any("combined" in label for label in r["profile"])


def test_one_elevated_area_is_moderate_risk():
    r = classify(uniform({"reading": 3}))  # 75%: elevated but below the 80% "high" cut-off
    assert r["elevated"] == ["reading"]
    assert r["risk_level"] == "moderate"
    assert r["primary_domain"] == "reading"
    assert "Dyslexia" in r["profile"][0]


def test_two_elevated_areas_is_high_risk():
    r = classify(uniform({"reading": 3, "maths": 3}))
    assert r["risk_level"] == "high"


def test_attention_only_is_labelled_inattention():
    r = classify(uniform({"attention": 3}))
    assert r["profile"] == ["ADHD-type inattention"]


@pytest.mark.parametrize(
    "percent,band",
    [(0, "low"), (34.9, "low"), (35, "moderate"), (59.9, "moderate"), (60, "elevated"), (100, "elevated")],
)
def test_band_boundaries(percent, band):
    assert band_for(percent) == band


def test_missing_answers_rejected():
    answers = uniform({})
    answers.pop("reading-1")
    with pytest.raises(ValueError, match="1 question"):
        classify(answers)


@pytest.mark.parametrize("bad", [-1, 5, "abc", 2.5])
def test_invalid_values_rejected(bad):
    answers = uniform({})
    answers["maths-2"] = bad
    with pytest.raises(ValueError):
        classify(answers)


def test_scores_are_per_domain_out_of_24():
    r = classify(uniform({"writing": 2}))
    assert r["domains"]["writing"] == {"score": 12, "max": 24, "percent": 50.0, "band": "moderate"}
