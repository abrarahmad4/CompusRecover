"""
CampusRecover - Application Extensions
Instantiates extensions separately to prevent circular imports.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

# SQLAlchemy database instance
db = SQLAlchemy()

# CSRF protection instance
csrf = CSRFProtect()
