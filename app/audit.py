from flask_login import current_user

from .extensions import db
from .models import AuditLog


def log_event(action, detail="", user=None):
    """Queue an audit entry. The caller commits the session."""
    user = user or (current_user if current_user.is_authenticated else None)
    db.session.add(AuditLog(user_id=user.id if user else None, action=action, detail=detail[:255]))
