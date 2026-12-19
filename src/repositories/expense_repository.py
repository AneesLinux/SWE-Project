"""ExpenseRepository — all Expense-related SQLAlchemy queries in one place.

Controllers call these methods instead of building queries inline.
(Repository Pattern, bonus 1C)
"""

from models import db
from models.expense import Expense


class ExpenseRepository:

    @staticmethod
    def get_by_id(expense_id):
        """Return an Expense by primary key, or None."""
        return db.session.get(Expense, expense_id)

    @staticmethod
    def get_personal_by_user(user_id):
        """Return all personal (non-group) expenses for a user, newest first."""
        return Expense.query.filter_by(
            user_id=user_id, group_id=None
        ).order_by(Expense.date.desc()).all()

    @staticmethod
    def get_personal_filtered(user_id, search=None, category=None,
                               start_date=None, end_date=None):
        """Return personal expenses with optional search/filter applied."""
        query = Expense.query.filter_by(user_id=user_id, group_id=None)

        if search:
            pattern = f'%{search}%'
            query = query.filter(
                Expense.title.ilike(pattern) | Expense.notes.ilike(pattern)
            )
        if category:
            query = query.filter_by(category=category)
        if start_date:
            query = query.filter(Expense.date >= start_date)
        if end_date:
            query = query.filter(Expense.date <= end_date)

        return query.order_by(Expense.date.desc()).all()

    @staticmethod
    def get_personal_in_range(user_id, date_from, date_to):
        """Return personal expenses within a date range (used by reports)."""
        return Expense.query.filter(
            Expense.user_id == user_id,
            Expense.group_id.is_(None),
            Expense.date >= date_from,
            Expense.date <= date_to,
        ).order_by(Expense.date.desc()).all()

    @staticmethod
    def get_personal_owned(expense_id, user_id):
        """Return a personal expense only if it belongs to this user."""
        return Expense.query.filter_by(
            id=expense_id, user_id=user_id, group_id=None
        ).first()

    @staticmethod
    def save(expense):
        """Add a new expense and commit."""
        db.session.add(expense)
        db.session.commit()

    @staticmethod
    def delete(expense):
        """Delete an expense and commit."""
        db.session.delete(expense)
        db.session.commit()

    @staticmethod
    def commit():
        """Commit pending changes."""
        db.session.commit()
