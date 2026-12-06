from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from ..audit import log_event
from ..extensions import db
from ..emailer import send_email
from ..forms import ForgotPasswordForm, LoginForm, RegisterForm, ResetPasswordForm
from ..models import ROLE_STUDENT, User
from ..tokens import make_reset_token, user_from_reset_token

bp = Blueprint("auth", __name__)

# Used to burn the same CPU time when the email is unknown (avoids user enumeration by timing).
_DUMMY_HASH = generate_password_hash("not-a-real-password")


def safe_next(target):
    """Only follow same-site relative redirects (prevents open redirects)."""
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return None


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            form.email.errors.append("An account with this email already exists.")
        else:
            # Self-registration ALWAYS creates a student. Staff accounts are created by support staff.
            user = User(name=form.name.data.strip(), email=email, role=ROLE_STUDENT)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.flush()
            log_event("register", user=user)
            db.session.commit()
            flash("Your account is ready. Please log in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if user and user.active and not user.is_locked() and user.check_password(form.password.data):
            user.reset_failed_logins()
            session.clear()  # fresh session on login
            login_user(user)
            session.permanent = True
            log_event("login", user=user)
            db.session.commit()
            return redirect(safe_next(request.args.get("next")) or url_for("main.dashboard"))
        if user:
            if not user.is_locked():
                user.register_failed_login(
                    current_app.config["MAX_FAILED_LOGINS"], current_app.config["LOCKOUT_MINUTES"]
                )
                db.session.commit()
        else:
            check_password_hash(_DUMMY_HASH, form.password.data)
        # One generic message for wrong password, unknown email and locked accounts.
        flash("Email or password is incorrect, or the account is temporarily locked.", "error")
    return render_template("auth/login.html", form=form)


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    log_event("logout")
    db.session.commit()
    logout_user()
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.index"))


@bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and user.active:
            base = (current_app.config.get("APP_BASE_URL") or request.host_url).rstrip("/")
            link = base + url_for("auth.reset_password", token=make_reset_token(user))
            minutes = current_app.config["RESET_TOKEN_MINUTES"]
            send_email(
                user.email,
                "Reset your LD Detector password",
                f"Hello {user.name},\n\nUse this link to choose a new password. It works once and expires in "
                f"{minutes} minutes:\n\n{link}\n\nIf you didn't ask for this, you can ignore this email.",
            )
            log_event("password_reset_requested", user=user)
            db.session.commit()
        # Same answer whether or not the account exists, so emails can't be guessed.
        flash("If an account exists for that email, we've sent a link to reset the password.", "info")
        return redirect(url_for("auth.login"))
    return render_template("auth/forgot_password.html", form=form)


@bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    user = user_from_reset_token(token)
    if user is None:
        flash("That reset link is invalid or has expired. Please request a new one.", "error")
        return redirect(url_for("auth.forgot_password"))
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        user.reset_failed_logins()  # also unlocks an account locked by failed attempts
        log_event("password_reset_completed", user=user)
        db.session.commit()
        flash("Your password has been changed. Please log in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/reset_password.html", form=form)
