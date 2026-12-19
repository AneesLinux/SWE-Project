from datetime import date

from models import db
from models.budget import Budget
from models.expense import Expense


def test_delete_budget_removes_budget(app, client, user):
    month_str = date.today().strftime('%Y-%m')
    client.post('/budgets/save', data={
        'category': 'Food',
        'month': month_str,
        'monthly_limit': '500',
    })

    with app.app_context():
        budget = Budget.query.filter_by(user_id=user.id, category='Food').first()
        assert budget is not None
        budget_id = budget.id

    res = client.post(f'/budgets/delete/{budget_id}', follow_redirects=True)
    assert res.status_code == 200
    assert b'Budget for Food deleted.' in res.data

    with app.app_context():
        assert Budget.query.filter_by(id=budget_id).first() is None


def test_edit_expense_rejects_invalid_input(app, client, user):
    client.post('/expenses/add', data={
        'title': 'Bus Ticket',
        'amount': '25',
        'category': 'Transport',
        'date': '2026-12-01',
    })

    with app.app_context():
        exp = Expense.query.filter_by(user_id=user.id, title='Bus Ticket').first()
        assert exp is not None
        exp_id = exp.id

    res = client.post(f'/expenses/edit/{exp_id}', data={
        'title': 'Bus Ticket',
        'amount': '-50',
        'category': 'Transport',
        'date': '2026-12-01',
    }, follow_redirects=True)
    assert b'Invalid input values for update.' in res.data

    with app.app_context():
        updated = db.session.get(Expense, exp_id)
        assert updated.amount == 25.0


def test_budget_ignores_group_expenses(app, user):
    month_start = date.today().replace(day=1)

    with app.app_context():
        budget = Budget(
            user_id=user.id,
            category='Food',
            month_start=month_start,
            monthly_limit=200.0,
        )
        personal_exp = Expense(
            title='Sandwich',
            amount=50.0,
            category='Food',
            date=date.today(),
            user_id=user.id,
            group_id=None,
        )
        group_exp = Expense(
            title='Team Dinner',
            amount=300.0,
            category='Food',
            date=date.today(),
            user_id=user.id,
            group_id=1,
        )
        db.session.add_all([budget, personal_exp, group_exp])
        db.session.commit()

        assert budget.spent_amount() == 50.0
        assert budget.usage_ratio() == 0.25
