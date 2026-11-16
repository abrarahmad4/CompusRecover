"""
CampusRecover - Items Blueprint Routes
Handles listing, searching, filtering, reporting, updating, deleting,
and ownership claims with privacy protections for sensitive items.
"""

import os
from datetime import datetime, date, timezone
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, g, abort, current_app
)
from backend.extensions import db
from backend.models.item import Item
from backend.models.claim import Claim
from backend.auth_utils import login_required, save_upload_file

item_bp = Blueprint('items', __name__)

ALLOWED_CATEGORIES = [
    'ID card',
    'bag',
    'laptop',
    'phone',
    'books',
    'bottle',
    'keys',
    'earphones',
    'clothing',
    'other'
]

ALLOWED_STATUSES = ['open', 'claimed', 'resolved']


def normalize_category(cat_str: str) -> str:
    """Matches a category case-insensitively to the official list."""
    if not cat_str:
        return ''
    cleaned = cat_str.strip().lower()
    for official in ALLOWED_CATEGORIES:
        if official.lower() == cleaned:
            return official
    return cat_str


@item_bp.route('/')
def list_items():
    """
    Displays lost and found items directory with search and multi-criteria filters:
    category, location, date, status, and item type.
    """
    search_query = request.args.get('q', '').strip()
    category_filter = request.args.get('category', '').strip()
    location_filter = request.args.get('location', '').strip()
    date_filter = request.args.get('date', '').strip()
    type_filter = request.args.get('type', '').strip().lower()
    status_filter = request.args.get('status', '').strip().lower()

    query = Item.query

    # Keyword search across title, description, and location
    if search_query:
        like_pattern = f"%{search_query}%"
        query = query.filter(
            (Item.title.ilike(like_pattern)) |
            (Item.description.ilike(like_pattern)) |
            (Item.location.ilike(like_pattern))
        )

    # Category filter (case-insensitive)
    if category_filter and category_filter != 'all':
        norm_cat = normalize_category(category_filter)
        query = query.filter(Item.category.ilike(norm_cat))

    # Location filter
    if location_filter:
        query = query.filter(Item.location.ilike(f"%{location_filter}%"))

    # Date filter (YYYY-MM-DD)
    if date_filter:
        try:
            parsed_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
            query = query.filter(Item.date_lost_or_found == parsed_date)
        except ValueError:
            pass  # Ignore invalid date formats gracefully

    # Type filter ('lost' or 'found')
    if type_filter and type_filter in {'lost', 'found'}:
        query = query.filter(Item.item_type == type_filter)

    # Status filter ('open', 'claimed', 'resolved')
    if status_filter and status_filter in ALLOWED_STATUSES:
        query = query.filter(Item.status == status_filter)

    items = query.order_by(Item.created_at.desc()).all()

    return render_template(
        'items/list.html',
        items=items,
        search_query=search_query,
        selected_category=category_filter,
        location_filter=location_filter,
        date_filter=date_filter,
        selected_type=type_filter,
        selected_status=status_filter,
        categories=ALLOWED_CATEGORIES
    )


@item_bp.route('/<int:item_id>')
def item_detail(item_id: int):
    """
    Displays the detail page for a specific lost or found item.
    Enforces privacy for found ID cards and displays claim actions.
    """
    item = db.session.get(Item, item_id)
    if item is None:
        abort(404)

    is_owner = (
        g.user is not None and
        (g.user.id == item.reporter_id or g.user.role == 'admin')
    )

    user_claim = item.user_claim(g.user) if g.user else None
    claims = item.claims if is_owner else []

    # Safe display description (masks ID card numbers for public viewers)
    display_description = item.get_public_description(viewer=g.user)

    return render_template(
        'items/detail.html',
        item=item,
        is_owner=is_owner,
        user_claim=user_claim,
        claims=claims,
        display_description=display_description
    )


@item_bp.route('/report-lost', methods=['GET', 'POST'])
@login_required
def report_lost():
    """Allows authenticated campus students/staff to report a lost item."""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        category = normalize_category(request.form.get('category', ''))
        location = request.form.get('location', '').strip()
        date_str = request.form.get('date_lost_or_found', '').strip()
        description = request.form.get('description', '').strip()
        photo = request.files.get('photo')

        errors = []
        if not title or len(title) < 2 or len(title) > 150:
            errors.append('Title must be between 2 and 150 characters.')
        if category not in ALLOWED_CATEGORIES:
            errors.append('Please select a valid category.')
        if not location or len(location) < 2 or len(location) > 150:
            errors.append('Location must be between 2 and 150 characters.')
        if not description or len(description) < 5:
            errors.append('Description must be at least 5 characters long.')

        # Parse date
        event_date = date.today()
        if date_str:
            try:
                event_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                errors.append('Date must be in YYYY-MM-DD format.')

        # Handle image upload if provided
        image_filename = None
        if photo and photo.filename:
            image_filename = save_upload_file(photo)
            if image_filename is None:
                errors.append('Invalid image file. Allowed formats: PNG, JPG, JPEG, GIF, WEBP.')

        if errors:
            for err in errors:
                flash(err, 'danger')
            return render_template(
                'items/report_lost.html',
                title=title,
                category=category,
                location=location,
                date_str=date_str,
                description=description,
                categories=ALLOWED_CATEGORIES
            )

        new_item = Item(
            title=title,
            category=category,
            location=location,
            date_lost_or_found=event_date,
            description=description,
            item_type='lost',
            status='open',
            image_filename=image_filename,
            reporter_id=g.user.id
        )

        db.session.add(new_item)
        db.session.commit()

        flash('Lost item reported successfully!', 'success')
        return redirect(url_for('items.item_detail', item_id=new_item.id))

    return render_template(
        'items/report_lost.html',
        categories=ALLOWED_CATEGORIES,
        today_date=date.today().isoformat()
    )


@item_bp.route('/report-found', methods=['GET', 'POST'])
@login_required
def report_found():
    """Allows authenticated campus students/staff to report an item found on campus."""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        category = normalize_category(request.form.get('category', ''))
        location = request.form.get('location', '').strip()
        date_str = request.form.get('date_lost_or_found', '').strip()
        description = request.form.get('description', '').strip()
        photo = request.files.get('photo')

        errors = []
        if not title or len(title) < 2 or len(title) > 150:
            errors.append('Title must be between 2 and 150 characters.')
        if category not in ALLOWED_CATEGORIES:
            errors.append('Please select a valid category.')
        if not location or len(location) < 2 or len(location) > 150:
            errors.append('Location must be between 2 and 150 characters.')
        if not description or len(description) < 5:
            errors.append('Description must be at least 5 characters long.')

        # Parse date
        event_date = date.today()
        if date_str:
            try:
                event_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                errors.append('Date must be in YYYY-MM-DD format.')

        # Handle image upload if provided
        image_filename = None
        if photo and photo.filename:
            image_filename = save_upload_file(photo)
            if image_filename is None:
                errors.append('Invalid image file. Allowed formats: PNG, JPG, JPEG, GIF, WEBP.')

        if errors:
            for err in errors:
                flash(err, 'danger')
            return render_template(
                'items/report_found.html',
                title=title,
                category=category,
                location=location,
                date_str=date_str,
                description=description,
                categories=ALLOWED_CATEGORIES
            )

        new_item = Item(
            title=title,
            category=category,
            location=location,
            date_lost_or_found=event_date,
            description=description,
            item_type='found',
            status='open',
            image_filename=image_filename,
            reporter_id=g.user.id
        )

        db.session.add(new_item)
        db.session.commit()

        flash('Found item report submitted successfully! Thank you.', 'success')
        return redirect(url_for('items.item_detail', item_id=new_item.id))

    return render_template(
        'items/report_found.html',
        categories=ALLOWED_CATEGORIES,
        today_date=date.today().isoformat()
    )


@item_bp.route('/<int:item_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_item(item_id: int):
    """
    Allows the owner or an admin to edit item details or change its status.
    Prevents unauthorized editing on the backend.
    """
    item = db.session.get(Item, item_id)
    if item is None:
        abort(404)

    # Authorization Check
    if item.reporter_id != g.user.id and g.user.role != 'admin':
        flash("You are not authorized to edit another user's item.", 'danger')
        abort(403)

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        category = normalize_category(request.form.get('category', ''))
        location = request.form.get('location', '').strip()
        description = request.form.get('description', '').strip()
        status = request.form.get('status', '').strip().lower()
        photo = request.files.get('photo')

        errors = []
        if not title or len(title) < 2 or len(title) > 150:
            errors.append('Title must be between 2 and 150 characters.')
        if category not in ALLOWED_CATEGORIES:
            errors.append('Please select a valid category.')
        if not location or len(location) < 2 or len(location) > 150:
            errors.append('Location must be between 2 and 150 characters.')
        if not description or len(description) < 5:
            errors.append('Description must be at least 5 characters long.')
        if status not in ALLOWED_STATUSES:
            errors.append('Invalid status value.')

        if photo and photo.filename:
            uploaded_filename = save_upload_file(photo)
            if uploaded_filename:
                # Remove previous image file if exists
                if item.image_filename:
                    old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], item.image_filename)
                    if os.path.exists(old_path):
                        try:
                            os.remove(old_path)
                        except OSError:
                            pass
                item.image_filename = uploaded_filename
            else:
                errors.append('Invalid image format.')

        if errors:
            for err in errors:
                flash(err, 'danger')
            return render_template(
                'items/edit.html',
                item=item,
                categories=ALLOWED_CATEGORIES,
                statuses=ALLOWED_STATUSES
            )

        item.title = title
        item.category = category
        item.location = location
        item.description = description
        item.status = status

        db.session.commit()
        flash('Item listing updated successfully.', 'success')
        return redirect(url_for('items.item_detail', item_id=item.id))

    return render_template(
        'items/edit.html',
        item=item,
        categories=ALLOWED_CATEGORIES,
        statuses=ALLOWED_STATUSES
    )


@item_bp.route('/<int:item_id>/delete', methods=['POST'])
@login_required
def delete_item(item_id: int):
    """
    Allows the owner or an admin to delete an item listing.
    Prevents unauthorized deletion on the backend.
    """
    item = db.session.get(Item, item_id)
    if item is None:
        abort(404)

    # Authorization Check
    if item.reporter_id != g.user.id and g.user.role != 'admin':
        flash("You are not authorized to delete another user's item.", 'danger')
        abort(403)

    # Clean up uploaded image if exists
    if item.image_filename:
        image_path = os.path.join(current_app.config['UPLOAD_FOLDER'], item.image_filename)
        if os.path.exists(image_path):
            try:
                os.remove(image_path)
            except OSError:
                pass

    db.session.delete(item)
    db.session.commit()

    flash('Item listing deleted successfully.', 'success')
    return redirect(url_for('items.list_items'))


# ============================================================
# Ownership Claims & Handover Confirmation Routes
# ============================================================

@item_bp.route('/<int:item_id>/claim', methods=['POST'])
@login_required
def submit_claim(item_id: int):
    """
    Allows an authenticated student to submit an ownership claim with private verification details
    for a found item.
    """
    item = db.session.get(Item, item_id)
    if item is None:
        abort(404)

    # 1. Check: cannot claim own reported item
    if item.reporter_id == g.user.id:
        flash('You cannot claim an item that you reported.', 'warning')
        return redirect(url_for('items.item_detail', item_id=item.id))

    # 2. Check: can only claim found items
    if item.item_type != 'found':
        flash('Ownership claims can only be submitted for found items.', 'warning')
        return redirect(url_for('items.item_detail', item_id=item.id))

    # 3. Check: item cannot be already resolved
    if item.status == 'resolved':
        flash('This item has already been resolved and returned to its owner.', 'info')
        return redirect(url_for('items.item_detail', item_id=item.id))

    # 4. Check: duplicate pending/approved claim
    existing_claim = Claim.query.filter_by(
        item_id=item.id,
        claimant_id=g.user.id
    ).first()

    if existing_claim and existing_claim.status in {'pending', 'approved'}:
        flash('You already have an active claim submitted for this item.', 'info')
        return redirect(url_for('items.item_detail', item_id=item.id))

    verification_details = request.form.get('verification_details', '').strip()
    contact_info = request.form.get('contact_info', '').strip()

    if not verification_details or len(verification_details) < 5:
        flash('Please provide sufficient verification details (at least 5 characters) to prove ownership.', 'danger')
        return redirect(url_for('items.item_detail', item_id=item.id))

    new_claim = Claim(
        item_id=item.id,
        claimant_id=g.user.id,
        verification_details=verification_details,
        contact_info=contact_info or g.user.email,
        status='pending'
    )

    db.session.add(new_claim)
    db.session.commit()

    flash('Your ownership claim has been submitted. Campus administrators will review your verification details privately.', 'success')
    return redirect(url_for('items.item_detail', item_id=item.id))


@item_bp.route('/claims/<int:claim_id>/status', methods=['POST'])
@login_required
def update_claim_status(claim_id: int):
    """
    Allows only authorized administrators to review claims:
    approve, reject, or record confirmed handover.
    Enforces that only approved claims can be marked as handed over.
    """
    claim = db.session.get(Claim, claim_id)
    if claim is None:
        abort(404)

    item = claim.item

    # Authorization Check: strictly restricted to authorized admins
    if g.user.role != 'admin':
        flash('Only authorized administrators can review, approve, or reject ownership claims.', 'danger')
        abort(403)

    new_status = request.form.get('status', '').strip().lower()
    reviewer_notes = request.form.get('reviewer_notes', '').strip()

    if new_status not in {'approved', 'rejected', 'handed_over'}:
        flash('Invalid claim status action.', 'danger')
        return redirect(url_for('items.item_detail', item_id=item.id))

    # Requirement 5: Approved claims can be marked as handed over.
    # Claim must have status 'approved' before handover can be confirmed.
    if new_status == 'handed_over' and claim.status != 'approved':
        flash('Only approved claims can be marked as handed over.', 'warning')
        return redirect(url_for('items.item_detail', item_id=item.id))

    claim.status = new_status
    if reviewer_notes:
        claim.reviewer_notes = reviewer_notes

    if new_status == 'approved':
        item.status = 'claimed'
        flash(f'Claim by {claim.claimant.name} has been approved. The item status is now Claimed.', 'success')
    elif new_status == 'handed_over':
        claim.handover_confirmed_at = datetime.now(timezone.utc)
        item.status = 'resolved'
        flash(f'Handover confirmed with {claim.claimant.name}! The item has been marked as Resolved.', 'success')
    elif new_status == 'rejected':
        # If rejecting, if no other claims are approved, keep item open
        other_approved = any(c.status in {'approved', 'handed_over'} for c in item.claims if c.id != claim.id)
        if not other_approved and item.status == 'claimed':
            item.status = 'open'
        flash(f'Claim by {claim.claimant.name} has been rejected.', 'info')

    db.session.commit()

    # If action was submitted from admin dashboard, redirect there; otherwise back to item detail
    referer = request.referrer
    if referer and '/admin' in referer:
        return redirect(url_for('admin.dashboard'))
    return redirect(url_for('items.item_detail', item_id=item.id))
