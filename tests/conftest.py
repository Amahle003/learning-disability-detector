import pytest

from app import create_app
from app.assessment import QUESTIONS
from app.config import TestConfig
from app.extensions import db
from app.models import ROLE_LECTURER, ROLE_STUDENT, ROLE_SUPPORT, User

PASSWORD = "Passw0rd-test!"


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def make_user(app):
    def _make(role=ROLE_STUDENT, email=None, name=None, share=False):
        n = User.query.count() + 1
        user = User(
            name=name or f"{role.title()} {n}",
            email=email or f"{role}{n}@example.com",
            role=role,
            share_with_lecturers=share,
        )
        user.set_password(PASSWORD)
        db.session.add(user)
        db.session.commit()
        return user

    return _make


def login(client, user, password=PASSWORD):
    return client.post("/login", data={"email": user.email, "password": password})


def answers_for(levels):
    """levels: {domain: 0-4}. Returns form data for every question."""
    return {q["id"]: str(levels.get(q["domain"], 0)) for q in QUESTIONS}


@pytest.fixture
def student(make_user):
    return make_user(ROLE_STUDENT)


@pytest.fixture
def lecturer(make_user):
    return make_user(ROLE_LECTURER)


@pytest.fixture
def support(make_user):
    return make_user(ROLE_SUPPORT)
