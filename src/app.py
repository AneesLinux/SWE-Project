from flask import Flask
from config import Config
from models import db, bcrypt, login_manager
from controllers.auth_controller import auth_bp
from controllers.expense_controller import expense_bp
from controllers.budget_controller import budget_bp
from controllers.report_controller import report_bp
from controllers.evolution_controller import evolution_bp

def create_app():
    app = Flask(
        __name__,
        template_folder='view/templates',
        static_folder='view/static'
    )
    app.config.from_object(Config)

    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(expense_bp)
    app.register_blueprint(budget_bp)
    app.register_blueprint(report_bp)
    app.register_blueprint(evolution_bp)

    with app.app_context():
        db.create_all()

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, use_reloader=False)
