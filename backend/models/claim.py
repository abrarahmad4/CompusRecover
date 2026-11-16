"""
CampusRecover - Claim Model
Represents an ownership claim submitted by a student for a lost or found item.
Contains private verification details accessible only by the reporter and authorized administrators.
"""

from datetime import datetime, timezone
from backend.extensions import db


class Claim(db.Model):
    """
    Claim database model.
    Tracks claimant, item, private verification details, status, and handover confirmation.
    """
    __tablename__ = 'claims'

    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(
        db.Integer,
        db.ForeignKey('items.id', ondelete='CASCADE'),
        nullable=False
    )
    claimant_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False
    )
    # Private verification information (e.g., unique scratches, serial number, lockscreen image, student ID details)
    verification_details = db.Column(db.Text, nullable=False)
    contact_info = db.Column(db.String(120), nullable=True)

    # Status: 'pending', 'approved', 'rejected', 'handed_over'
    status = db.Column(db.String(20), default='pending', nullable=False)
    reviewer_notes = db.Column(db.Text, nullable=True)

    handover_confirmed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    def is_visible_to(self, user) -> bool:
        """
        Determines whether a user is authorized to inspect this claim's private verification details.
        Only the claimant, the item reporter, or an administrator have access.
        """
        if user is None:
            return False
        if user.role == 'admin':
            return True
        if user.id == self.claimant_id:
            return True
        if self.item and user.id == self.item.reporter_id:
            return True
        return False

    def __repr__(self) -> str:
        return f'<Claim id={self.id} item_id={self.item_id} claimant_id={self.claimant_id} status={self.status}>'
