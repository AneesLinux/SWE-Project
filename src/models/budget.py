from datetime import datetime, timezone
from models import db


def _utcnow():
    return datetime.now(timezone.utc)


class Budget(db.Model):
    """Monthly category budget (SDD Table 4.4.3-G, FR 12/FR 15).

    One budget per user/category/month, enforced by a unique constraint.
    """
    __tablename__ = 'budgets'
    __table_args__ = (
        db.UniqueConstraint('user_id', 'category', 'month_start',
                            name='uq_budget_user_category_month'),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    month_start = db.Column(db.Date, nullable=False)  # first day of budget month
    monthly_limit = db.Column(db.Float, nullable=False)  # positive max spending
    created_at = db.Column(db.DateTime, default=_utcnow)

    owner = db.relationship('User', backref='budgets', lazy=True)

    def spent_amount(self):
        """Sum of the user's eligible personal expenses for this category/month."""
        from models.expense import Expense
        rows = Expense.query.filter(
            Expense.user_id == self.user_id,
            Expense.category == self.category,
            Expense.group_id.is_(None),
            Expense.date >= self.month_start,
            Expense.date < self._next_month(),
        ).with_entities(db.func.sum(Expense.amount)).all()
        return float(rows[0][0] or 0.0)

    def _next_month(self):
        y, m = self.month_start.year, self.month_start.month
        return self.month_start.replace(
            year=y + (m // 12), month=(m % 12) + 1, day=1)

    def usage_ratio(self):
        if self.monthly_limit <= 0:
            return 0.0
        return self.spent_amount() / self.monthly_limit


class BudgetAlertEvent(db.Model):
    """Alert deduplication log (SDD Table 4.4.3-H, FR 13/FR 16).

    One event per budget per threshold crossing (80% or 100%).
    """
    __tablename__ = 'budget_alert_events'
    __table_args__ = (
        db.UniqueConstraint('budget_id', 'threshold_percent',
                            name='uq_alert_budget_threshold'),
    )

    id = db.Column(db.Integer, primary_key=True)
    budget_id = db.Column(db.Integer, db.ForeignKey('budgets.id'), nullable=False)
    threshold_percent = db.Column(db.Integer, nullable=False)  # 80 or 100
    triggered_at = db.Column(db.DateTime, default=_utcnow)
    acknowledged_at = db.Column(db.DateTime, nullable=True)

    budget = db.relationship('Budget', backref='alert_events', lazy=True)
