"""
CampusRecover - Administrator Dashboard Blueprint Routes
Provides administrative oversight of items, ownership claims, and campus user accounts.
Strictly restricted to users with the 'admin' role.
"""

from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, g, abort
)
from backend.extensions import db
from backend.models.user import User
from backend.models.item import Item
from backend.models.claim import Claim
from backend.auth_utils import login_required, role_required

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


@admin_bp.route('/')
@login_required
@role_required('admin')
def dashboard():
    """
    Renders administrative oversight dashboard with system metrics,
    reports, ownership claims, and user management.
    """
    total_items = Item.query.count()
    lost_items = Item.query.filter_by(item_type='lost').count()
    found_items = Item.query.filter_by(item_type='found').count()
    open_items = Item.query.filter_by(status='open').count()
    resolved_items = Item.query.filter_by(status='resolved').count()

    total_claims = Claim.query.count()
    pending_claims = Claim.query.filter_by(status='pending').count()
    approved_claims = Claim.query.filter_by(status='approved').count()
    handed_over_claims = Claim.query.filter_by(status='handed_over').count()

    total_users = User.query.count()
    student_users = User.query.filter_by(role='student').count()
    staff_users = User.query.filter_by(role='staff').count()
    admin_users = User.query.filter_by(role='admin').count()

    recent_items = Item.query.order_by(Item.created_at.desc()).limit(20).all()
    recent_claims = Claim.query.order_by(Claim.created_at.desc()).limit(20).all()
    all_users = User.query.order_by(User.created_at.desc()).all()

    return render_template(
        'admin/dashboard.html',
        total_items=total_items,
        lost_items=lost_items,
        found_items=found_items,
        open_items=open_items,
        resolved_items=resolved_items,
        total_claims=total_claims,
        pending_claims=pending_claims,
        approved_claims=approved_claims,
        handed_over_claims=handed_over_claims,
        total_users=total_users,
        student_users=student_users,
        staff_users=staff_users,
        admin_users=admin_users,
        recent_items=recent_items,
        recent_claims=recent_claims,
        all_users=all_users
    )


@admin_bp.route('/users/<int:user_id>/role', methods=['POST'])
@login_required
@role_required('admin')
def change_user_role(user_id: int):
    """Allows an administrator to modify a user's campus role."""
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)

    new_role = request.form.get('role', '').strip().lower()
    if new_role not in {'student', 'staff', 'admin'}:
        flash('Invalid role specified.', 'danger')
        return redirect(url_for('admin.dashboard'))

    # Security constraint: Admin cannot revoke their own admin status to prevent lockout
    if user.id == g.user.id and new_role != 'admin':
        flash('You cannot revoke your own administrator privileges.', 'danger')
        return redirect(url_for('admin.dashboard'))

    user.role = new_role
    db.session.commit()
    flash(f"Updated role for {user.name} to '{new_role.capitalize()}'.", 'success')
    return redirect(url_for('admin.dashboard'))


@admin_bp.route('/claims/<int:claim_id>/delete', methods=['POST'])
@login_required
@role_required('admin')
def delete_claim(claim_id: int):
    """Allows an administrator to remove invalid or spam claims."""
    claim = db.session.get(Claim, claim_id)
    if claim is None:
        abort(404)

    db.session.delete(claim)
    db.session.commit()
    flash('Claim record removed.', 'info')
    return redirect(url_for('admin.dashboard'))
