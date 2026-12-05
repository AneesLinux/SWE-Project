"""Unit tests for Abdelrahman Sayed's slice: budgets, alerts, reports, exports.

Covers FR 12, FR 13, FR 15, FR 16, FR 17, FR 14, FR 18, FR 19, FR 20.
"""
from datetime import date, datetime


def _month():
    return date.today().strftime('%Y-%m')


def _add_expense(client, title, amount, category, confirm=False):
    data = {'title': title, 'amount': str(amount), 'category': category}
    if confirm:
        data['confirm_over'] = '1'
    return client.post('/expenses/add', data=data, follow_redirects=True)


# ---------- FR 12 / FR 15: monthly category budgets ----------

def test_create_budget(client, user):
    r = client.post('/budgets/save', data={
        'category': 'Food', 'month': _month(), 'monthly_limit': '1000'},
        follow_redirects=True)
    assert b'Budget for Food' in r.data
    assert b'created' in r.data


def test_update_existing_budget_upserts(client, user):
    client.post('/budgets/save', data={
        'category': 'Food', 'month': _month(), 'monthly_limit': '1000'})
    r = client.post('/budgets/save', data={
        'category': 'Food', 'month': _month(), 'monthly_limit': '2000'},
        follow_redirects=True)
    assert b'updated' in r.data

    with client.application.app_context():
        from models.budget import Budget
        budgets = Budget.query.filter_by(user_id=user.id).all()
        assert len(budgets) == 1  # upsert, no duplicate row
        assert budgets[0].monthly_limit == 2000.0


def test_reject_invalid_budget_input(client, user):
    r = client.post('/budgets/save', data={
        'category': 'Food', 'month': _month(), 'monthly_limit': '-5'},
        follow_redirects=True)
    assert b'valid category' in r.data  # NFR 4: no crash, field error


# ---------- FR 13 / FR 16: threshold alerts ----------

def test_warning_alert_at_80_percent(client, user):
    client.post('/budgets/save', data={
        'category': 'Food', 'month': _month(), 'monthly_limit': '100'})
    _add_expense(client, 'Lunch', 80, 'Food')
    r = client.get('/budgets')
    assert b'Approaching limit' in r.data
    assert b'80% used' in r.data


def test_exceeded_alert_and_deduplication(client, user):
    client.post('/budgets/save', data={
        'category': 'Food', 'month': _month(), 'monthly_limit': '100'})
    _add_expense(client, 'Lunch', 120, 'Food', confirm=True)
    r = client.get('/budgets')
    assert b'Exceeded' in r.data

    with client.application.app_context():
        from models.budget import Budget, BudgetAlertEvent
        b = Budget.query.filter_by(user_id=user.id, category='Food').first()
        events = BudgetAlertEvent.query.filter_by(budget_id=b.id).all()
        # 80 and 100 crossing, each recorded exactly once
        assert sorted(e.threshold_percent for e in events) == [80, 100]
        _add_expense(client, 'More', 50, 'Food', confirm=True)
        events2 = BudgetAlertEvent.query.filter_by(budget_id=b.id).all()
        assert len(events2) == 2  # no duplicates (FR 13 dedup rule)


# ---------- FR 17: over-limit confirmation ----------

def test_over_limit_requires_confirmation(client, user):
    client.post('/budgets/save', data={
        'category': 'Food', 'month': _month(), 'monthly_limit': '100'})
    r = _add_expense(client, 'Big dinner', 150, 'Food', confirm=False)
    assert b'Budget limit warning' in r.data
    with client.application.app_context():
        from models.expense import Expense
        assert Expense.query.filter_by(user_id=user.id,
                                        title='Big dinner').count() == 0


def test_over_limit_confirmed_saves(client, user):
    client.post('/budgets/save', data={
        'category': 'Food', 'month': _month(), 'monthly_limit': '100'})
    r = _add_expense(client, 'Big dinner', 150, 'Food', confirm=True)
    assert b'added' in r.data
    with client.application.app_context():
        from models.expense import Expense
        assert Expense.query.filter_by(user_id=user.id,
                                        title='Big dinner').count() == 1


# ---------- FR 14 / FR 18: analytics and monthly report ----------

def test_report_aggregates_totals_and_categories(client, user):
    client.post('/budgets/save', data={
        'category': 'Food', 'month': _month(), 'monthly_limit': '500'})
    _add_expense(client, 'Lunch', 100, 'Food')
    _add_expense(client, 'Taxi', 50, 'Transport')
    r = client.get('/reports')
    assert b'150.00' in r.data          # total
    assert b'Food' in r.data            # top category
    assert b'Transport' in r.data       # category distribution


def test_report_no_data_message(client, user):
    r = client.get('/reports?from=2001-01-01&to=2001-01-31')
    assert b'No data available for the selected period' in r.data


def test_report_invalid_range_rejected(client, user):
    r = client.get('/reports?from=2030-01-01&to=2020-01-01',
                   follow_redirects=True)
    assert b'Invalid date range' in r.data


# ---------- FR 19 / FR 20: PDF and CSV exports ----------

def test_csv_export(client, user):
    _add_expense(client, 'Lunch', 100, 'Food')
    frm = date.today().replace(day=1).isoformat()
    to = date.today().isoformat()
    r = client.get(f'/reports/export?format=csv&from={frm}&to={to}')
    assert r.status_code == 200
    assert r.mimetype == 'text/csv'
    assert b'Lunch' in r.data
    assert b'100.00' in r.data


def test_pdf_export(client, user):
    _add_expense(client, 'Lunch', 100, 'Food')
    frm = date.today().replace(day=1).isoformat()
    to = date.today().isoformat()
    r = client.get(f'/reports/export?format=pdf&from={frm}&to={to}')
    assert r.status_code == 200
    assert r.mimetype == 'application/pdf'
    assert r.data.startswith(b'%PDF')


def test_unsupported_format_rejected(client, user):
    r = client.get('/reports/export?format=docx', follow_redirects=True)
    assert b'Unsupported export format' in r.data


# ---------- Security: anonymous users are kept out ----------

def test_anonymous_cannot_view_budgets_or_reports(client):
    assert client.get('/budgets').status_code == 302
    assert client.get('/reports').status_code == 302
