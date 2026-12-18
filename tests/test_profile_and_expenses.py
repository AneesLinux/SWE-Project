from models import db
from models.user import User
from models.expense import Expense


def test_register_login_logout_flow(client):
    res = client.post('/register', data={
        'username': 'alice',
        'email': 'alice@x.com',
        'password': 'secret'
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b'Account created successfully!' in res.data

    dup = client.post('/register', data={
        'username': 'alice',
        'email': 'alice@x.com',
        'password': 'secret'
    }, follow_redirects=True)
    assert b'Username or email already exists.' in dup.data

    bad_login = client.post('/login', data={
        'email': 'alice@x.com',
        'password': 'wrong'
    }, follow_redirects=True)
    assert b'Invalid email or password.' in bad_login.data

    good_login = client.post('/login', data={
        'email': 'alice@x.com',
        'password': 'secret'
    }, follow_redirects=True)
    assert b'Welcome back, alice!' in good_login.data

    logout = client.get('/logout', follow_redirects=True)
    assert b'You have been logged out.' in logout.data

    protected = client.get('/expenses')
    assert protected.status_code == 302
    assert '/login' in protected.headers['Location']


def test_profile_update_username_and_currency(app, client, user):
    page = client.get('/profile')
    assert page.status_code == 200
    assert b'tester' in page.data
    assert b'EGP' in page.data

    res = client.post('/profile', data={
        'username': 'abdelrahman',
        'currency': 'USD'
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b'Profile updated successfully!' in res.data
    assert b'abdelrahman' in res.data

    with app.app_context():
        db.session.expire_all()
        updated = User.query.filter_by(email='t@x.com').first()
        assert updated.username == 'abdelrahman'
        assert updated.currency == 'USD'

    expenses_page = client.get('/expenses')
    assert b'USD' in expenses_page.data


def test_profile_currency_and_password_validation(app, client, user):
    bad_curr = client.post('/profile', data={
        'username': 'tester',
        'currency': 'XYZ'
    }, follow_redirects=True)
    assert b'Unsupported currency selected.' in bad_curr.data

    bad_pw = client.post('/profile', data={
        'username': 'tester',
        'currency': 'EGP',
        'current_password': 'wrong',
        'new_password': 'newpass123'
    }, follow_redirects=True)
    assert b'Current password is incorrect.' in bad_pw.data

    short_pw = client.post('/profile', data={
        'username': 'tester',
        'currency': 'EGP',
        'current_password': 'pass123',
        'new_password': '123'
    }, follow_redirects=True)
    assert b'New password must be at least 6 characters.' in short_pw.data

    good_pw = client.post('/profile', data={
        'username': 'tester',
        'currency': 'EUR',
        'current_password': 'pass123',
        'new_password': 'newpass123'
    }, follow_redirects=True)
    assert b'Profile updated successfully!' in good_pw.data

    with app.app_context():
        db.session.expire_all()
        updated = User.query.filter_by(email='t@x.com').first()
        assert updated.currency == 'EUR'
        assert updated.check_password('newpass123')


def test_profile_rejects_duplicate_username(app, client, user):
    with app.app_context():
        other = User(username='other', email='other@x.com')
        other.set_password('pass123')
        db.session.add(other)
        db.session.commit()

    res = client.post('/profile', data={
        'username': 'other',
        'currency': 'EGP'
    }, follow_redirects=True)
    assert b'Username is already taken.' in res.data


def test_add_edit_delete_personal_expense(app, client, user):
    add_res = client.post('/expenses/add', data={
        'title': 'Coffee',
        'amount': '45.50',
        'category': 'Food',
        'date': '2026-12-01',
        'notes': 'Latte'
    }, follow_redirects=True)
    assert add_res.status_code == 200
    assert b'Personal expense added!' in add_res.data
    assert b'Coffee' in add_res.data
    assert b'45.50 EGP' in add_res.data

    with app.app_context():
        exp = Expense.query.filter_by(user_id=user.id).first()
        assert exp is not None
        exp_id = exp.id

    edit_res = client.post(f'/expenses/edit/{exp_id}', data={
        'title': 'Iced Coffee',
        'amount': '60',
        'category': 'Food',
        'date': '2026-12-02',
        'notes': 'Large'
    }, follow_redirects=True)
    assert b'Expense updated successfully!' in edit_res.data
    assert b'Iced Coffee' in edit_res.data
    assert b'60.00 EGP' in edit_res.data

    del_res = client.post(f'/expenses/delete/{exp_id}', follow_redirects=True)
    assert b'Expense deleted.' in del_res.data
    assert b'Iced Coffee' not in del_res.data


def test_add_expense_rejects_invalid_amount(client, user):
    res = client.post('/expenses/add', data={
        'title': 'Bad Item',
        'amount': '-10',
        'category': 'Other'
    }, follow_redirects=True)
    assert b'Please enter a valid title and positive amount.' in res.data


def test_expense_search_and_filters(client, user):
    sample_expenses = [
        {'title': 'Uber to campus', 'amount': '120', 'category': 'Transport', 'date': '2026-12-01', 'notes': 'Morning ride'},
        {'title': 'Pizza Night', 'amount': '250', 'category': 'Food', 'date': '2026-12-05', 'notes': 'Weekend dinner'},
        {'title': 'Electric Bill', 'amount': '400', 'category': 'Bills', 'date': '2026-12-10', 'notes': 'Monthly utility'},
    ]
    for item in sample_expenses:
        client.post('/expenses/add', data=item, follow_redirects=True)

    by_query = client.get('/expenses?q=dinner')
    assert b'Pizza Night' in by_query.data
    assert b'Uber to campus' not in by_query.data
    assert b'Total: 250.00 EGP' in by_query.data

    by_cat = client.get('/expenses?category=Transport')
    assert b'Uber to campus' in by_cat.data
    assert b'Pizza Night' not in by_cat.data
    assert b'Total: 120.00 EGP' in by_cat.data

    by_date = client.get('/expenses?start_date=2026-12-04&end_date=2026-12-06')
    assert b'Pizza Night' in by_date.data
    assert b'Uber to campus' not in by_date.data
    assert b'Electric Bill' not in by_date.data

    combined = client.get('/expenses?q=ride&category=Transport&start_date=2026-12-01&end_date=2026-12-02')
    assert b'Uber to campus' in combined.data

    bad_range = client.get('/expenses?start_date=2026-12-15&end_date=2026-12-01')
    assert b'Start date cannot be after end date.' in bad_range.data

    bad_format = client.get('/expenses?start_date=not-a-date')
    assert b'Invalid start date format.' in bad_format.data

    empty_match = client.get('/expenses?q=nonexistent')
    assert b'No expenses match your filters.' in empty_match.data