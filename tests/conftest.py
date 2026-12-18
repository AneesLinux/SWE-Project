import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))


@pytest.fixture()
def app():
    """App factory configured in testing mode (isolated in-memory SQLite)."""
    from app import create_app
    from models import db

    app = create_app('testing')
    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def user(app, client):
    """A registered and logged-in test user."""
    client.post('/register', data={
        'username': 'tester', 'email': 't@x.com', 'password': 'pass123'})
    client.post('/login', data={'email': 't@x.com', 'password': 'pass123'})
    with app.app_context():
        from models.user import User
        u = User.query.filter_by(email='t@x.com').first()
        yield u