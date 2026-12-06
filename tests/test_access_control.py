import json

import pytest

from app.extensions import db
from app.models import Assessment
from conftest import answers_for, login


@pytest.mark.parametrize("path", ["/student/", "/lecturer/", "/support/", "/support/audit", "/student/assessment"])
def test_anonymous_users_are_sent_to_login(client, path):
    resp = client.get(path)
    assert resp.status_code == 302 and "/login" in resp.headers["Location"]


@pytest.mark.parametrize(
    "role_fixture,allowed,forbidden",
    [
        ("student", "/student/", ["/lecturer/", "/support/", "/support/staff", "/support/audit"]),
        ("lecturer", "/lecturer/", ["/student/", "/support/", "/support/staff"]),
        ("support", "/support/", ["/student/", "/lecturer/"]),
    ],
)
def test_role_matrix(request, client, role_fixture, allowed, forbidden):
    user = request.getfixturevalue(role_fixture)
    login(client, user)
    assert client.get(allowed).status_code == 200
    for path in forbidden:
        assert client.get(path).status_code == 403, path


def take(client, levels):
    resp = client.post("/student/assessment", data=answers_for(levels))
    assert resp.status_code == 302
    return int(resp.headers["Location"].rstrip("/").split("/")[-1])


def test_student_flow_saves_and_shows_result(client, student):
    login(client, student)
    aid = take(client, {"reading": 3, "writing": 3})
    page = client.get(f"/student/results/{aid}").get_data(as_text=True)
    assert "Dyslexia-type" in page and "Tips that may help" in page
    assert db.session.get(Assessment, aid).risk_level == "high"


def test_incomplete_questionnaire_is_not_saved(client, student):
    login(client, student)
    data = answers_for({})
    data.pop("maths-1")
    resp = client.post("/student/assessment", data=data)
    assert resp.status_code == 200 and "still unanswered" in resp.get_data(as_text=True)
    assert Assessment.query.count() == 0


def test_student_cannot_view_or_delete_another_students_result(client, make_user):
    alice, bob = make_user(), make_user()
    login(client, alice)
    aid = take(client, {"reading": 4})
    client.post("/logout")
    login(client, bob)
    assert client.get(f"/student/results/{aid}").status_code == 404
    assert client.post(f"/student/results/{aid}/delete").status_code == 404
    assert Assessment.query.count() == 1


def test_student_can_delete_own_result(client, student):
    login(client, student)
    aid = take(client, {})
    assert client.post(f"/student/results/{aid}/delete").status_code == 302
    assert Assessment.query.count() == 0


def test_lecturer_sees_only_shared_students_and_no_raw_scores(client, make_user, lecturer):
    shared = make_user(share=True, name="Shared Sam")
    private = make_user(share=False, name="Private Pat")
    for s in (shared, private):
        client.post("/logout")
        login(client, s)
        take(client, {"reading": 3})
    client.post("/logout")
    login(client, lecturer)

    dash = client.get("/lecturer/").get_data(as_text=True)
    assert "Shared Sam" in dash and "Private Pat" not in dash

    assert client.get(f"/lecturer/student/{private.id}").status_code == 404
    detail = client.get(f"/lecturer/student/{shared.id}").get_data(as_text=True)
    assert "Share slides and reading lists in advance" in detail
    assert "/24" not in detail  # no scores leak


def test_withdrawing_consent_hides_student_from_lecturers(client, make_user, lecturer):
    s = make_user(share=True)
    login(client, s)
    take(client, {"reading": 3})
    client.post("/student/sharing", data={})  # unticked box sends nothing
    client.post("/logout")
    login(client, lecturer)
    assert client.get(f"/lecturer/student/{s.id}").status_code == 404


def test_referral_flow(client, student, lecturer, support):
    login(client, lecturer)
    resp = client.post(
        "/lecturer/referral/new", data={"student_id": student.id, "concern": "Struggles to finish timed written tests."}
    )
    assert resp.status_code == 302
    client.post("/logout")
    login(client, support)
    assert "Struggles to finish timed" in client.get("/support/referrals").get_data(as_text=True)


def test_support_notes_status_and_audit(client, student, support):
    login(client, student)
    aid = take(client, {"attention": 4})
    client.post("/logout")
    login(client, support)

    assert "Focus and organisation" in client.get(f"/support/assessment/{aid}").get_data(as_text=True)
    client.post(f"/support/assessment/{aid}/note", data={"body": "Booked intake meeting."})
    client.post(f"/support/assessment/{aid}/status", data={"status": "in_review"})
    client.post(f"/support/assessment/{aid}/status", data={"status": "not-a-status"})  # rejected
    page = client.get(f"/support/assessment/{aid}").get_data(as_text=True)
    assert "Booked intake meeting." in page
    assert db.session.get(Assessment, aid).status == "in_review"
    audit = client.get("/support/audit").get_data(as_text=True)
    assert "support_viewed_assessment" in audit and "note_added" in audit


def test_notes_are_escaped(client, student, support):
    login(client, student)
    aid = take(client, {})
    client.post("/logout")
    login(client, support)
    client.post(f"/support/assessment/{aid}/note", data={"body": "<script>alert(1)</script>"})
    page = client.get(f"/support/assessment/{aid}").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in page and "&lt;script&gt;" in page


def test_support_can_create_staff_but_only_valid_roles(client, support):
    login(client, support)
    ok = client.post(
        "/support/staff",
        data={"name": "New Lecturer", "email": "nl@example.com", "role": "lecturer", "password": "Temp-pass-12345"},
    )
    assert ok.status_code == 302
    client.post(
        "/support/staff",
        data={"name": "Sneaky", "email": "s@example.com", "role": "student", "password": "Temp-pass-12345"},
    )
    from app.models import User
    assert User.query.filter_by(email="nl@example.com").one().role == "lecturer"
    assert User.query.filter_by(email="s@example.com").count() == 0
