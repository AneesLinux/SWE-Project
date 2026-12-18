from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from models import db
from models.user import User

auth_bp = Blueprint('auth', __name__)

SUPPORTED_CURRENCIES = ['EGP', 'USD', 'EUR', 'GBP', 'SAR', 'AED']


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('expenses.list_expenses'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not username or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('register.html')

        if User.query.filter((User.email == email) | (User.username == username)).first():
            flash('Username or email already exists.', 'danger')
            return render_template('register.html')

        new_user = User(username=username, email=email)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('expenses.list_expenses'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(url_for('expenses.list_expenses'))

        flash('Invalid email or password.', 'danger')

    return render_template('login.html')


@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        currency = request.form.get('currency', current_user.currency).strip().upper()
        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')

        if not username:
            flash('Username cannot be empty.', 'danger')
            return render_template('profile.html', currencies=SUPPORTED_CURRENCIES)

        existing = User.query.filter(
            User.username == username,
            User.id != current_user.id
        ).first()
        if existing:
            flash('Username is already taken.', 'danger')
            return render_template('profile.html', currencies=SUPPORTED_CURRENCIES)

        if currency not in SUPPORTED_CURRENCIES:
            flash('Unsupported currency selected.', 'danger')
            return render_template('profile.html', currencies=SUPPORTED_CURRENCIES)

        if new_password:
            if not current_password or not current_user.check_password(current_password):
                flash('Current password is incorrect.', 'danger')
                return render_template('profile.html', currencies=SUPPORTED_CURRENCIES)
            if len(new_password) < 6:
                flash('New password must be at least 6 characters.', 'danger')
                return render_template('profile.html', currencies=SUPPORTED_CURRENCIES)
            current_user.set_password(new_password)

        current_user.username = username
        current_user.currency = currency
        db.session.commit()

        flash('Profile updated successfully!', 'success')
        return redirect(url_for('auth.profile'))

    return render_template('profile.html', currencies=SUPPORTED_CURRENCIES)


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))