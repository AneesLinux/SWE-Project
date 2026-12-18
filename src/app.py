import os
from flask import Flask
from config import config_by_name
from models import db, bcrypt, login_manager
from controllers.auth_controller import auth_bp
from controllers.expense_controller import expense_bp
from controllers.budget_controller import budget_bp
from controllers.report_controller import report_bp


def create_app(config_name=None):
    """Application factory supporting development, testing, and production."""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development').lower()
    else:
        config_name = config_name.lower()

    if config_name not in config_by_name:
        raise ValueError(
            f"Unknown config name '{config_name}'. "
            f"Choose from: {', '.join(config_by_name.keys())}"
        )

    app = Flask(
        __name__,
        template_folder='view/templates',
        static_folder='view/static'
    )
    app.config.from_object(config_by_name[config_name])

    if config_name == 'production':
        secret_key = os.environ.get('SECRET_KEY')
        if not secret_key:
            raise ValueError('SECRET_KEY environment variable must be set in production.')
        app.config['SECRET_KEY'] = secret_key

    if config_name != 'testing' and os.environ.get('DATABASE_URL'):
        app.config['SQLALCHEMY_DATABASE_URI'] = os.environ['DATABASE_URL']

    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(expense_bp)
    app.register_blueprint(budget_bp)
    app.register_blueprint(report_bp)

    with app.app_context():
        db.create_all()

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=app.config.get('DEBUG', False), use_reloader=False)