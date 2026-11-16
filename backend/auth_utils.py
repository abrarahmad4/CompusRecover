"""
CampusRecover - Authentication and Security Utilities
Provides decorators for route protection, role checking, and safe file uploads.
"""

import os
import uuid
from functools import wraps
from flask import session, redirect, url_for, flash, request, current_app, g
from werkzeug.utils import secure_filename
from backend.models.user import User


def login_required(f):
    """
    Decorator requiring the user to be authenticated in session.
    Redirects to the login route if unauthenticated.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or g.user is None:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function


def role_required(*roles):
    """
    Decorator requiring the logged-in user to have a specific role.
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session or g.user is None:
                flash('Please log in to continue.', 'warning')
                return redirect(url_for('auth.login'))
            if g.user.role not in roles and g.user.role != 'admin':
                flash('You do not have permission to perform this action.', 'danger')
                return redirect(url_for('main.index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def allowed_file(filename: str) -> bool:
    """Verifies that the uploaded file has an allowed image extension."""
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in current_app.config.get('ALLOWED_EXTENSIONS', {'png', 'jpg', 'jpeg', 'gif', 'webp'})


def save_upload_file(file_storage) -> str:
    """
    Saves an uploaded image file securely with a unique identifier to prevent collisions.
    Returns the generated filename.
    """
    if not file_storage or not file_storage.filename:
        return None

    filename = secure_filename(file_storage.filename)
    if not allowed_file(filename):
        return None

    # Generate a unique prefix
    ext = filename.rsplit('.', 1)[1].lower()
    unique_filename = f"{uuid.uuid4().hex[:12]}_{secure_filename(filename)}"

    upload_folder = current_app.config.get('UPLOAD_FOLDER')
    os.makedirs(upload_folder, exist_ok=True)

    dest_path = os.path.join(upload_folder, unique_filename)
    file_storage.save(dest_path)
    return unique_filename
