from app.extensions import db
from app.models import ROLE_STUDENT, User
from conftest import PASSWORD, login


def register(client, **overrides):
    data = {
        "name": "New Student", "email": "new@example.com", "password": PASSWORD,
        "confirm": PASSWORD, "consent": "y",
    }
    data.update(overrides)
    return client.post("/register", data=data)


def test_password_is_hashed_not_stored(client):
    register(client)
    user = User.query.filter_by(email="new@example.com").one()
    assert user.password_hash != PASSWORD
    assert PASSWORD not in user.password_hash
    assert user.check_password(PASSWORD)
    assert not user.check_password("wrong")


def test_same_password_gets_different_hashes(make_user):
    a, b = make_user(), make_user()
    assert a.password_hash != b.password_hash  # per-user salt


def test_registration_always_creates_student(client):
    register(client, role="support")  # attacker tries to inject a role
    assert User.query.filter_by(email="new@example.com").one().role == ROLE_STUDENT


def test_weak_password_rejected(client):
    for pw in ["short1", "onlyletterslong", "1234567890123"]:
        register(client, password=pw, confirm=pw)
    assert User.query.count() == 0


def test_duplicate_email_rejected(client):
    register(client)
    register(client)
    assert User.query.count() == 1


def test_consent_required(client):
    client.post("/register", data={"name": "A B", "email": "a@example.com", "password": PASSWORD, "confirm": PASSWORD})
    assert User.query.count() == 0


def test_login_success_and_failure(client, student):
    assert login(client, student, "wrong").status_code == 200  # stays on page
    assert login(client, student).status_code == 302


def test_account_locks_after_repeated_failures(client, student):
    for _ in range(5):
        login(client, student, "wrong")
    resp = login(client, student)  # correct password, but locked
    assert resp.status_code == 200
    assert db.session.get(User, student.id).is_locked()


def test_successful_login_resets_counter(client, student):
    for _ in range(3):
        login(client, student, "wrong")
    login(client, student)
    assert db.session.get(User, student.id).failed_logins == 0


def test_open_redirect_is_blocked(client, student):
    resp = client.post(
        "/login?next=https://evil.example", data={"email": student.email, "password": PASSWORD}
    )
    assert resp.status_code == 302 and "evil.example" not in resp.headers["Location"]
    client.post("/logout")
    resp = client.post("/login?next=//evil.example", data={"email": student.email, "password": PASSWORD})
    assert "evil.example" not in resp.headers["Location"]


def test_logout_requires_post(client, student):
    login(client, student)
    assert client.get("/logout").status_code == 405
    assert client.post("/logout").status_code == 302
    assert client.get("/student/").status_code == 302  # logged out


def test_security_headers(client):
    resp = client.get("/")
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert "script-src 'self'" in resp.headers["Content-Security-Policy"]


def test_csrf_enforced_when_enabled():
    from app import create_app
    from app.config import TestConfig

    class Csrf(TestConfig):
        WTF_CSRF_ENABLED = True

    with create_app(Csrf).test_client() as c:
        resp = c.post("/login", data={"email": "a@b.co", "password": "x"})
        assert resp.status_code == 400


# ---------- forgot / reset password ----------
import re

from app.tokens import make_reset_token


def _sent_link(caplog):
    match = re.search(r"/reset-password/[\w\-\.]+", caplog.text)
    return match.group(0) if match else None


def test_forgot_password_gives_same_answer_for_unknown_email(client, student, caplog):
    known = client.post("/forgot-password", data={"email": student.email}, follow_redirects=True)
    unknown = client.post("/forgot-password", data={"email": "nobody@example.com"}, follow_redirects=True)
    msg = "If an account exists for that email"
    assert msg in known.get_data(as_text=True) and msg in unknown.get_data(as_text=True)


def test_reset_flow_changes_password_and_link_works_once(client, student, caplog):
    client.post("/forgot-password", data={"email": student.email})
    link = _sent_link(caplog)
    assert link, "reset link should be emailed (logged in dev/test)"

    assert client.get(link).status_code == 200
    new_pw = "Brand-new-pass-77"
    resp = client.post(link, data={"password": new_pw, "confirm": new_pw})
    assert resp.status_code == 302

    assert login(client, student, new_pw).status_code == 302  # new password works
    client.post("/logout")
    assert login(client, student, PASSWORD).status_code == 200  # old one doesn't
    # the same link can't be used again
    assert client.get(link).status_code == 302


def test_reset_rejects_weak_password_and_bad_tokens(client, student):
    token = make_reset_token(student)
    client.post(f"/reset-password/{token}", data={"password": "short", "confirm": "short"})
    assert student.check_password(PASSWORD)  # unchanged
    assert client.get("/reset-password/not-a-real-token").status_code == 302


def test_expired_token_is_rejected(client, student, app):
    token = make_reset_token(student)
    app.config["RESET_TOKEN_MINUTES"] = -1  # everything is already expired
    assert client.get(f"/reset-password/{token}").status_code == 302


def test_reset_unlocks_a_locked_account(client, student):
    for _ in range(5):
        login(client, student, "wrong")
    assert db.session.get(User, student.id).is_locked()
    token = make_reset_token(student)
    client.post(f"/reset-password/{token}", data={"password": "Another-pass-99", "confirm": "Another-pass-99"})
    assert login(client, student, "Another-pass-99").status_code == 302
