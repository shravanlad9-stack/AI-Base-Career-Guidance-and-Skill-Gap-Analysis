from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from database.db import Database
from utils.auth import is_valid_email, is_valid_password

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """
    Handles user registration with strict validation and password hashing.
    """
    if session.get('user_id'):
        return redirect(url_for('dashboard.dashboard'))

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        phone = request.form.get('phone', '').strip()

        # Validation Checks
        if not full_name:
            flash('Please enter your full name.', 'danger')
            return render_template('register.html', full_name=full_name, email=email, phone=phone)

        if not email or not is_valid_email(email):
            flash('Please enter a valid email address.', 'danger')
            return render_template('register.html', full_name=full_name, email=email, phone=phone)

        if not password:
            flash('Password cannot be empty.', 'danger')
            return render_template('register.html', full_name=full_name, email=email, phone=phone)

        if not is_valid_password(password):
            flash('Password must contain at least 8 characters.', 'danger')
            return render_template('register.html', full_name=full_name, email=email, phone=phone)

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html', full_name=full_name, email=email, phone=phone)

        # Check for existing user account
        if Database.check_connection():
            if Database.user_email_exists(email):
                flash('An account with this email already exists.', 'danger')
                return render_template('register.html', full_name=full_name, email=email, phone=phone)

            # Generate password hash
            password_hash = generate_password_hash(password, method='scrypt')
            username = email.split('@')[0].lower()

            # Create user in database
            user_id = Database.create_user(
                username=username,
                email=email,
                password_hash=password_hash,
                role='student',
                full_name=full_name,
                phone=phone
            )

            if user_id:
                Database.log_activity(
                    user_id,
                    'USER_REGISTERED',
                    'New User Registration',
                    f"Account created for {username} ({email})."
                )
                flash('Account created successfully! Please log in.', 'success')
                return redirect(url_for('auth.login'))
            else:
                flash('An error occurred while creating your account. Please try again.', 'danger')
        else:
            # Database offline fallback for setup validation
            flash('Database service unavailable. Please ensure MySQL is configured.', 'danger')

    return render_template('register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """
    Handles user authentication, password verification, and session setup.
    """
    if session.get('user_id'):
        return redirect(url_for('dashboard.dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        next_page = request.args.get('next')

        if not email or not password:
            flash('Invalid email or password.', 'danger')
            return render_template('login.html', email=email)

        # Query Database for User
        if Database.check_connection():
            user = Database.get_user_by_email(email)

            stored_pw = user.get('password_hash') or user.get('password') if user else None
            is_valid = False
            if stored_pw:
                if stored_pw == password:
                    is_valid = True
                else:
                    try:
                        is_valid = check_password_hash(stored_pw, password)
                    except Exception:
                        is_valid = (stored_pw == password)

            if user and is_valid:
                # Enforce active account status check
                if user.get('is_active') is not None and not user.get('is_active'):
                    flash('Your account has been deactivated. Please contact an administrator.', 'danger')
                    return render_template('login.html', email=email)

                # Retrieve profile name if available
                profile = Database.get_user_profile(user['id'])
                display_name = profile['full_name'] if profile and profile.get('full_name') else user['username']

                # Store user identity securely in session
                session.clear()
                session['user_id'] = user['id']
                session['user_name'] = display_name
                session['user_email'] = user['email']
                session['user_role'] = user['role']

                # Log admin login activity
                if user['role'] == 'admin':
                    Database.log_activity(
                        user['id'],
                        'ADMIN_LOGIN',
                        'Administrator Logged In',
                        f"Admin {display_name} accessed the administrative console."
                    )

                flash(f'Welcome back, {display_name}!', 'success')
                
                if next_page and next_page.startswith('/') and not next_page.startswith('//'):
                    return redirect(next_page)
                if user['role'] == 'admin':
                    return redirect(url_for('admin.dashboard'))
                return redirect(url_for('dashboard.dashboard'))
            else:
                flash('Invalid email or password.', 'danger')
        else:
            # Fallback for initial demo testing without MySQL running
            if email == 'admin@system.com' and password == 'admin123456':
                session.clear()
                session['user_id'] = 1
                session['user_name'] = 'Administrator'
                session['user_email'] = email
                session['user_role'] = 'admin'
                flash('Logged in as Administrator (Dev Fallback)', 'success')
                return redirect(url_for('dashboard.dashboard'))

            flash('Invalid email or password.', 'danger')

    return render_template('login.html')


@auth_bp.route('/logout')
def logout():
    """
    Clears current session and redirects to login page.
    """
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))
