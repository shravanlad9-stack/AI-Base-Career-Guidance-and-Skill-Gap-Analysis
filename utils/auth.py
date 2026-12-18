import re
from functools import wraps
from flask import session, redirect, url_for, flash, request, render_template, jsonify

def login_required(f):
    """
    Decorator that ensures a user is logged into the application.
    Redirects unauthenticated users to the login route.
    Verifies that the account is active.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_id = session.get('user_id')
        if not user_id:
            if request.path.startswith('/api/') or request.is_json or request.headers.get('Accept') == 'application/json':
                return jsonify({'success': False, 'error': 'Unauthorized: Please log in'}), 401
            flash('Please sign in to access this page.', 'warning')
            return redirect(url_for('auth.login', next=request.url))

        # Enforce account deactivation check
        from database.db import Database
        u_check = Database.get_user_by_id(user_id)
        if isinstance(u_check, dict) and u_check.get('is_active') == 0:
            session.clear()
            if request.path.startswith('/api/') or request.is_json or request.headers.get('Accept') == 'application/json':
                return jsonify({'success': False, 'error': 'Forbidden: Account deactivated'}), 403
            flash('Your account has been deactivated. Please contact an administrator.', 'danger')
            return redirect(url_for('auth.login'))

        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """
    Decorator that ensures the logged-in user possesses admin privileges.
    Returns 401 for unauthenticated API requests, 403 for unauthorized non-admin users,
    or renders 403 Forbidden page for non-admin browser requests.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        is_api = request.path.startswith('/api/') or request.is_json or request.headers.get('Accept') == 'application/json'

        if not session.get('user_id'):
            if is_api:
                return jsonify({'success': False, 'error': 'Unauthorized: Please sign in as administrator'}), 401
            flash('Please sign in to access administrative features.', 'warning')
            return redirect(url_for('auth.login', next=request.url))

        if session.get('user_role') != 'admin':
            if is_api:
                return jsonify({'success': False, 'error': 'Forbidden: Administrator privileges required'}), 403
            return render_template('403.html'), 403

        # Verify admin account is active
        from database.db import Database
        u_check = Database.get_user_by_id(session['user_id'])
        if isinstance(u_check, dict) and u_check.get('is_active') == 0:
            session.clear()
            if is_api:
                return jsonify({'success': False, 'error': 'Forbidden: Account deactivated'}), 403
            flash('Your administrator account has been deactivated.', 'danger')
            return redirect(url_for('auth.login'))

        return f(*args, **kwargs)
    return decorated_function

def is_valid_email(email):
    """Validates email syntax structure using regular expressions."""
    if not email or not isinstance(email, str):
        return False
    email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(email_regex, email.strip()) is not None

def is_valid_password(password):
    """
    Validates password length and strength.
    Requires minimum 8 characters.
    """
    if not password or len(password) < 8:
        return False
    return True
