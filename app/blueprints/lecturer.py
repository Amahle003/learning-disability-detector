from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user

from ..assessment import DOMAINS
from ..audit import log_event
from ..decorators import role_required
from ..extensions import db
from ..forms import ReferralForm
from ..models import ROLE_LECTURER, ROLE_STUDENT, Assessment, Referral, User
from ..queries import latest_assessments

bp = Blueprint("lecturer", __name__, url_prefix="/lecturer")


@bp.route("/")
@role_required(ROLE_LECTURER)
def dashboard():
    # Only students who ticked "share with lecturers".
    shared = latest_assessments(only_shared=True).order_by(User.name).all()
    referrals = (
        Referral.query.filter_by(lecturer_id=current_user.id).order_by(Referral.created_at.desc()).limit(20).all()
    )
    return render_template("lecturer/dashboard.html", shared=shared, referrals=referrals)


@bp.route("/student/<int:student_id>")
@role_required(ROLE_LECTURER)
def student_detail(student_id):
    assessment = latest_assessments(only_shared=True).filter(Assessment.student_id == student_id).first_or_404()
    result = assessment.result
    # Lecturers get strategies for flagged areas only; raw answers and scores are not passed to the template.
    areas = [k for k, d in result["domains"].items() if d["band"] in ("elevated", "moderate")]
    areas.sort(key=lambda k: -result["domains"][k]["percent"])
    log_event("lecturer_viewed_student", f"student {student_id}")
    db.session.commit()
    return render_template(
        "lecturer/student.html",
        student=assessment.student,
        assessment=assessment,
        profile=result["profile"],
        areas=[(k, DOMAINS[k], result["domains"][k]["band"]) for k in areas],
    )


@bp.route("/referral/new", methods=["GET", "POST"])
@role_required(ROLE_LECTURER)
def new_referral():
    form = ReferralForm()
    students = User.query.filter_by(role=ROLE_STUDENT, active=True).order_by(User.name).all()
    form.student_id.choices = [(s.id, f"{s.name} ({s.email})") for s in students]
    if form.validate_on_submit():
        referral = Referral(
            student_id=form.student_id.data, lecturer_id=current_user.id, concern=form.concern.data.strip()
        )
        db.session.add(referral)
        db.session.flush()
        log_event("referral_created", f"referral {referral.id}")
        db.session.commit()
        flash("Referral sent to support staff.", "success")
        return redirect(url_for("lecturer.dashboard"))
    return render_template("lecturer/referral_form.html", form=form)
