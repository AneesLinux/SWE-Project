from datetime import date

from models import db
from models.budget import Budget, BudgetAlertEvent
from models.expense import Expense


def test_duplicate_personal_expense(app, client, user):
    client.post('/expenses/add', data={
        'title': 'Gym Membership',
        'amount': '400',
        'category': 'Other',
        'date': '2026-12-01',
        'notes': 'Monthly plan',
    })

    with app.app_context():
        original = Expense.query.filter_by(user_id=user.id, title='Gym Membership').first()
        exp_id = original.id

    res = client.post(f'/expenses/duplicate/{exp_id}', follow_redirects=True)
    assert res.status_code == 200
    assert b'duplicated' in res.data

    with app.app_context():
        copies = Expense.query.filter_by(user_id=user.id, title='Gym Membership').all()
        assert len(copies) == 2


def test_copy_previous_month_budgets(app, client, user):
    today = date.today().replace(day=1)
    if today.month == 1:
        prev = date(today.year - 1, 12, 1)
    else:
        prev = date(today.year, today.month - 1, 1)

    with app.app_context():
        db.session.add(Budget(
            user_id=user.id, category='Food', month_start=prev, monthly_limit=1500.0
        ))
        db.session.commit()

    res = client.post('/budgets/copy-previous', data={
        'month': today.strftime('%Y-%m'),
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b'Copied 1 budget(s)' in res.data

    with app.app_context():
        copied = Budget.query.filter_by(
            user_id=user.id, category='Food', month_start=today
        ).first()
        assert copied is not None
        assert copied.monthly_limit == 1500.0


def test_acknowledge_budget_alert_and_clear_month(app, client, user):
    month = date.today().replace(day=1)
    with app.app_context():
        budget = Budget(
            user_id=user.id, category='Bills', month_start=month, monthly_limit=200.0
        )
        db.session.add(budget)
        db.session.flush()
        event = BudgetAlertEvent(budget_id=budget.id, threshold_percent=80)
        db.session.add(event)
        db.session.commit()
        event_id = event.id

    ack_res = client.post(f'/budgets/alerts/{event_id}/acknowledge', follow_redirects=True)
    assert ack_res.status_code == 200
    assert b'Budget alert acknowledged.' in ack_res.data

    with app.app_context():
        ev = BudgetAlertEvent.query.get(event_id)
        assert ev.acknowledged_at is not None

    clear_res = client.post('/budgets/clear', data={
        'month': month.strftime('%Y-%m'),
    }, follow_redirects=True)
    assert clear_res.status_code == 200
    assert b'Cleared 1 budget(s)' in clear_res.data

    with app.app_context():
        assert Budget.query.filter_by(user_id=user.id, month_start=month).count() == 0


def test_reassign_expense_category(app, client, user):
    client.post('/expenses/add', data={
        'title': 'Snacks', 'amount': '50', 'category': 'Other', 'date': '2026-12-01'
    })
    client.post('/expenses/add', data={
        'title': 'Juice', 'amount': '30', 'category': 'Other', 'date': '2026-12-02'
    })

    res = client.post('/expenses/reassign-category', data={
        'from_category': 'Other',
        'to_category': 'Food',
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b'Reassigned 2 expense(s)' in res.data

    with app.app_context():
        assert Expense.query.filter_by(user_id=user.id, category='Other').count() == 0
        assert Expense.query.filter_by(user_id=user.id, category='Food').count() == 2
