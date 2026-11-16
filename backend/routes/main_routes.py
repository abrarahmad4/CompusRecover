"""
CampusRecover - Main Blueprint Routes
Handles general pages such as the landing page, dashboard, and about page.
"""

from flask import Blueprint, render_template
from backend.models.item import Item

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Renders the landing page with recent lost & found listings and summary metrics."""
    recent_items = Item.query.order_by(Item.created_at.desc()).limit(6).all()
    total_items = Item.query.count()
    total_resolved = Item.query.filter_by(status='resolved').count()

    return render_template(
        'index.html',
        recent_items=recent_items,
        total_items=total_items,
        total_resolved=total_resolved
    )


@main_bp.route('/about')
def about():
    """Renders the about page detailing campus verification guidelines."""
    return render_template('about.html')
