import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))


@pytest.fixture()
def app(tmp_path, monkeypatch):
    """App factory with an isolated per-test SQLite database."""
    from config import Config
    monkeypatch.setattr(
        Config, 'SQLALCHEMY_DATABASE_URI',
        'sqlite:///' + str(tmp_path / 'test.db'))
    from app import create_app
    app = create_app()
    app.config['TESTING'] = True
    return app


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
