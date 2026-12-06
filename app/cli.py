import json

import click

from .assessment import QUESTIONS, classify
from .extensions import db
from .models import ROLE_LECTURER, ROLE_STUDENT, ROLE_SUPPORT, Assessment, User


def register_cli(app):
    @app.cli.command("init-db")
    def init_db():
        """Create database tables."""
        db.create_all()
        click.echo("Database ready.")

    @app.cli.command("create-support")
    @click.option("--name", prompt=True)
    @click.option("--email", prompt=True)
    @click.password_option()
    def create_support(name, email, password):
        """Create the first support-staff account (more are created in the app)."""
        email = email.strip().lower()
        if User.query.filter_by(email=email).first():
            raise click.ClickException("That email is already registered.")
        user = User(name=name.strip(), email=email, role=ROLE_SUPPORT)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f"Created support account for {email}.")

    @app.cli.command("seed-demo")
    def seed_demo():
        """DEVELOPMENT ONLY: create demo accounts and sample assessments."""
        if not (app.debug or app.testing):
            raise click.ClickException("seed-demo only runs with FLASK_DEBUG=1.")
        password = "Demo-pass-123"
        people = [
            ("Sam Support", "support@example.com", ROLE_SUPPORT),
            ("Lee Lecturer", "lecturer@example.com", ROLE_LECTURER),
            ("Ava Student", "student@example.com", ROLE_STUDENT),
            ("Noor Khan", "noor@example.com", ROLE_STUDENT),
            ("Thabo Mokoena", "thabo@example.com", ROLE_STUDENT),
            ("Priya Naidoo", "priya@example.com", ROLE_STUDENT),
        ]
        profiles = {
            "student@example.com": ({"reading": 3, "writing": 3, "maths": 1, "attention": 1, "hyperactivity": 0}, True),
            "noor@example.com": ({"reading": 1, "writing": 1, "maths": 0, "attention": 4, "hyperactivity": 3}, True),
            "thabo@example.com": ({"reading": 0, "writing": 1, "maths": 3, "attention": 1, "hyperactivity": 1}, False),
            "priya@example.com": ({"reading": 1, "writing": 0, "maths": 1, "attention": 1, "hyperactivity": 1}, False),
        }
        for name, email, role in people:
            if User.query.filter_by(email=email).first():
                continue
            user = User(name=name, email=email, role=role)
            user.set_password(password)
            db.session.add(user)
            db.session.flush()
            if email in profiles:
                levels, share = profiles[email]
                user.share_with_lecturers = share
                result = classify({q["id"]: levels[q["domain"]] for q in QUESTIONS})
                db.session.add(
                    Assessment(
                        student_id=user.id,
                        answers_json=json.dumps({q["id"]: levels[q["domain"]] for q in QUESTIONS}),
                        result_json=json.dumps(result),
                        risk_level=result["risk_level"],
                        primary_domain=result["primary_domain"],
                    )
                )
        db.session.commit()
        click.echo(f"Demo accounts created (password for all: {password}).")
