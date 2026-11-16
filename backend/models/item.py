"""
CampusRecover - Item Model
Represents lost and found item reports submitted by campus members.
Includes privacy guards for sensitive items such as university ID cards.
"""

from datetime import datetime, timezone, date
from backend.extensions import db


class Item(db.Model):
    """
    Item database model for lost & found listings.
    Tracks title, description, category, location, event date, item type, status, image, and reporter.
    """
    __tablename__ = 'items'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    # Categories: ID card, bag, laptop, phone, books, bottle, keys, earphones, clothing, other
    category = db.Column(db.String(50), nullable=False)
    location = db.Column(db.String(150), nullable=False)
    date_lost_or_found = db.Column(db.Date, nullable=True, default=date.today)
    item_type = db.Column(db.String(10), nullable=False)  # 'lost' or 'found'
    status = db.Column(db.String(20), default='open', nullable=False)  # 'open', 'claimed', 'resolved'
    image_filename = db.Column(db.String(255), nullable=True)
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Foreign key referencing the reporter
    reporter_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False
    )

    # Relationship to claims
    claims = db.relationship(
        'Claim',
        backref='item',
        lazy=True,
        cascade='all, delete-orphan',
        order_by='Claim.created_at.desc()'
    )

    # Backward compatibility property
    @property
    def user_id(self) -> int:
        return self.reporter_id

    @property
    def is_lost(self) -> bool:
        return self.item_type.lower() == 'lost'

    @property
    def is_found(self) -> bool:
        return self.item_type.lower() == 'found'

    @property
    def is_id_card(self) -> bool:
        return self.category.strip().lower() == 'id card'

    def get_public_description(self, viewer=None) -> str:
        """
        Returns description with privacy masking for found ID cards.
        Full details are visible only to the reporter, an administrator, or an approved claimant.
        """
        if self.is_id_card and self.is_found:
            is_authorized = (
                viewer is not None and (
                    viewer.id == self.reporter_id or
                    viewer.role == 'admin' or
                    any(c.claimant_id == viewer.id and c.status in {'approved', 'handed_over'} for c in self.claims)
                )
            )
            if not is_authorized:
                return (
                    "[PRIVACY PROTECTED] Campus ID Card turned in. For the safety and privacy of the student, "
                    "identifying numbers, barcodes, and personal details are concealed. "
                    "If this is your ID card, please submit a claim with verifying identification."
                )
        return self.description

    def user_claim(self, user):
        """Returns the claim submitted by this user, if one exists."""
        if user is None:
            return None
        for claim in self.claims:
            if claim.claimant_id == user.id:
                return claim
        return None

    def __repr__(self) -> str:
        return f'<Item id={self.id} title={self.title} type={self.item_type} status={self.status}>'
