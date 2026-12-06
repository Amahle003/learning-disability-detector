from sqlalchemy import func

from .extensions import db
from .models import Assessment, User


def latest_assessments(only_shared=False):
    """Query returning each active student's most recent assessment."""
    latest_ids = db.session.query(func.max(Assessment.id)).group_by(Assessment.student_id)
    query = (
        Assessment.query.join(User, Assessment.student_id == User.id)
        .filter(Assessment.id.in_(latest_ids), User.active.is_(True))
    )
    if only_shared:
        query = query.filter(User.share_with_lecturers.is_(True))
    return query
