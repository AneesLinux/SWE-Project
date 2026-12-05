from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db
from models.expense import Expense

expense_bp = Blueprint('expenses', __name__)

CATEGORIES = ['Food', 'Transport', 'Bills', 'Shopping', 'Entertainment', 'Other']

@expense_bp.route('/')
@expense_bp.route('/expenses')
@login_required
def list_expenses():
    personal_expenses = Expense.query.filter_by(
        user_id=current_user.id,
        group_id=None
    ).order_by(Expense.date.desc()).all()

    total_spent = sum(exp.amount for exp in personal_expenses)
    return render_template(
        'expenses.html',
        expenses=personal_expenses,
        categories=CATEGORIES,
        total_spent=total_spent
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
        expense_date = datetime.strptime(date_raw, '%Y-%m-%d').date() if date_raw else datetime.utcnow().date()
    except ValueError:
        flash('Please enter a valid title and positive amount.', 'danger')
        return redirect(url_for('expenses.list_expenses'))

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