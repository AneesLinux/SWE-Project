"""UserRepository — all User-related SQLAlchemy queries in one place.

Controllers should call these methods instead of querying the model
directly. This keeps the data-access logic separated from HTTP handling
(Repository Pattern, bonus 1C).
"""

from models import db
from models.user import User


class UserRepository:

    @staticmethod
    def get_by_id(user_id):
        """Return a User by primary key, or None."""
        return db.session.get(User, user_id)

    @staticmethod
    def get_by_email(email):
        """Return a User by email address, or None."""
        return User.query.filter_by(email=email).first()

    @staticmethod
    def get_by_username(username):
        """Return a User by username, or None."""
        return User.query.filter_by(username=username).first()

    @staticmethod
    def email_or_username_exists(email, username):
        """True if any user has this email OR username already."""
        return User.query.filter(
            (User.email == email) | (User.username == username)
        ).first() is not None

    @staticmethod
    def username_taken_by_other(username, exclude_user_id):
        """True if username belongs to a different user."""
        return User.query.filter(
            User.username == username,
            User.id != exclude_user_id
        ).first() is not None

    @staticmethod
    def save(user):
        """Add a new user and commit."""
        db.session.add(user)
        db.session.commit()

    @staticmethod
    def commit():
        """Commit any pending changes."""
        db.session.commit()
