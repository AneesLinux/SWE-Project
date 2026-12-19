from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db
from models.expense import Expense
from models.budget import Budget
from services import alert_service

expense_bp = Blueprint('expenses', __name__)

CATEGORIES = ['Food', 'Transport', 'Bills', 'Shopping', 'Entertainment', 'Other']


def _utcnow_date():
    return datetime.now(timezone.utc).date()


def _over_limit_view(user, category, amount, form):
    """FR 17: render the confirmation page when the expense would exceed
    the active category budget and the user has not confirmed yet."""
    month = (datetime.strptime(form.get('date', ''), '%Y-%m-%d').date()
             if form.get('date') else _utcnow_date()).replace(day=1)
    budget = Budget.query.filter_by(
        user_id=user.id, category=category, month_start=month).first()
    if budget is None:
        return None
    state = alert_service.evaluate_budget(budget, extra_amount=amount)
    if state['state'] == 'exceeded' and form.get('confirm_over') != '1':
        return render_template(
            'over_limit_confirm.html',
            category=category, month=month, amount=amount,
            spent=budget.spent_amount(), limit=budget.monthly_limit,
            title=form.get('title', ''), date_raw=form.get('date', ''),
            notes=form.get('notes', ''),
        )
    return None


@expense_bp.route('/')
@expense_bp.route('/expenses')
@login_required
def list_expenses():
    # FR 15: search & filter parameters
    search_query = request.args.get('q', '').strip()
    selected_category = request.args.get('category', '').strip()
    start_date_raw = request.args.get('start_date', '').strip()
    end_date_raw = request.args.get('end_date', '').strip()

    query = Expense.query.filter_by(
        user_id=current_user.id,
        group_id=None
    )

    if search_query:
        pattern = f'%{search_query}%'
        query = query.filter(
            Expense.title.ilike(pattern) | Expense.notes.ilike(pattern)
        )

    if selected_category and selected_category in CATEGORIES:
        query = query.filter_by(category=selected_category)
    else:
        selected_category = ''

    start_date = None
    end_date = None

    if start_date_raw:
        try:
            start_date = datetime.strptime(start_date_raw, '%Y-%m-%d').date()
        except ValueError:
            flash('Invalid start date format. Use YYYY-MM-DD.', 'warning')
            start_date_raw = ''

    if end_date_raw:
        try:
            end_date = datetime.strptime(end_date_raw, '%Y-%m-%d').date()
        except ValueError:
            flash('Invalid end date format. Use YYYY-MM-DD.', 'warning')
            end_date_raw = ''

    if start_date and end_date and start_date > end_date:
        flash('Start date cannot be after end date.', 'warning')
    else:
        if start_date:
            query = query.filter(Expense.date >= start_date)
        if end_date:
            query = query.filter(Expense.date <= end_date)

    personal_expenses = query.order_by(Expense.date.desc()).all()
    total_spent = sum(exp.amount for exp in personal_expenses)

    # FR 13: surface near-limit categories while the user adds expenses
    month = _utcnow_date().replace(day=1)
    near_limit = []
    for b in Budget.query.filter_by(
            user_id=current_user.id, month_start=month).all():
        state = alert_service.evaluate_budget(b)
        if state['state'] in ('warning', 'exceeded'):
            near_limit.append(state)

    return render_template(
        'expenses.html',
        expenses=personal_expenses,
        categories=CATEGORIES,
        total_spent=total_spent,
        near_limit=near_limit,
        currency=current_user.currency,
        filters={
            'q': search_query,
            'category': selected_category,
            'start_date': start_date_raw,
            'end_date': end_date_raw,
        }
    )

@expense_bp.route('/expenses/add', methods=['POST'])
@login_required
def add_expense():
    title = request.form.get('title', '').strip()
    amount_raw = request.form.get('amount', '0')
    category = request.form.get('category', 'Other')
    date_raw = request.form.get('date', '')
    notes = request.form.get('notes', '').strip()

    try:
        amount = float(amount_raw)
        if amount <= 0 or not title:
            raise ValueError
        expense_date = datetime.strptime(date_raw, '%Y-%m-%d').date() if date_raw else _utcnow_date()
    except ValueError:
        flash('Please enter a valid title and positive amount.', 'danger')
        return redirect(url_for('expenses.list_expenses'))

    # FR 17: warn before committing an expense that exceeds the budget
    confirm_view = _over_limit_view(current_user, category, amount, request.form)
    if confirm_view is not None:
        return confirm_view

    new_expense = Expense(
        title=title,
        amount=amount,
        category=category,
        date=expense_date,
        notes=notes,
        user_id=current_user.id,
        group_id=None
    )
    db.session.add(new_expense)
    db.session.commit()

    # FR 13 / FR 16: evaluate thresholds after the save
    month = expense_date.replace(day=1)
    budget = Budget.query.filter_by(
        user_id=current_user.id, category=category, month_start=month).first()
    if budget:
        state = alert_service.evaluate_budget(budget)['state']
        alert_service.record_threshold_crossing(budget, state)

    flash('Personal expense added!', 'success')
    return redirect(url_for('expenses.list_expenses'))

@expense_bp.route('/expenses/edit/<int:expense_id>', methods=['POST'])
@login_required
def edit_expense(expense_id):
    expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id, group_id=None).first_or_404()

    try:
        title = request.form.get('title', '').strip()
        amount = float(request.form.get('amount', 0))
        if amount <= 0 or not title:
            raise ValueError
        expense.title = title
        expense.amount = amount
        expense.category = request.form.get('category', expense.category)
        date_raw = request.form.get('date', '')
        if date_raw:
            expense.date = datetime.strptime(date_raw, '%Y-%m-%d').date()
        expense.notes = request.form.get('notes', '').strip()

        db.session.commit()
        flash('Expense updated successfully!', 'success')
    except ValueError:
        flash('Invalid input values for update.', 'danger')

    return redirect(url_for('expenses.list_expenses'))

@expense_bp.route('/expenses/delete/<int:expense_id>', methods=['POST'])
@login_required
def delete_expense(expense_id):
    expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id, group_id=None).first_or_404()
    db.session.delete(expense)
    db.session.commit()
    flash('Expense deleted.', 'info')
    return redirect(url_for('expenses.list_expenses'))