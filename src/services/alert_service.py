from datetime import datetime, timezone
from models import db
from models.budget import Budget, BudgetAlertEvent

WARNING_THRESHOLD = 80   # "approaching limit" (FR 13)
EXCEEDED_THRESHOLD = 100  # "budget exceeded" (FR 16)


def _utcnow():
    return datetime.now(timezone.utc)


def evaluate_budget(budget, extra_amount=0.0):
    """Return the display state for one budget row.

    `extra_amount` lets callers evaluate a *proposed* expense (FR 17)
    before it is committed.
    """
    spent = budget.spent_amount() + extra_amount
    limit = budget.monthly_limit
    ratio = (spent / limit) if limit > 0 else 0.0
    if ratio >= 1.0:
        state = 'exceeded'
    elif ratio >= WARNING_THRESHOLD / 100.0:
        state = 'warning'
    else:
        state = 'ok'
    return {
        'budget': budget,
        'spent': round(spent, 2),
        'limit': round(limit, 2),
        'remaining': round(limit - spent, 2),
        'ratio': ratio,
        'percent': int(round(ratio * 100)),
        'state': state,
    }


def record_threshold_crossing(budget, state):
    """Persist a deduplicated alert event when a threshold is first crossed.

    FR 13/FR 16: alerts are shown once per crossing. The unique constraint
    (budget_id, threshold_percent) guarantees deduplication.
    """
    thresholds = []
    if state in ('warning', 'exceeded'):
        thresholds.append(WARNING_THRESHOLD)
    if state == 'exceeded':
        thresholds.append(EXCEEDED_THRESHOLD)

    events = []
    for pct in thresholds:
        existing = BudgetAlertEvent.query.filter_by(
            budget_id=budget.id, threshold_percent=pct).first()
        if existing is None:
            event = BudgetAlertEvent(
                budget_id=budget.id,
                threshold_percent=pct,
                triggered_at=_utcnow(),
            )
            db.session.add(event)
            events.append(event)
    if events:
        db.session.commit()
    return events


def active_alert_messages(user, month_start):
    """Human-readable alert lines for the budgets view (Wireframe 5)."""
    messages = []
    budgets = Budget.query.filter_by(user_id=user.id, month_start=month_start).all()
    for b in budgets:
        for ev in b.alert_events:
            if ev.threshold_percent == EXCEEDED_THRESHOLD:
                messages.append(
                    f"{b.category} budget exceeded: you have spent more than "
                    f"{b.monthly_limit:.2f} EGP this month.")
            else:
                messages.append(
                    f"{b.category} has used at least {WARNING_THRESHOLD}% of its "
                    f"monthly budget.")
    return messages
