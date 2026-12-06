import json
from datetime import datetime, timedelta, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager

ROLE_STUDENT = "student"
ROLE_LECTURER = "lecturer"
ROLE_SUPPORT = "support"
ROLES = (ROLE_STUDENT, ROLE_LECTURER, ROLE_SUPPORT)

ASSESSMENT_STATUSES = [
    ("new", "New"),
    ("in_review", "In review"),
    ("support_plan", "Support plan in place"),
    ("closed", "Closed"),
]


def utcnow():
    """Naive UTC timestamp (SQLite stores naive datetimes)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(254), unique=True, index=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=ROLE_STUDENT)
    active = db.Column(db.Boolean, nullable=False, default=True)
    # Student consent: lets lecturers see classroom strategies (never raw answers/scores)
    share_with_lecturers = db.Column(db.Boolean, nullable=False, default=False)
    failed_logins = db.Column(db.Integer, nullable=False, default=0)
    locked_until = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    @property
    def is_active(self):  # Flask-Login hook
        return self.active

    # --- password handling: only a salted hash is ever stored ---
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    # --- lockout ---
    def is_locked(self):
        return self.locked_until is not None and self.locked_until > utcnow()

    def register_failed_login(self, max_attempts, lockout_minutes):
        self.failed_logins = (self.failed_logins or 0) + 1
        if self.failed_logins >= max_attempts:
            self.locked_until = utcnow() + timedelta(minutes=lockout_minutes)
            self.failed_logins = 0

    def reset_failed_logins(self):
        self.failed_logins = 0
        self.locked_until = None


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class Assessment(db.Model):
    __tablename__ = "assessments"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    answers_json = db.Column(db.Text, nullable=False)
    result_json = db.Column(db.Text, nullable=False)
    risk_level = db.Column(db.String(10), nullable=False, index=True)
    primary_domain = db.Column(db.String(20), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="new")

    student = db.relationship(
        "User", backref=db.backref("assessments", lazy="dynamic", cascade="all, delete-orphan")
    )
    notes = db.relationship(
        "SupportNote",
        backref="assessment",
        cascade="all, delete-orphan",
        order_by="SupportNote.created_at.desc()",
    )

    @property
    def result(self):
        return json.loads(self.result_json)

    @property
    def status_label(self):
        return dict(ASSESSMENT_STATUSES).get(self.status, self.status)


class SupportNote(db.Model):
    __tablename__ = "support_notes"

    id = db.Column(db.Integer, primary_key=True)
    assessment_id = db.Column(db.Integer, db.ForeignKey("assessments.id"), nullable=False, index=True)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    author = db.relationship("User")


class Referral(db.Model):
    """A lecturer's concern about a student, routed to support staff."""

    __tablename__ = "referrals"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    lecturer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    concern = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(10), nullable=False, default="open")  # open | reviewed
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    student = db.relationship("User", foreign_keys=[student_id])
    lecturer = db.relationship("User", foreign_keys=[lecturer_id])


class AuditLog(db.Model):
    """Who did what, and when. No IP addresses or answer content are stored."""

    __tablename__ = "audit_log"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    action = db.Column(db.String(60), nullable=False)
    detail = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    user = db.relationship("User")
