from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..assessment import DOMAINS, QUESTIONS, classify
from ..models import ROLE_LECTURER, ROLE_STUDENT

bp = Blueprint("main", __name__)

# A fixed example so the landing page can show what a result looks like.
_SAMPLE_LEVELS = {"reading": 3, "writing": 1, "maths": 2, "attention": 3, "hyperactivity": 1}
SAMPLE_RESULT = classify({q["id"]: _SAMPLE_LEVELS[q["domain"]] for q in QUESTIONS})


@bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return render_template("index.html", sample=SAMPLE_RESULT)


@bp.route("/dashboard")
@login_required
def dashboard():
    target = {ROLE_STUDENT: "student.dashboard", ROLE_LECTURER: "lecturer.dashboard"}.get(
        current_user.role, "support.dashboard"
    )
    return redirect(url_for(target))
