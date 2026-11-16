"""
CampusRecover - User Model
Represents students, faculty, and administrative users on campus.
"""

from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from backend.extensions import db


class User(db.Model):
    """
    User database model.
    Stores campus credentials, secure password hash, role, reported items, and ownership claims.
    """
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='student')  # 'student', 'staff', 'admin'
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Relationships
    items = db.relationship(
        'Item',
        backref='reporter',
        lazy=True,
        cascade='all, delete-orphan',
        order_by='Item.created_at.desc()'
    )

    claims = db.relationship(
        'Claim',
        backref='claimant',
        lazy=True,
        cascade='all, delete-orphan',
        order_by='Claim.created_at.desc()'
    )

    def set_password(self, password: str) -> None:
        """Securely hashes and sets the user's password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Verifies the plain-text password against the stored secure hash."""
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self) -> bool:
        return self.role == 'admin'

    # Backward compatibility properties
    @property
    def full_name(self) -> str:
        return self.name

    @property
    def college_email(self) -> str:
        return self.email

    def __repr__(self) -> str:
        return f'<User id={self.id} email={self.email} role={self.role}>'
