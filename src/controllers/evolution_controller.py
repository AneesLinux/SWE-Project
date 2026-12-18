from datetime import date, datetime

from flask import Blueprint, flash, redirect, request, url_for
from flask_login import current_user, login_required

from controllers.expense_controller import CATEGORIES
from models import db
from models.budget import Budget, BudgetAlertEvent
from models.expense import Expense
from services import alert_service

evolution_bp = Blueprint('evolution', __name__)


def _parse_month_or_today(raw):
    if raw:
        try:
            return datetime.strptime(raw, '%Y-%m').date().replace(day=1)
        except ValueError:
            return None
    return date.today().replace(day=1)


def _previous_month(month_start):
    if month_start.month == 1:
        return date(month_start.year - 1, 12, 1)
    return date(month_start.year, month_start.month - 1, 1)


@evolution_bp.route('/expenses/duplicate/<int:expense_id>', methods=['POST'])
@login_required
def duplicate_expense(expense_id):
    """FR 21: clone an existing personal expense with today's date."""
    original = Expense.query.filter_by(
        id=expense_id, user_id=current_user.id, group_id=None
    ).first_or_404()

    copy_exp = Expense(
        title=original.title,
        amount=original.amount,
        category=original.category,
        date=date.today(),
        notes=original.notes,
        user_id=current_user.id,
        group_id=None,
    )
    db.session.add(copy_exp)
    db.session.commit()

    month = copy_exp.date.replace(day=1)
    budget = Budget.query.filter_by(
        user_id=current_user.id, category=copy_exp.category, month_start=month
    ).first()
    if budget:
        state = alert_service.evaluate_budget(budget)['state']
        alert_service.record_threshold_crossing(budget, state)

    flash(f'Expense "{copy_exp.title}" duplicated.', 'success')
    return redirect(url_for('expenses.list_expenses'))


@evolution_bp.route('/budgets/copy-previous', methods=['POST'])
@login_required
def copy_previous_month_budgets():
    """FR 22: copy budgets from the previous month without overwriting."""
    target_month = _parse_month_or_today(request.form.get('month'))
    if target_month is None:
        flash('Invalid target month.', 'danger')
        return redirect(url_for('budgets.list_budgets'))

    prev_month = _previous_month(target_month)
    prev_budgets = Budget.query.filter_by(
        user_id=current_user.id, month_start=prev_month
    ).all()

    copied = 0
    for old in prev_budgets:
        exists = Budget.query.filter_by(
            user_id=current_user.id,
            category=old.category,
            month_start=target_month,
        ).first()
        if exists:
            continue
        db.session.add(Budget(
            user_id=current_user.id,
            category=old.category,
            month_start=target_month,
            monthly_limit=old.monthly_limit,
        ))
        copied += 1

    db.session.commit()
    flash(f'Copied {copied} budget(s) from {prev_month.strftime("%b %Y")}.', 'success')
    return redirect(url_for('budgets.list_budgets', month=target_month.strftime('%Y-%m')))


@evolution_bp.route('/budgets/alerts/<int:event_id>/acknowledge', methods=['POST'])
@login_required
def acknowledge_budget_alert(event_id):
    """FR 23: mark a budget alert event as acknowledged."""
    event = BudgetAlertEvent.query.get_or_404(event_id)
    budget = Budget.query.filter_by(
        id=event.budget_id, user_id=current_user.id
    ).first_or_404()

    if event.acknowledged_at is None:
        event.acknowledged_at = datetime.utcnow()
        db.session.commit()

    flash('Budget alert acknowledged.', 'info')
    return redirect(url_for('budgets.list_budgets', month=budget.month_start.strftime('%Y-%m')))


@evolution_bp.route('/budgets/clear', methods=['POST'])
@login_required
def clear_monthly_budgets():
    """FR 24: delete all budgets for a given month."""
    target_month = _parse_month_or_today(request.form.get('month'))
    if target_month is None:
        flash('Invalid month specified.', 'danger')
        return redirect(url_for('budgets.list_budgets'))

    budgets = Budget.query.filter_by(
        user_id=current_user.id, month_start=target_month
    ).all()
    count = len(budgets)
    for b in budgets:
        for ev in b.alert_events:
            db.session.delete(ev)
        db.session.delete(b)

    db.session.commit()
    flash(f'Cleared {count} budget(s) for {target_month.strftime("%b %Y")}.', 'info')
    return redirect(url_for('budgets.list_budgets', month=target_month.strftime('%Y-%m')))


@evolution_bp.route('/expenses/reassign-category', methods=['POST'])
@login_required
def reassign_expense_category():
    """FR 25: move all personal expenses from one category to another."""
    from_cat = request.form.get('from_category', '').strip()
    to_cat = request.form.get('to_category', '').strip()

    if from_cat not in CATEGORIES or to_cat not in CATEGORIES or from_cat == to_cat:
        flash('Please choose two different valid categories.', 'danger')
        return redirect(url_for('expenses.list_expenses'))

    expenses = Expense.query.filter_by(
        user_id=current_user.id, group_id=None, category=from_cat
    ).all()
    for exp in expenses:
        exp.category = to_cat

    db.session.commit()
    flash(f'Reassigned {len(expenses)} expense(s) from {from_cat} to {to_cat}.', 'success')
    return redirect(url_for('expenses.list_expenses'))
