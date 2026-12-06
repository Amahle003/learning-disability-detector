import re

from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError

from .models import ASSESSMENT_STATUSES, ROLE_LECTURER, ROLE_SUPPORT


def strong_password(_form, field):
    pw = field.data or ""
    if not (re.search(r"[A-Za-z]", pw) and re.search(r"\d", pw)):
        raise ValidationError("Use at least one letter and one number.")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=254)])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Log in")


class RegisterForm(FlaskForm):
    name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=254)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=10, max=128), strong_password])
    confirm = PasswordField(
        "Confirm password", validators=[DataRequired(), EqualTo("password", message="Passwords must match.")]
    )
    consent = BooleanField(
        "I understand this is a screening tool, not a diagnosis, and I agree to my answers and results being stored.",
        validators=[DataRequired(message="Please tick the box to continue.")],
    )
    submit = SubmitField("Create account")


class StaffForm(FlaskForm):
    name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=254)])
    role = SelectField("Role", choices=[(ROLE_LECTURER, "Lecturer"), (ROLE_SUPPORT, "Support staff")])
    password = PasswordField(
        "Password", validators=[DataRequired(), Length(min=10, max=128), strong_password]
    )
    submit = SubmitField("Create staff account")


class ReferralForm(FlaskForm):
    student_id = SelectField("Student", coerce=int, validators=[DataRequired()])
    concern = TextAreaField(
        "What have you noticed?", validators=[DataRequired(), Length(min=10, max=1000)]
    )
    submit = SubmitField("Send referral")


class NoteForm(FlaskForm):
    body = TextAreaField("Add a note", validators=[DataRequired(), Length(max=2000)])
    submit = SubmitField("Save note")


class StatusForm(FlaskForm):
    status = SelectField("Status", choices=ASSESSMENT_STATUSES)
    submit = SubmitField("Update status")


class ForgotPasswordForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=254)])
    submit = SubmitField("Send reset link")


class ResetPasswordForm(FlaskForm):
    password = PasswordField("New password", validators=[DataRequired(), Length(min=10, max=128), strong_password])
    confirm = PasswordField(
        "Confirm new password", validators=[DataRequired(), EqualTo("password", message="Passwords must match.")]
    )
    submit = SubmitField("Save new password")
