# Learning Disability Detector and Classifier System

A Flask web app that screens students for indicators of common learning difficulties
(dyslexia, dysgraphia, dyscalculia and ADHD-type attention patterns), classifies the results
automatically, and gives students, lecturers and support staff each a dashboard built around
what they need to do.

> **Important:** this is a *screening aid*, not a diagnostic tool. The questionnaire is original
> and has **not** been clinically validated. Only a qualified professional can diagnose a
> learning disability. The app says so on every results page.

![Landing page](docs/screenshots/landing.png)

## Features

- **Automated assessment and classification.** A 30-item questionnaire (5 areas x 6 items, scored 0-4) is
  scored per area, banded as low / moderate / elevated, mapped to a profile, and rolled up into an overall level.
- **Role-based dashboards**
  - **Students** take the questionnaire, see results with study tips, control who can see them, and can delete their data.
  - **Lecturers** see classroom adjustments for students who opted in (never scores or answers) and can refer a student to support.
  - **Support staff** get a prioritised caseload with filters, case notes, status tracking, referrals, staff-account management and an audit log.
- **Security by default:** password hashing, lockout, CSRF protection, strict access control, a Content Security Policy and more (see below).
- **Accessibility:** legibility-focused typefaces, a "Reading comfort" menu (larger text, extra spacing, tinted background), keyboard focus styles, skip link, and result bands that never rely on colour alone.
- **Tested:** 54 automated tests covering the classifier, authentication, and the role/permission rules.

| Student questionnaire | Student result |
|---|---|
| ![Questionnaire](docs/screenshots/questionnaire.png) | ![Result](docs/screenshots/student-result.png) |

| Support caseload | Lecturer view |
|---|---|
| ![Caseload](docs/screenshots/support-caseload.png) | ![Lecturer](docs/screenshots/lecturer-view.png) |

## Who can do what

| Action | Student | Lecturer | Support |
|---|:-:|:-:|:-:|
| Take the questionnaire, view/delete **own** results | Yes | | |
| Choose whether lecturers can see classroom adjustments | Yes | | |
| See adjustments for students who opted in (no scores) | | Yes | |
| Refer a student to support | | Yes | |
| See all answers, scores and cases; add notes; set status | | | Yes |
| Review referrals, create lecturer/support accounts, view audit log | | | Yes |

## Security practices

| Area | What the app does |
|---|---|
| Passwords | Salted hashes via Werkzeug (`scrypt`); plaintext is never stored. Minimum 10 characters, letter + number. |
| Password reset | "Forgot password?" emails a signed link that expires after 30 minutes and works once. The page gives the same answer whether or not the email exists, and a reset also unlocks a locked account. |
| Authentication | Flask-Login sessions, session reset on login, 2-hour lifetime, `HttpOnly` / `SameSite=Lax` cookies (`Secure` in production). |
| Brute-force protection | Account locks for 10 minutes after 5 failed logins; one generic error message and equalised timing so attackers can't tell which emails exist. |
| Access control | `@role_required` decorator on every protected view; owners-only checks return 404 so ids can't be probed; staff accounts can only be created by support staff, and self-registration always creates a student. |
| Privacy | Students consent at sign-up, choose lecturer sharing (off by default), and can permanently delete results. |
| Web hardening | CSRF tokens on all forms, auto-escaped templates (XSS), Content-Security-Policy, `X-Frame-Options`, `nosniff`, `no-store` caching for logged-in pages, open-redirect protection, POST-only logout. |
| Accountability | Audit log of logins, views of student cases, status changes and deletions (no IP addresses or answer content). |
| Secrets | `SECRET_KEY` comes from the environment; the app refuses to start in production with the placeholder key. |

## How classification works

1. Each of the 5 areas has 6 statements scored 0 (Never) to 4 (Very often), so each area scores out of 24.
2. Percentage bands: **low** < 35%, **moderate** 35-59%, **elevated** >= 60%.
3. Elevated areas become profile labels (reading -> dyslexia-type, writing -> dysgraphia-type, maths -> dyscalculia-type;
   attention and hyperactivity combine into ADHD-type inattentive / hyperactive / combined).
4. Overall level: **high** if two or more areas are elevated or any area is at least 80%; **moderate** if one is elevated or two are moderate; otherwise **low**.

The logic lives in [`app/assessment/classifier.py`](app/assessment/classifier.py) as pure functions, and the thresholds are constants at the top of the file.

## Getting started

Requires Python 3.10+.

```bash
git clone https://github.com/<your-username>/learning-disability-detector.git
cd learning-disability-detector

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env               # then set SECRET_KEY (see the comment inside)
flask --app run create-support     # creates the first support-staff account
flask --app run run                # http://127.0.0.1:5000
```

Want sample data to click around? With `FLASK_DEBUG=1` set (it is in `.env.example`):

```bash
flask --app run seed-demo
```

This creates `student@`, `lecturer@` and `support@example.com` (plus a few extra students) with the password `Demo-pass-123`.
**Development only. Never run it against real data.**

### Password reset emails

Without any mail settings, the reset link is printed in the terminal where the app is running (development only),
so you can copy it into your browser. To send real emails, set `MAIL_SERVER`, `MAIL_USERNAME`, `MAIL_PASSWORD`
and `MAIL_FROM` in `.env`, and set `APP_BASE_URL` to your site's address in production so links point to the right host.

### Run the tests

```bash
pytest
```

### Deploying

```bash
export SECRET_KEY=<long random value> FLASK_ENV=production
gunicorn "app:create_app()"
```

Serve it over HTTPS (the session cookie is `Secure` in production), and set `DATABASE_URL` to a
managed database such as PostgreSQL if you need more than SQLite.

## Project structure

```
app/
  assessment/     question bank + pure scoring/classification logic
  blueprints/     main, auth, student, lecturer, support routes
  templates/      Jinja templates (one folder per role)
  static/         CSS and small JS files (CSP-safe, no inline scripts)
  models.py       User, Assessment, SupportNote, Referral, AuditLog
  forms.py        Flask-WTF forms and validation
  decorators.py   role_required access control
tests/            classifier, security and access-control tests
docs/             user stories, test plan, screenshots
```

## Development approach

Built iteratively in the Agile style: user stories per role, short increments, and tests written alongside each
feature. See [`docs/user-stories-and-testing.md`](docs/user-stories-and-testing.md).

## Limitations and responsible use

- The questionnaire is a screening aid and has not been validated against clinical instruments. Before using it with real students, have it reviewed by educational psychologists or disability-support professionals.
- Results involve sensitive personal information. Check your obligations under the data-protection law that applies to you (for example POPIA in South Africa or GDPR in the EU) before storing real data, and get ethics/institutional approval where required.
- Lecturers deliberately get classroom strategies rather than scores, to reduce the risk of labelling.

## Roadmap

- Database migrations (Flask-Migrate) and PostgreSQL support
- A "change my password" page for logged-in users, optional two-factor authentication
- Pagination and CSV export on the support caseload
- Optional data-retention policy that auto-deletes old results
- Translations and additional accessibility testing with students who have lived experience

## Licence

MIT. See [`LICENSE`](LICENSE).
