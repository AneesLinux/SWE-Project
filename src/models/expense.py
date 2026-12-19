from datetime import datetime, timezone, date as date_type
from models import db


def _utcnow():
    return datetime.now(timezone.utc)


def _today():
    return datetime.now(timezone.utc).date()


class Expense(db.Model):
    __tablename__ = 'expenses'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)  # Food, Transport, Bills, Shopping, Other
    date = db.Column(db.Date, nullable=False, default=_today)
    notes = db.Column(db.String(255), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    group_id = db.Column(db.Integer, nullable=True, default=None)  # NULL = Personal Expense
    created_at = db.Column(db.DateTime, default=_utcnow)