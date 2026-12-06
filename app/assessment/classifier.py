"""Automated scoring and classification.

Each of the five areas is scored out of 24 (six items x 0-4). The percentage is
mapped to a band, bands are mapped to a profile, and an overall level is derived.
The functions are pure (no database/Flask) so they are easy to unit test.
"""

from .questions import DOMAINS, MAX_PER_ITEM, QUESTIONS

BAND_LOW = "low"
BAND_MODERATE = "moderate"
BAND_ELEVATED = "elevated"

MODERATE_THRESHOLD = 35.0  # % of the maximum score
ELEVATED_THRESHOLD = 60.0

RESULT_VERSION = 1


def band_for(percent):
    if percent >= ELEVATED_THRESHOLD:
        return BAND_ELEVATED
    if percent >= MODERATE_THRESHOLD:
        return BAND_MODERATE
    return BAND_LOW


def validate_answers(answers):
    """Return answers as {question_id: int}. Raise ValueError if incomplete/invalid."""
    clean = {}
    missing = 0
    for q in QUESTIONS:
        raw = answers.get(q["id"])
        if raw is None or raw == "":
            missing += 1
            continue
        try:
            value = int(str(raw).strip())  # strict: "2.5" or 2.5 are rejected, not truncated
        except (TypeError, ValueError):
            raise ValueError("Answers must be whole numbers from 0 to 4.")
        if not 0 <= value <= MAX_PER_ITEM:
            raise ValueError("Answers must be between 0 and 4.")
        clean[q["id"]] = value
    if missing:
        noun = "question" if missing == 1 else "questions"
        raise ValueError(f"Please answer every question ({missing} {noun} still unanswered).")
    return clean


def score_domains(answers):
    scores = {}
    for key, dom in DOMAINS.items():
        ids = [q["id"] for q in QUESTIONS if q["domain"] == key]
        total = sum(answers[i] for i in ids)
        maximum = len(ids) * MAX_PER_ITEM
        percent = round(100 * total / maximum, 1)
        scores[key] = {"score": total, "max": maximum, "percent": percent, "band": band_for(percent)}
    return scores


_PROFILE_LABELS = {
    "reading": "Dyslexia-type reading and spelling difficulties",
    "writing": "Dysgraphia-type handwriting and written-expression difficulties",
    "maths": "Dyscalculia-type number and maths difficulties",
}


def _profile(domains, elevated):
    """Human-readable profile labels for elevated areas, strongest first."""
    labels = []
    adhd_done = False
    for key in sorted(elevated, key=lambda k: -domains[k]["percent"]):
        if key in _PROFILE_LABELS:
            labels.append(_PROFILE_LABELS[key])
        elif not adhd_done:
            adhd_done = True
            has_att, has_hyp = "attention" in elevated, "hyperactivity" in elevated
            if has_att and has_hyp:
                labels.append("ADHD-type combined inattention and hyperactivity/impulsivity")
            elif has_att:
                labels.append("ADHD-type inattention")
            else:
                labels.append("ADHD-type hyperactivity/impulsivity")
    return labels


def _risk_level(domains):
    elevated = [d for d in domains.values() if d["band"] == BAND_ELEVATED]
    moderate = [d for d in domains.values() if d["band"] == BAND_MODERATE]
    highest = max(d["percent"] for d in domains.values())
    if len(elevated) >= 2 or highest >= 80:
        return "high"
    if len(elevated) == 1 or len(moderate) >= 2:
        return "moderate"
    return "low"


def classify(answers):
    """Score a completed questionnaire and return a JSON-serialisable result."""
    answers = validate_answers(answers)
    domains = score_domains(answers)
    elevated = [k for k, d in domains.items() if d["band"] == BAND_ELEVATED]
    risk = _risk_level(domains)
    profile = _profile(domains, elevated)

    top_key = max(domains, key=lambda k: domains[k]["percent"])
    primary = top_key if domains[top_key]["band"] != BAND_LOW else None

    if profile:
        summary = (
            "Your answers show elevated indicators for: "
            + "; ".join(profile)
            + ". This is a screening result, not a diagnosis. A support adviser can talk "
            "through what it means and whether a formal assessment would help."
        )
    elif risk == "moderate":
        summary = (
            "Your answers show some indicators worth keeping an eye on, but no area is "
            "strongly elevated. The suggestions below may still make studying easier."
        )
    else:
        summary = (
            "No area stands out in your answers. If studying still feels harder than it "
            "should, you can talk to support staff at any time."
        )

    return {
        "version": RESULT_VERSION,
        "domains": domains,
        "elevated": elevated,
        "profile": profile,
        "primary_domain": primary,
        "risk_level": risk,
        "summary": summary,
    }
