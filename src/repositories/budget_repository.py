"""BudgetRepository — all Budget-related SQLAlchemy queries in one place.

Controllers call these methods instead of building queries inline.
(Repository Pattern, bonus 1C)
"""

from models import db
from models.budget import Budget, BudgetAlertEvent


class BudgetRepository:

    @staticmethod
    def get_by_id(budget_id):
        """Return a Budget by primary key, or None."""
        return db.session.get(Budget, budget_id)

    @staticmethod
    def get_by_user_and_month(user_id, month_start):
        """Return all budgets for a user in a given month, sorted by category."""
        return Budget.query.filter_by(
            user_id=user_id, month_start=month_start
        ).order_by(Budget.category).all()

    @staticmethod
    def get_one(user_id, category, month_start):
        """Return a single budget for user/category/month, or None."""
        return Budget.query.filter_by(
            user_id=user_id, category=category, month_start=month_start
        ).first()

    @staticmethod
    def get_owned(budget_id, user_id):
        """Return a budget only if it belongs to this user."""
        return Budget.query.filter_by(
            id=budget_id, user_id=user_id
        ).first()

    @staticmethod
    def get_in_month_range(user_id, month_from, month_to):
        """Return budgets spanning a range of months (used by reports)."""
        return Budget.query.filter(
            Budget.user_id == user_id,
            Budget.month_start >= month_from,
            Budget.month_start <= month_to,
        ).all()

    @staticmethod
    def save(budget):
        """Add a new budget and commit."""
        db.session.add(budget)
        db.session.commit()

    @staticmethod
    def delete_with_alerts(budget):
        """Delete a budget and all its alert events, then commit."""
        for ev in budget.alert_events:
            db.session.delete(ev)
        db.session.delete(budget)
        db.session.commit()

    @staticmethod
    def commit():
        """Commit pending changes."""
        db.session.commit()


class BudgetAlertRepository:

    @staticmethod
    def get_event(budget_id, threshold_percent):
        """Return an alert event for a budget/threshold pair, or None."""
        return BudgetAlertEvent.query.filter_by(
            budget_id=budget_id, threshold_percent=threshold_percent
        ).first()

    @staticmethod
    def save(event):
        """Add a new alert event and commit."""
        db.session.add(event)
        db.session.commit()
