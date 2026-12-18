from datetime import date, datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db
from models.budget import Budget
from models.expense import Expense
from services import alert_service
from controllers.expense_controller import CATEGORIES

budget_bp = Blueprint('budgets', __name__)


def _parse_month(raw):
    """Accept YYYY-MM; default to the current month."""
    if raw:
        try:
            return datetime.strptime(raw, '%Y-%m').date().replace(day=1)
        except ValueError:
            flash('Invalid month, showing the current month instead.', 'warning')
    return date.today().replace(day=1)


@budget_bp.route('/budgets')
@login_required
def list_budgets():
    month = _parse_month(request.args.get('month'))
    budgets = Budget.query.filter_by(
        user_id=current_user.id, month_start=month).order_by(Budget.category).all()
    rows = [alert_service.evaluate_budget(b) for b in budgets]

    total_limit = sum(r['limit'] for r in rows)
    total_spent = sum(r['spent'] for r in rows)
    alerts = alert_service.active_alert_messages(current_user, month)

    return render_template(
        'budgets.html',
        rows=rows,
        month=month,
        months=_recent_months(month),
        categories=CATEGORIES,
        total_limit=total_limit,
        total_spent=total_spent,
        remaining=total_limit - total_spent,
        alerts=alerts,
    )


@budget_bp.route('/budgets/save', methods=['POST'])
@login_required
def save_budget():
    """Create a new monthly category budget or update the existing one
    (FR 12 and FR 15 are one workflow: set / edit limit)."""
    category = request.form.get('category', '').strip()
    month_raw = request.form.get('month', '')
    limit_raw = request.form.get('monthly_limit', '0')

    try:
        month = datetime.strptime(month_raw, '%Y-%m').date().replace(day=1)
        limit = float(limit_raw)
        if limit <= 0 or not category or category not in CATEGORIES:
            raise ValueError
    except (ValueError, TypeError):
        flash('Please choose a valid category, month and a positive limit.', 'danger')
        return redirect(url_for('budgets.list_budgets', month=month_raw or None))

    budget = Budget.query.filter_by(
        user_id=current_user.id, category=category, month_start=month).first()
    if budget:
        budget.monthly_limit = limit
        action = 'updated'
    else:
        budget = Budget(user_id=current_user.id, category=category,
                        month_start=month, monthly_limit=limit)
        db.session.add(budget)
        action = 'created'

    db.session.commit()
    # Record any thresholds already crossed by existing spending (FR 13/16)
    state = alert_service.evaluate_budget(budget)['state']
    alert_service.record_threshold_crossing(budget, state)
    flash(f'Budget for {category} ({month.strftime("%b %Y")}) {action} '
          f'with limit {limit:.2f} {current_user.currency}.', 'success')
    return redirect(url_for('budgets.list_budgets', month=month.strftime('%Y-%m')))


@budget_bp.route('/budgets/delete/<int:budget_id>', methods=['POST'])
@login_required
def delete_budget(budget_id):
    budget = Budget.query.filter_by(
        id=budget_id, user_id=current_user.id).first_or_404()
    for ev in budget.alert_events:
        db.session.delete(ev)
    db.session.delete(budget)
    db.session.commit()
    flash(f'Budget for {budget.category} deleted.', 'info')
    return redirect(url_for('budgets.list_budgets',
                            month=budget.month_start.strftime('%Y-%m')))


def _recent_months(current, count=6):
    """The current month plus the previous ones, newest first."""
    out = []
    y, m = current.year, current.month
    for _ in range(count):
        out.append(date(y, m, 1))
        m -= 1
        if m == 0:
            m, y = 12, y - 1
    return out
