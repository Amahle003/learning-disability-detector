# User stories, testing and feedback

## User needs (by role)

| Role | Need | Design response |
|---|---|---|
| Student | Understand how I learn without feeling labelled | Plain-language questionnaire, non-alarming result colours, study tips, "not a diagnosis" wording |
| Student | Control who sees my information | Consent at sign-up, lecturer sharing off by default, delete-my-result button |
| Student | Use it comfortably if reading is hard | Legibility typefaces, "Reading comfort" menu, short statements, progress counter |
| Lecturer | Know what adjustments would help a student | Classroom strategies per flagged area (no scores or answers) |
| Lecturer | Raise a concern without diagnosing | Referral form that asks for observations |
| Support staff | Focus on the students who need help first | Caseload sorted by level, filters, status tracking |
| Support staff | Keep a record and stay accountable | Case notes, referrals queue, audit log |

## User stories and acceptance criteria

| ID | Story | Acceptance criteria | Covered by |
|---|---|---|---|
| S1 | As a student, I can register and log in | Weak passwords rejected; duplicate emails rejected; consent required | `test_security.py` |
| S2 | As a student, I can complete the questionnaire and see results | All 30 answers required; result shows bands, summary and tips | `test_access_control.py::test_student_flow...`, `test_classifier.py` |
| S3 | As a student, I can control sharing and delete results | Sharing off by default; deleting removes the record; can't touch others' results | `test_access_control.py` |
| L1 | As a lecturer, I see adjustments for students who opted in | Unshared students are hidden (404); no scores in the page | `test_access_control.py::test_lecturer_sees_only_shared...` |
| L2 | As a lecturer, I can refer a student | Referral appears in the support queue | `test_access_control.py::test_referral_flow` |
| P1 | As support staff, I can triage and manage cases | Sorted by level; notes saved and escaped; invalid status rejected | `test_access_control.py` |
| P2 | As support staff, I can create staff accounts | Only lecturer/support roles can be created | `test_access_control.py` |
| S4 | As any user, I can reset a forgotten password | Same message for unknown emails; link expires and works once; weak passwords rejected; reset unlocks the account | `test_security.py` |
| X1 | As the institution, I want data protected | Hashing, lockout, CSRF, role matrix, headers | `test_security.py`, `test_access_control.py` |

## Suggested iterations

1. **Foundations:** models, registration/login, password hashing.
2. **Assessment:** question bank, classifier, student dashboard and results.
3. **Roles:** lecturer and support dashboards, consent-based sharing, referrals.
4. **Hardening:** lockout, CSRF, CSP, audit log, access-control tests.
5. **Feedback round:** usability changes from real users (below).

## Testing approach

- **Unit tests** for the scoring and classification logic (boundaries, invalid input).
- **Integration tests** with Flask's test client for authentication, each role's pages and the permission matrix.
- **Manual QA checklist:** keyboard-only navigation, 200% zoom, mobile width, each "Reading comfort" option, and screen-reader spot checks.

Run everything with `pytest`.

## Feedback log (fill this in with real feedback)

Record real feedback from the people who try the app, and what you changed because of it.

| Date | Who (role) | Feedback | Change made |
|---|---|---|---|
|  |  |  |  |
