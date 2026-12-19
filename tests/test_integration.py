from datetime import date

import pytest

from app import create_app
from models import db
from models.budget import Budget
from models.user import User


def test_factory_testing_config():
    app = create_app('testing')
    try:
        assert app.config['TESTING'] is True
        assert app.config['SQLALCHEMY_DATABASE_URI'] == 'sqlite:///:memory:'
    finally:
        with app.app_context():
            db.session.remove()
            db.drop_all()


def test_factory_development_config(tmp_path, monkeypatch):
    dev_db = tmp_path / 'dev.db'
    monkeypatch.setenv('DATABASE_URL', f'sqlite:///{dev_db}')

    app = create_app('development')
    try:
        assert app.config['DEBUG'] is True
        assert app.config['TESTING'] is False
        assert app.config['SQLALCHEMY_DATABASE_URI'] == f'sqlite:///{dev_db}'
    finally:
        with app.app_context():
            db.session.remove()
            db.engine.dispose()


def test_factory_production_config_requires_secret_key(monkeypatch):
    monkeypatch.delenv('SECRET_KEY', raising=False)
    with pytest.raises(ValueError, match='SECRET_KEY'):
        create_app('production')


def test_factory_production_config_with_secret_key(tmp_path, monkeypatch):
    prod_db = tmp_path / 'prod.db'
    monkeypatch.setenv('SECRET_KEY', 'prod-secret-xyz')
    monkeypatch.setenv('DATABASE_URL', f'sqlite:///{prod_db}')

    app = create_app('production')
    try:
        assert app.config['DEBUG'] is False
        assert app.config['TESTING'] is False
        assert app.config['SECRET_KEY'] == 'prod-secret-xyz'
    finally:
        with app.app_context():
            db.session.remove()
            db.engine.dispose()


def test_factory_invalid_config_raises():
    with pytest.raises(ValueError, match='Unknown config'):
        create_app('staging')


def test_factory_isolated_in_memory_databases():
    app1 = create_app('testing')
    app2 = create_app('testing')
    try:
        res = app1.test_client().post('/register', data={
            'username': 'alice',
            'email': 'alice@example.com',
            'password': 'password123',
        }, follow_redirects=True)
        assert res.status_code == 200

        with app1.app_context():
            assert User.query.filter_by(email='alice@example.com').first() is not None
        with app2.app_context():
            assert User.query.filter_by(email='alice@example.com').first() is None
    finally:
        for instance in (app1, app2):
            with instance.app_context():
                db.session.remove()
                db.drop_all()


def test_auth_profile_currency_and_logout_flow(app, client):
    reg = client.post('/register', data={
        'username': 'mina',
        'email': 'mina@example.com',
        'password': 'password123',
    }, follow_redirects=True)
    assert reg.status_code == 200

    login = client.post('/login', data={
        'email': 'mina@example.com',
        'password': 'password123',
    }, follow_redirects=True)
    assert login.status_code == 200

    with app.app_context():
        u = User.query.filter_by(email='mina@example.com').first()
        assert u is not None
        assert u.currency == 'EGP'

    update = client.post('/profile', data={
        'username': 'mina_updated',
        'currency': 'USD',
        'current_password': '',
        'new_password': '',
    }, follow_redirects=True)
    assert update.status_code == 200
    assert b'USD' in update.data

    with app.app_context():
        u = User.query.filter_by(email='mina@example.com').first()
        assert u.username == 'mina_updated'
        assert u.currency == 'USD'

    expenses_page = client.get('/expenses')
    assert expenses_page.status_code == 200
    assert b'USD' in expenses_page.data

    client.get('/logout', follow_redirects=True)

    for protected_url in ('/expenses', '/budgets'):
        blocked = client.get(protected_url)
        assert blocked.status_code == 302
        assert '/login' in blocked.headers['Location']


def test_budget_lifecycle_integration(app, client, user):
    month_str = date.today().strftime('%Y-%m')

    create_res = client.post('/budgets/save', data={
        'category': 'Food',
        'month': month_str,
        'monthly_limit': '500',
    }, follow_redirects=True)
    assert create_res.status_code == 200
    assert b'created' in create_res.data
    assert b'500.00' in create_res.data

    with app.app_context():
        u = User.query.filter_by(email='t@x.com').first()
        budget = Budget.query.filter_by(user_id=u.id, category='Food').first()
        assert budget is not None
        assert budget.monthly_limit == 500.0
        budget_id = budget.id

    update_res = client.post('/budgets/save', data={
        'category': 'Food',
        'month': month_str,
        'monthly_limit': '750',
    }, follow_redirects=True)
    assert update_res.status_code == 200
    assert b'updated' in update_res.data
    assert b'750.00' in update_res.data

    with app.app_context():
        u = User.query.filter_by(email='t@x.com').first()
        budgets = Budget.query.filter_by(user_id=u.id, category='Food').all()
        assert len(budgets) == 1
        assert budgets[0].monthly_limit == 750.0

    delete_res = client.post(f'/budgets/delete/{budget_id}', follow_redirects=True)
    assert delete_res.status_code == 200
    assert b'deleted' in delete_res.data

    with app.app_context():
        assert db.session.get(Budget, budget_id) is None