from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager

db = SQLAlchemy()
bcrypt = Bcrypt()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'info'

# Re-export models so `models` package exposes all domain classes
from models.user import User  # noqa: E402,F401
from models.expense import Expense  # noqa: E402,F401
from models.budget import Budget, BudgetAlertEvent  # noqa: E402,F401