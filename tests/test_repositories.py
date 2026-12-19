"""Unit tests for the Repository Pattern (bonus 1C).

Tests cover UserRepository, ExpenseRepository, and BudgetRepository
to prove the data-access layer works correctly in isolation.
"""
import sys
import os
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))


# ---- UserRepository tests ----

def test_user_repo_get_by_email(app, user):
    with app.app_context():
        from repositories.user_repository import UserRepository
        u = UserRepository.get_by_email('t@x.com')
        assert u is not None
        assert u.username == 'tester'


def test_user_repo_get_by_id(app, user):
    with app.app_context():
        from repositories.user_repository import UserRepository
        u = UserRepository.get_by_email('t@x.com')
        found = UserRepository.get_by_id(u.id)
        assert found.email == 't@x.com'


def test_user_repo_email_or_username_exists(app, user):
    with app.app_context():
        from repositories.user_repository import UserRepository
        assert UserRepository.email_or_username_exists('t@x.com', 'nobody') is True
        assert UserRepository.email_or_username_exists('new@x.com', 'newuser') is False


def test_user_repo_username_taken_by_other(app, user):
    with app.app_context():
        from repositories.user_repository import UserRepository
        from models.user import User
        u = UserRepository.get_by_email('t@x.com')
        # same user - should not be "taken by other"
        assert UserRepository.username_taken_by_other('tester', u.id) is False
        # different user id
        assert UserRepository.username_taken_by_other('tester', u.id + 999) is True


# ---- ExpenseRepository tests ----

def test_expense_repo_save_and_get(app, user, client):
    client.post('/expenses/add', data={
        'title': 'Repo Test Meal',
        'amount': '55',
        'category': 'Food',
        'date': date.today().isoformat(),
    })
    with app.app_context():
        from repositories.expense_repository import ExpenseRepository
        from models.user import User
        u = User.query.filter_by(email='t@x.com').first()
        expenses = ExpenseRepository.get_personal_by_user(u.id)
        assert len(expenses) == 1
        assert expenses[0].title == 'Repo Test Meal'


def test_expense_repo_filtered_by_category(app, user, client):
    client.post('/expenses/add', data={'title': 'Bus', 'amount': '20', 'category': 'Transport', 'date': date.today().isoformat()})
    client.post('/expenses/add', data={'title': 'Pizza', 'amount': '80', 'category': 'Food', 'date': date.today().isoformat()})
    with app.app_context():
        from repositories.expense_repository import ExpenseRepository
        from models.user import User
        u = User.query.filter_by(email='t@x.com').first()
        food = ExpenseRepository.get_personal_filtered(u.id, category='Food')
        assert all(e.category == 'Food' for e in food)
        assert len(food) == 1


def test_expense_repo_get_personal_owned(app, user, client):
    client.post('/expenses/add', data={'title': 'Coffee', 'amount': '30', 'category': 'Food', 'date': date.today().isoformat()})
    with app.app_context():
        from repositories.expense_repository import ExpenseRepository
        from models.expense import Expense
        from models.user import User
        u = User.query.filter_by(email='t@x.com').first()
        exp = Expense.query.filter_by(user_id=u.id).first()
        # owned by correct user
        found = ExpenseRepository.get_personal_owned(exp.id, u.id)
        assert found is not None
        # wrong user
        not_found = ExpenseRepository.get_personal_owned(exp.id, u.id + 999)
        assert not_found is None


# ---- BudgetRepository tests ----

def test_budget_repo_save_and_get_one(app, user, client):
    month_str = date.today().strftime('%Y-%m')
    client.post('/budgets/save', data={
        'category': 'Food', 'month': month_str, 'monthly_limit': '300'
    })
    with app.app_context():
        from repositories.budget_repository import BudgetRepository
        from models.user import User
        u = User.query.filter_by(email='t@x.com').first()
        month = date.today().replace(day=1)
        b = BudgetRepository.get_one(u.id, 'Food', month)
        assert b is not None
        assert b.monthly_limit == 300.0


def test_budget_repo_get_by_user_and_month(app, user, client):
    month_str = date.today().strftime('%Y-%m')
    client.post('/budgets/save', data={'category': 'Food', 'month': month_str, 'monthly_limit': '200'})
    client.post('/budgets/save', data={'category': 'Transport', 'month': month_str, 'monthly_limit': '100'})
    with app.app_context():
        from repositories.budget_repository import BudgetRepository
        from models.user import User
        u = User.query.filter_by(email='t@x.com').first()
        month = date.today().replace(day=1)
        budgets = BudgetRepository.get_by_user_and_month(u.id, month)
        assert len(budgets) == 2
        categories = [b.category for b in budgets]
        assert 'Food' in categories
        assert 'Transport' in categories


def test_budget_repo_delete_with_alerts(app, user, client):
    month_str = date.today().strftime('%Y-%m')
    client.post('/budgets/save', data={'category': 'Bills', 'month': month_str, 'monthly_limit': '500'})
    with app.app_context():
        from repositories.budget_repository import BudgetRepository
        from models.budget import Budget
        from models.user import User
        u = User.query.filter_by(email='t@x.com').first()
        month = date.today().replace(day=1)
        b = BudgetRepository.get_one(u.id, 'Bills', month)
        assert b is not None
        bid = b.id
        BudgetRepository.delete_with_alerts(b)
        assert BudgetRepository.get_by_id(bid) is None
