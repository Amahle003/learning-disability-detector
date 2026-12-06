from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from ..assessment import DOMAINS
from ..audit import log_event
from ..decorators import role_required
from ..extensions import db
from ..forms import NoteForm, StaffForm, StatusForm
from ..models import (
    ASSESSMENT_STATUSES,
    ROLE_STUDENT,
    ROLE_SUPPORT,
    ROLES,
    Assessment,
    AuditLog,
    Referral,
    SupportNote,
    User,
)
from ..queries import latest_assessments

bp = Blueprint("support", __name__, url_prefix="/support")

RISK_ORDER = {"high": 0, "moderate": 1, "low": 2}


@bp.route("/")
@role_required(ROLE_SUPPORT)
def dashboard():
    rows = latest_assessments().all()
    stats = {
        "assessed": len(rows),
        "high": sum(1 for a in rows if a.risk_level == "high"),
        "moderate": sum(1 for a in rows if a.risk_level == "moderate"),
        "open_referrals": Referral.query.filter_by(status="open").count(),
    }
    risk = request.args.get("risk", "")
    status = request.args.get("status", "")
    if risk in RISK_ORDER:
        rows = [a for a in rows if a.risk_level == risk]
    if status in dict(ASSESSMENT_STATUSES):
        rows = [a for a in rows if a.status == status]
    rows.sort(key=lambda a: (RISK_ORDER[a.risk_level], -a.created_at.timestamp()))
    return render_template("support/dashboard.html", rows=rows, stats=stats, risk=risk, status=status)


@bp.route("/assessment/<int:assessment_id>")
@role_required(ROLE_SUPPORT)
def assessment_detail(assessment_id):
    assessment = db.get_or_404(Assessment, assessment_id)
    log_event("support_viewed_assessment", f"assessment {assessment.id}")
    db.session.commit()
    others = (
        Assessment.query.filter(Assessment.student_id == assessment.student_id, Assessment.id != assessment.id)
        .order_by(Assessment.created_at.desc())
        .all()
    )
    return render_template(
        "support/assessment.html",
        assessment=assessment,
        result=assessment.result,
        others=others,
        note_form=NoteForm(),
        status_form=StatusForm(status=assessment.status),
    )


@bp.route("/assessment/<int:assessment_id>/note", methods=["POST"])
@role_required(ROLE_SUPPORT)
def add_note(assessment_id):
    assessment = db.get_or_404(Assessment, assessment_id)
    form = NoteForm()
    if form.validate_on_submit():
        db.session.add(SupportNote(assessment_id=assessment.id, author_id=current_user.id, body=form.body.data.strip()))
        log_event("note_added", f"assessment {assessment.id}")
        db.session.commit()
        flash("Note saved.", "success")
    else:
        flash("A note can't be empty or longer than 2000 characters.", "error")
    return redirect(url_for("support.assessment_detail", assessment_id=assessment.id))


@bp.route("/assessment/<int:assessment_id>/status", methods=["POST"])
@role_required(ROLE_SUPPORT)
def set_status(assessment_id):
    assessment = db.get_or_404(Assessment, assessment_id)
    form = StatusForm()
    if form.validate_on_submit():
        assessment.status = form.status.data
        log_event("status_changed", f"assessment {assessment.id} -> {assessment.status}")
        db.session.commit()
        flash("Status updated.", "success")
    else:
        flash("Choose a valid status.", "error")
    return redirect(url_for("support.assessment_detail", assessment_id=assessment.id))


@bp.route("/referrals")
@role_required(ROLE_SUPPORT)
def referrals():
    rows = Referral.query.order_by(Referral.status.desc(), Referral.created_at.desc()).all()
    return render_template("support/referrals.html", rows=rows)


@bp.route("/referrals/<int:referral_id>/review", methods=["POST"])
@role_required(ROLE_SUPPORT)
def review_referral(referral_id):
    referral = db.get_or_404(Referral, referral_id)
    referral.status = "reviewed"
    log_event("referral_reviewed", f"referral {referral.id}")
    db.session.commit()
    flash("Referral marked as reviewed.", "success")
    return redirect(url_for("support.referrals"))


@bp.route("/staff", methods=["GET", "POST"])
@role_required(ROLE_SUPPORT)
def staff():
    form = StaffForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            form.email.errors.append("An account with this email already exists.")
        else:
            user = User(name=form.name.data.strip(), email=email, role=form.role.data)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.flush()
            log_event("staff_created", f"user {user.id} as {user.role}")
            db.session.commit()
            flash(f"Account created for {user.name}. They can log in with the password you set, and can use Forgot password if they ever lose it.", "success")
            return redirect(url_for("support.staff"))
    staff_users = User.query.filter(User.role != ROLE_STUDENT).order_by(User.role, User.name).all()
    return render_template("support/staff.html", form=form, staff_users=staff_users)


@bp.route("/audit")
@role_required(ROLE_SUPPORT)
def audit():
    entries = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(100).all()
    return render_template("support/audit.html", entries=entries)
