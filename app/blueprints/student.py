import json

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from ..assessment import QUESTIONS, SCALE, classify
from ..audit import log_event
from ..decorators import role_required
from ..extensions import db
from ..models import ROLE_STUDENT, Assessment

bp = Blueprint("student", __name__, url_prefix="/student")


def _own_assessment_or_404(assessment_id):
    assessment = db.session.get(Assessment, assessment_id)
    # 404 (not 403) so students can't probe which ids exist.
    if assessment is None or assessment.student_id != current_user.id:
        abort(404)
    return assessment


@bp.route("/")
@role_required(ROLE_STUDENT)
def dashboard():
    assessments = current_user.assessments.order_by(Assessment.created_at.desc()).all()
    return render_template("student/dashboard.html", assessments=assessments)


@bp.route("/assessment", methods=["GET", "POST"])
@role_required(ROLE_STUDENT)
def take_assessment():
    answers = {}
    if request.method == "POST":
        answers = {q["id"]: request.form.get(q["id"]) for q in QUESTIONS}
        try:
            result = classify(answers)
        except ValueError as exc:
            flash(str(exc), "error")
        else:
            assessment = Assessment(
                student_id=current_user.id,
                answers_json=json.dumps({k: int(v) for k, v in answers.items()}),
                result_json=json.dumps(result),
                risk_level=result["risk_level"],
                primary_domain=result["primary_domain"],
            )
            db.session.add(assessment)
            db.session.flush()
            log_event("assessment_completed", f"assessment {assessment.id}")
            db.session.commit()
            return redirect(url_for("student.result", assessment_id=assessment.id))
    return render_template("student/assessment.html", questions=QUESTIONS, scale=SCALE, answers=answers)


@bp.route("/results/<int:assessment_id>")
@role_required(ROLE_STUDENT)
def result(assessment_id):
    assessment = _own_assessment_or_404(assessment_id)
    return render_template("student/result.html", assessment=assessment, result=assessment.result)


@bp.route("/results/<int:assessment_id>/delete", methods=["POST"])
@role_required(ROLE_STUDENT)
def delete_result(assessment_id):
    assessment = _own_assessment_or_404(assessment_id)
    log_event("assessment_deleted_by_student", f"assessment {assessment.id}")
    db.session.delete(assessment)
    db.session.commit()
    flash("That result has been permanently deleted.", "success")
    return redirect(url_for("student.dashboard"))


@bp.route("/sharing", methods=["POST"])
@role_required(ROLE_STUDENT)
def sharing():
    current_user.share_with_lecturers = request.form.get("share") == "on"
    log_event("sharing_changed", "on" if current_user.share_with_lecturers else "off")
    db.session.commit()
    flash(
        "Lecturers can now see classroom strategies based on your latest result."
        if current_user.share_with_lecturers
        else "Lecturers can no longer see your results.",
        "success",
    )
    return redirect(url_for("student.dashboard"))
