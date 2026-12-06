import smtplib
from email.message import EmailMessage

from flask import current_app


def send_email(to, subject, body):
    """Send a plain-text email over SMTP.

    If MAIL_SERVER isn't configured, the message is printed to the terminal in
    development (debug/testing) so you can click the link. In production without
    SMTP nothing is logged, because reset links are credentials.
    """
    cfg = current_app.config
    if not cfg.get("MAIL_SERVER"):
        if current_app.debug or current_app.testing:
            current_app.logger.warning("EMAIL (not sent, no MAIL_SERVER)\nTo: %s\nSubject: %s\n\n%s", to, subject, body)
        else:
            current_app.logger.error("Email not sent: MAIL_SERVER is not configured.")
        return False

    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = cfg["MAIL_FROM"], to, subject
    msg.set_content(body)
    try:
        with smtplib.SMTP(cfg["MAIL_SERVER"], cfg["MAIL_PORT"], timeout=10) as smtp:
            if cfg["MAIL_USE_TLS"]:
                smtp.starttls()
            if cfg.get("MAIL_USERNAME"):
                smtp.login(cfg["MAIL_USERNAME"], cfg["MAIL_PASSWORD"] or "")
            smtp.send_message(msg)
        return True
    except (OSError, smtplib.SMTPException):
        current_app.logger.exception("Could not send email")
        return False
