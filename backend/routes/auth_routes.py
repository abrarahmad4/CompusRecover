"""
CampusRecover - Authentication Blueprint Routes
Handles user registration, login, logout, password hashing, university domain validation,
and student profile management.
"""

import re
from urllib.parse import urlparse
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, session, g, current_app
)
from backend.extensions import db
from backend.models.user import User
from backend.models.claim import Claim
from backend.auth_utils import login_required

auth_bp = Blueprint('auth', __name__)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_safe_redirect(target: str) -> bool:
    """Verifies that the target redirect URL is internal and safe."""
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.netloc and target.startswith('/') and not target.startswith('//')


def validate_email_domain(email: str) -> tuple[bool, str]:
    """
    Validates whether the email domain matches allowed university domains if configured.
    Returns (is_valid, error_message).
    """
    allowed_domains_cfg = current_app.config.get("ALLOWED_EMAIL_DOMAINS", "").strip()
    if not allowed_domains_cfg:
        # No domain restriction configured; accepts any valid email format
        return True, ""

    allowed_domains = [d.strip().lower() for d in allowed_domains_cfg.split(",") if d.strip()]
    if not allowed_domains:
        return True, ""

    if "@" not in email:
        return False, "Invalid email address format."

    domain = email.split("@")[-1].lower()
    if domain not in allowed_domains:
        domains_formatted = ", ".join(f"@{d}" for d in allowed_domains)
        return False, f"Registration is restricted to university email accounts ({domains_formatted})."

    return True, ""


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Handles campus user registration with input validation, domain check, and password hashing."""
    if g.user is not None:
        return redirect(url_for('items.list_items'))

    allowed_domains_hint = current_app.config.get("ALLOWED_EMAIL_DOMAINS", "").strip()

    if request.method == 'POST':
        name = (request.form.get('name') or request.form.get('full_name') or '').strip()
        email = (request.form.get('email') or request.form.get('college_email') or '').strip().lower()
        password = request.form.get('password', '')
        # Only permit 'student' or 'staff'; admin roles cannot be self-assigned during registration
        requested_role = (request.form.get('role') or 'student').strip().lower()
        role = 'staff' if requested_role == 'staff' else 'student'

        errors = []
        if not name or len(name) < 2 or len(name) > 100:
            errors.append('Name must be between 2 and 100 characters.')

        if not email or not EMAIL_REGEX.match(email):
            errors.append('Please provide a valid email address.')
        else:
            is_valid_domain, domain_err = validate_email_domain(email)
            if not is_valid_domain:
                errors.append(domain_err)

        if not password or len(password) < 6:
            errors.append('Password must be at least 6 characters long.')

        # Check existing user
        if not errors:
            existing_user = User.query.filter_by(email=email).first()
            if existing_user:
                errors.append('An account with this email address already exists.')

        if errors:
            for err in errors:
                flash(err, 'danger')
            return render_template(
                'register.html',
                name=name,
                email=email,
                role=role,
                allowed_domains_hint=allowed_domains_hint
            )

        new_user = User(
            name=name,
            email=email,
            role=role
        )
        new_user.set_password(password)

        db.session.add(new_user)
        db.session.commit()

        flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template(
        'register.html',
        allowed_domains_hint=allowed_domains_hint
    )


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Handles campus user login with credential verification."""
    if g.user is not None:
        return redirect(url_for('items.list_items'))

    if request.method == 'POST':
        email = (request.form.get('email') or request.form.get('college_email') or '').strip().lower()
        password = request.form.get('password', '')

        if not email or not password:
            flash('Please enter both email and password.', 'danger')
            return render_template('login.html', email=email)

        user = User.query.filter_by(email=email).first()

        if user is None or not user.check_password(password):
            flash('Invalid email or password.', 'danger')
            return render_template('login.html', email=email)

        # Establish user session
        session.clear()
        session['user_id'] = user.id
        session['user_name'] = user.name
        session['user_role'] = user.role

        flash(f'Welcome back, {user.name}!', 'success')

        next_page = request.args.get('next')
        if next_page and is_safe_redirect(next_page):
            return redirect(next_page)
        return redirect(url_for('items.list_items'))

    return render_template('login.html')


@auth_bp.route('/logout', methods=['GET', 'POST'])
def logout():
    """Clears user session and logs out."""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.index'))


@auth_bp.route('/profile')
@login_required
def profile():
    """
    Displays the authenticated student/staff profile page,
    including their reported items, submitted claims, and claims received.
    """
    user = g.user
    reported_items = user.items
    submitted_claims = user.claims

    # Claims received on items reported by this user
    reported_item_ids = [item.id for item in reported_items]
    received_claims = []
    if reported_item_ids:
        received_claims = (
            Claim.query.filter(Claim.item_id.in_(reported_item_ids))
            .order_by(Claim.created_at.desc())
            .all()
        )

    return render_template(
        'profile.html',
        user=user,
        reported_items=reported_items,
        submitted_claims=submitted_claims,
        received_claims=received_claims
    )


# ============================================================
# Official University Single Sign-On (SSO) Routes
# Kept strictly separate from local development authentication
# ============================================================

def handle_sso_user_assertion(email: str, name: str = "", asserted_role: str = None) -> tuple[User, bool]:
    """
    Safely resolves or creates a user account from an authorized University SSO assertion.

    SECURITY ENFORCEMENTS:
    1. Privilege Escalation Prevention: SSO login CANNOT automatically grant the 'admin' role.
       External claims asserting 'admin' are explicitly downgraded to 'student'.
       Admin rights can only be assigned through authorized local admin controls or development CLI.
    2. Password Protection: Passwords are never logged, echoed, or accepted from SSO.
       A secure random token is generated for the password hash so password logins cannot be guessed.
    """
    import secrets

    email = (email or '').strip().lower()
    name = (name or '').strip() or email.split('@')[0].replace('.', ' ').title()

    # Never permit 'admin' role to be asserted via SSO
    safe_role = 'staff' if asserted_role == 'staff' else 'student'

    user = User.query.filter_by(email=email).first()
    is_new = False

    if user is None:
        user = User(
            name=name,
            email=email,
            role=safe_role
        )
        # Set an unguessable random token hash to prevent password-based brute force
        user.set_password(secrets.token_urlsafe(32))
        db.session.add(user)
        db.session.commit()
        is_new = True
    else:
        # Existing user: update name if provided, but NEVER elevate role to admin via SSO
        if name and not user.name:
            user.name = name
            db.session.commit()

    return user, is_new


@auth_bp.route('/sso')
@auth_bp.route('/sso/login')
def sso_login():
    """
    Handles University Single Sign-On initiation.
    If official university identity provider credentials have not been supplied
    by University IT, displays an informative 'Configuration Pending' state with exact
    application registration specifications, without inventing placeholder credentials.
    """
    sso_enabled = current_app.config.get('UNIVERSITY_SSO_ENABLED', False)
    client_id = current_app.config.get('UNIVERSITY_SSO_CLIENT_ID', '').strip()
    metadata_url = current_app.config.get('UNIVERSITY_SSO_METADATA_URL', '').strip()
    provider_name = current_app.config.get('UNIVERSITY_SSO_PROVIDER_NAME', '').strip() or 'University Identity Provider'

    is_configured = bool(sso_enabled and client_id and metadata_url)

    try:
        callback_url = url_for('auth.sso_callback', _external=True)
    except Exception:
        callback_url = '/auth/sso/callback'

    if not is_configured:
        return render_template(
            'auth/sso_pending.html',
            is_configured=False,
            provider_name=provider_name,
            callback_url=callback_url
        ), 200

    flash(f'Redirecting to {provider_name}...', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/sso/callback')
def sso_callback():
    """
    Callback handler for official university identity provider redirects.
    Enforces that SSO is configuration-pending until authorized IT provisioning is supplied.
    """
    sso_enabled = current_app.config.get('UNIVERSITY_SSO_ENABLED', False)
    client_id = current_app.config.get('UNIVERSITY_SSO_CLIENT_ID', '').strip()
    metadata_url = current_app.config.get('UNIVERSITY_SSO_METADATA_URL', '').strip()

    if not (sso_enabled and client_id and metadata_url):
        flash(
            'University Single Sign-On is currently awaiting IT application registration. '
            'Please sign in using your campus email and password.',
            'warning'
        )
        return redirect(url_for('auth.login'))

    flash('SSO authentication callback received.', 'info')
    return redirect(url_for('main.index'))

