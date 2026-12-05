"""Seed the database with demo data.

Run from the repo root:
    python src/seed.py

Creates a demo user (demo@tracker.com / demo123) with budgets and
expenses across several categories so the budgets, alerts and reports
features can be demonstrated immediately.
"""
from datetime import date, timedelta
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app  # noqa: E402
from models import db  # noqa: E402
from models.user import User  # noqa: E402
from models.expense import Expense  # noqa: E402
from models.budget import Budget  # noqa: E402

DEMO_EMAIL = 'demo@tracker.com'


def seed():
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()

        demo = User(username='demo', email=DEMO_EMAIL)
        demo.set_password('demo123')
        db.session.add(demo)
        db.session.commit()

        today = date.today()
        month = today.replace(day=1)

        budgets = [
            ('Food', 2000.0), ('Transport', 800.0),
            ('Bills', 1500.0), ('Entertainment', 600.0),
        ]
        for category, limit in budgets:
            db.session.add(Budget(user_id=demo.id, category=category,
                                  month_start=month, monthly_limit=limit))

        expenses = [
            ('Rent share', 3500.0, 'Bills', 1),
            ('Metro card', 400.0, 'Transport', 2),
            ('Groceries', 1200.0, 'Food', 3),
            ('Cinema tickets', 350.0, 'Entertainment', 4),
            ('Lunch with friends', 480.0, 'Food', 5),
            ('Electricity bill', 620.0, 'Bills', 6),
            ('Taxi rides', 310.0, 'Transport', 7),
            ('Dinner out', 540.0, 'Food', 8),
            ('Concert', 450.0, 'Entertainment', 9),
            ('Coffee & snacks', 260.0, 'Food', 10),
        ]
        for title, amount, category, days_ago in expenses:
            db.session.add(Expense(
                title=title, amount=amount, category=category,
                date=month + timedelta(days=min(days_ago * 2, 27)),
                user_id=demo.id, group_id=None))

        db.session.commit()
        print(f'Seeded demo user ({DEMO_EMAIL} / demo123) with '
              f'{len(budgets)} budgets and {len(expenses)} expenses.')


if __name__ == '__main__':
    seed()
