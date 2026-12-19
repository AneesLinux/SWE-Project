from datetime import datetime, date, timezone
from models import db
from models.expense import Expense
from models.budget import Budget


def _today():
    return datetime.now(timezone.utc).date()


def parse_range(from_raw, to_raw):
    """Validate the report date range (NFR 4). Defaults to current month."""
    default_from = _today().replace(day=1)
    try:
        if from_raw:
            d_from = datetime.strptime(from_raw, '%Y-%m-%d').date()
        else:
            d_from = default_from
        if to_raw:
            d_to = datetime.strptime(to_raw, '%Y-%m-%d').date()
        else:
            d_to = _today()
        if d_from > d_to:
            raise ValueError
    except (ValueError, TypeError):
        return None
    return d_from, d_to


def build_report(user, d_from, d_to):
    """Aggregate the authorized report dataset (FR 14, FR 18).

    Only the user's own personal expenses are included for now; shared
    group allocations will be merged in by the groups feature (FR 8-11).
    """
    expenses = Expense.query.filter(
        Expense.user_id == user.id,
        Expense.group_id.is_(None),
        Expense.date >= d_from,
        Expense.date <= d_to,
    ).order_by(Expense.date.desc()).all()

    total = sum(e.amount for e in expenses)

    category_totals = {}
    for e in expenses:
        category_totals[e.category] = category_totals.get(e.category, 0.0) + e.amount

    top_category = max(category_totals, key=category_totals.get) \
        if category_totals else 'N/A'

    # Budget comparison for the months overlapping the range
    months = sorted({e.date.replace(day=1) for e in expenses})
    if not months:
        months = [d_from.replace(day=1)]
    budgets = Budget.query.filter(
        Budget.user_id == user.id,
        Budget.month_start >= months[0],
        Budget.month_start <= d_to.replace(day=1),
    ).all()

    budget_status = []
    total_limit = 0.0
    for b in budgets:
        spent = _spent_in_month(user.id, b.category, b.month_start)
        budget_status.append({
            'category': b.category,
            'month': b.month_start,
            'limit': b.monthly_limit,
            'spent': round(spent, 2),
            'percent': int(round(spent / b.monthly_limit * 100)) if b.monthly_limit else 0,
        })
        total_limit += b.monthly_limit

    budget_usage = round(total / total_limit * 100, 1) if total_limit else 0.0

    return {
        'expenses': expenses,
        'total': round(total, 2),
        'category_totals': category_totals,
        'top_category': top_category,
        'budget_status': budget_status,
        'budget_usage': budget_usage,
        'from': d_from,
        'to': d_to,
    }


def _spent_in_month(user_id, category, month_start):
    next_month = month_start.replace(
        year=month_start.year + (month_start.month // 12),
        month=(month_start.month % 12) + 1, day=1)
    row = db.session.query(db.func.sum(Expense.amount)).filter(
        Expense.user_id == user_id,
        Expense.group_id.is_(None),
        Expense.category == category,
        Expense.date >= month_start,
        Expense.date < next_month,
    ).first()
    return float(row[0] or 0.0)
