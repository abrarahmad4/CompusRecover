"""
CampusRecover - Application Test Suite
Covers app creation, university authentication, domain restriction, security controls,
authorization, item search/filtering, ownership claims, confirmed handover,
and the administrator dashboard using an isolated test database.
"""

from datetime import date
import pytest
from backend import create_app
from backend.config import Config
from backend.extensions import db
from backend.models.user import User
from backend.models.item import Item
from backend.models.claim import Claim


class TestConfig(Config):
    """Isolated test configuration using an in-memory SQLite database."""
    TESTING = True
    WTF_CSRF_ENABLED = False  # Disable CSRF in tests for direct POST testing
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    SERVER_NAME = 'localhost'
    ALLOWED_EMAIL_DOMAINS = ""


@pytest.fixture
def app():
    """Creates and configures a clean application instance for testing."""
    application = create_app(TestConfig)
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """A test client for dispatching HTTP requests."""
    return app.test_client()


def register_user(client, name="Alice Student", email="alice@campus.edu", password="securepassword123", role="student"):
    """Helper function to register a user."""
    return client.post('/auth/register', data={
        'name': name,
        'email': email,
        'password': password,
        'role': role
    }, follow_redirects=True)


def login_user(client, email="alice@campus.edu", password="securepassword123"):
    """Helper function to log in a user."""
    return client.post('/auth/login', data={
        'email': email,
        'password': password
    }, follow_redirects=True)


# ============================================================
# 1. Application Initialization & Basic Routes
# ============================================================

def test_app_creation_and_config(app):
    """Verifies that the application initializes properly under test configuration."""
    assert app.config['TESTING'] is True
    assert app.config['SQLALCHEMY_DATABASE_URI'] == 'sqlite:///:memory:'


def test_home_page_status(client):
    """Verifies that the home page renders HTTP 200 and branding."""
    response = client.get('/')
    assert response.status_code == 200
    assert b"CampusRecover" in response.data


def test_about_page_status(client):
    """Verifies that the about page renders HTTP 200 and privacy disclaimers."""
    response = client.get('/about')
    assert response.status_code == 200
    assert b"About CampusRecover" in response.data
    assert b"Student ID Card Privacy Protection" in response.data


# ============================================================
# 2. Registration, University Domain Validation & Profile Tests
# ============================================================

def test_user_registration_success(client, app):
    """Tests successful user registration and checks that password is encrypted."""
    response = register_user(client, name="Bob Builder", email="bob@campus.edu", password="mypassword123")
    assert response.status_code == 200
    assert b"Account created successfully" in response.data

    with app.app_context():
        user = User.query.filter_by(email="bob@campus.edu").first()
        assert user is not None
        assert user.name == "Bob Builder"
        assert user.role == "student"
        # Password must NEVER be stored plain-text
        assert user.password_hash != "mypassword123"
        assert user.check_password("mypassword123") is True
        assert user.check_password("wrongpassword") is False


def test_registration_cannot_self_assign_admin(client, app):
    """Verifies that a user cannot self-assign the admin role during registration."""
    register_user(client, name="Sneaky User", email="sneaky@campus.edu", password="sneakypassword", role="admin")

    with app.app_context():
        user = User.query.filter_by(email="sneaky@campus.edu").first()
        assert user is not None
        assert user.role != "admin"
        assert user.role == "student"


def test_configurable_university_email_domain(tmp_path):
    """Verifies that allowed university email domains are enforced when configured."""
    class DomainConfig(TestConfig):
        ALLOWED_EMAIL_DOMAINS = "myuniversity.edu, med.myuniversity.edu"

    dom_app = create_app(DomainConfig)
    dom_client = dom_app.test_client()

    with dom_app.app_context():
        db.create_all()

        # Attempt registration with non-university email
        res_fail = register_user(dom_client, name="External User", email="user@gmail.com", password="password123")
        assert b"restricted to university email accounts" in res_fail.data
        assert User.query.filter_by(email="user@gmail.com").first() is None

        # Registration with allowed domain
        res_ok = register_user(dom_client, name="Student User", email="student@myuniversity.edu", password="password123")
        assert b"Account created successfully" in res_ok.data
        assert User.query.filter_by(email="student@myuniversity.edu").first() is not None


def test_student_profile_page(client):
    """Tests that authenticated users can view their profile and claims dashboard."""
    # Unauthenticated redirect
    res_unauth = client.get('/auth/profile', follow_redirects=False)
    assert res_unauth.status_code == 302

    # Authenticated access
    register_user(client, name="Profile Student", email="profile@campus.edu", password="password123")
    login_user(client, email="profile@campus.edu", password="password123")

    res_auth = client.get('/auth/profile')
    assert res_auth.status_code == 200
    assert b"Profile Student" in res_auth.data
    assert b"profile@campus.edu" in res_auth.data
    assert b"My Reported Items" in res_auth.data


# ============================================================
# 3. Login & Logout Tests
# ============================================================

def test_user_login_and_logout(client):
    """Tests user login with valid credentials, session setting, and logout."""
    register_user(client, name="Eve", email="eve@campus.edu", password="evepassword")

    # Invalid password attempt
    bad_login = login_user(client, email="eve@campus.edu", password="wrongpassword")
    assert b"Invalid email or password" in bad_login.data

    # Valid login
    good_login = login_user(client, email="eve@campus.edu", password="evepassword")
    assert good_login.status_code == 200
    assert b"Welcome back, Eve" in good_login.data

    # Logout
    logout_res = client.post('/auth/logout', follow_redirects=True)
    assert b"You have been logged out" in logout_res.data


# ============================================================
# 4. Item Reporting & 10 Standard Categories Tests
# ============================================================

def test_report_lost_item(client, app):
    """Tests reporting a lost item by an authenticated student."""
    register_user(client, name="Frank", email="frank@campus.edu", password="frankpassword")
    login_user(client, email="frank@campus.edu", password="frankpassword")

    response = client.post('/items/report-lost', data={
        'title': 'Blue Dell Laptop 15-inch',
        'category': 'laptop',
        'location': 'Library 2nd Floor Room 204',
        'date_lost_or_found': '2026-10-25',
        'description': 'Has a Linux penguin sticker on the lid.'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Lost item reported successfully" in response.data
    assert b"Blue Dell Laptop 15-inch" in response.data

    with app.app_context():
        item = Item.query.filter_by(title='Blue Dell Laptop 15-inch').first()
        assert item is not None
        assert item.item_type == 'lost'
        assert item.category == 'laptop'
        assert item.status == 'open'
        assert str(item.date_lost_or_found) == '2026-10-25'
        assert item.reporter.email == 'frank@campus.edu'


def test_report_found_item(client, app):
    """Tests reporting a found item by an authenticated student."""
    register_user(client, name="Grace", email="grace@campus.edu", password="gracepassword")
    login_user(client, email="grace@campus.edu", password="gracepassword")

    response = client.post('/items/report-found', data={
        'title': 'Set of 3 Keys on Red Lanyard',
        'category': 'keys',
        'location': 'Cafeteria table near window',
        'description': 'Contains 3 silver keys and a small USB flash drive.'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Found item report submitted successfully" in response.data
    assert b"Set of 3 Keys on Red Lanyard" in response.data

    with app.app_context():
        item = Item.query.filter_by(title='Set of 3 Keys on Red Lanyard').first()
        assert item is not None
        assert item.item_type == 'found'
        assert item.category == 'keys'
        assert item.reporter.email == 'grace@campus.edu'


# ============================================================
# 5. ID Card Privacy Protections Tests
# ============================================================

def test_found_id_card_privacy_protection(client, app):
    """Verifies that found ID cards conceal private identification details from public viewers."""
    register_user(client, name="Staff Finder", email="finder@campus.edu", password="password123", role="staff")
    login_user(client, email="finder@campus.edu", password="password123")

    # Finder posts found student ID card
    client.post('/items/report-found', data={
        'title': 'Found Student ID Card',
        'category': 'ID card',
        'location': 'Science Building Foyer',
        'description': 'Student Card #987654321 for Jane Doe, Major: Physics.'
    })

    with app.app_context():
        card_item = Item.query.filter_by(title='Found Student ID Card').first()
        card_id = card_item.id

    client.post('/auth/logout')

    # 1. Unauthenticated public view
    pub_res = client.get(f'/items/{card_id}')
    assert b"PRIVACY PROTECTED" in pub_res.data
    assert b"987654321" not in pub_res.data

    # 2. Other logged-in student view
    register_user(client, name="Other Student", email="other@campus.edu", password="password123")
    login_user(client, email="other@campus.edu", password="password123")
    other_res = client.get(f'/items/{card_id}')
    assert b"PRIVACY PROTECTED" in other_res.data
    assert b"987654321" not in other_res.data

    client.post('/auth/logout')

    # 3. Reporter view has access
    login_user(client, email="finder@campus.edu", password="password123")
    finder_res = client.get(f'/items/{card_id}')
    assert b"987654321" in finder_res.data


# ============================================================
# 6. Ownership Claims & Confirmed Handover Tests
# ============================================================

def test_ownership_claim_lifecycle_and_handover(client, app):
    """Tests submitting private verification claim, reviewing it, and confirming handover."""
    # Student A reports a found water bottle
    register_user(client, name="Finder Alice", email="alice@campus.edu", password="password123")
    login_user(client, email="alice@campus.edu", password="password123")
    client.post('/items/report-found', data={
        'title': 'Hydro Flask Yellow Bottle',
        'category': 'bottle',
        'location': 'Gym Locker Room',
        'description': 'Yellow bottle found on top of locker 45.'
    })
    with app.app_context():
        item = Item.query.filter_by(title='Hydro Flask Yellow Bottle').first()
        item_id = item.id
    client.post('/auth/logout')

    # Student B logs in and submits an ownership claim
    register_user(client, name="Owner Bob", email="bob@campus.edu", password="password123")
    login_user(client, email="bob@campus.edu", password="password123")

    claim_res = client.post(f'/items/{item_id}/claim', data={
        'verification_details': 'Bottom has dent on rim and a small NASA sticker on lid.',
        'contact_info': 'bob@campus.edu (Phone: 555-9011)'
    }, follow_redirects=True)

    assert claim_res.status_code == 200
    assert b"Your ownership claim has been submitted" in claim_res.data

    with app.app_context():
        claim = Claim.query.filter_by(item_id=item_id).first()
        assert claim is not None
        assert claim.status == 'pending'
        assert "NASA sticker" in claim.verification_details
        claim_id = claim.id

    # Third student C cannot review or approve the claim
    client.post('/auth/logout')
    register_user(client, name="Intruder Charlie", email="charlie@campus.edu", password="password123")
    login_user(client, email="charlie@campus.edu", password="password123")

    hack_res = client.post(f'/items/claims/{claim_id}/status', data={'status': 'approved'})
    assert hack_res.status_code == 403

    # Finder Alice (ordinary student) also cannot approve claims (Only admins have this authority)
    client.post('/auth/logout')
    login_user(client, email="alice@campus.edu", password="password123")
    alice_approve_res = client.post(f'/items/claims/{claim_id}/status', data={'status': 'approved'})
    assert alice_approve_res.status_code == 403
    client.post('/auth/logout')

    # Authorized Admin logs in to review claim
    with app.app_context():
        admin = User(name="Security Officer", email="security.officer@campus.edu", role="admin")
        admin.set_password("adminpass123")
        db.session.add(admin)
        db.session.commit()

    login_user(client, email="security.officer@campus.edu", password="adminpass123")

    # Admin attempts handover before claim is approved (Requirement 5: Only approved claims can be marked as handed over)
    premature_handover = client.post(f'/items/claims/{claim_id}/status', data={
        'status': 'handed_over'
    }, follow_redirects=True)
    assert b"Only approved claims can be marked as handed over" in premature_handover.data

    # Admin approves claim
    approve_res = client.post(f'/items/claims/{claim_id}/status', data={
        'status': 'approved',
        'reviewer_notes': 'Sticker matches. Meet at library reception.'
    }, follow_redirects=True)
    assert approve_res.status_code == 200
    assert b"has been approved" in approve_res.data

    with app.app_context():
        item = db.session.get(Item, item_id)
        assert item.status == 'claimed'

    # Admin confirms handover on the approved claim
    handover_res = client.post(f'/items/claims/{claim_id}/status', data={
        'status': 'handed_over'
    }, follow_redirects=True)
    assert handover_res.status_code == 200
    assert b"Handover confirmed" in handover_res.data

    with app.app_context():
        item = db.session.get(Item, item_id)
        assert item.status == 'resolved'
        claim = db.session.get(Claim, claim_id)
        assert claim.status == 'handed_over'
        assert claim.handover_confirmed_at is not None


def test_cannot_claim_own_reported_item(client, app):
    """Verifies that a student cannot submit an ownership claim on their own reported item."""
    register_user(client, name="Reporter Dan", email="dan@campus.edu", password="password123")
    login_user(client, email="dan@campus.edu", password="password123")

    client.post('/items/report-lost', data={
        'title': 'Dan Backpack',
        'category': 'bag',
        'location': 'Quad',
        'description': 'Grey bag'
    })
    with app.app_context():
        item_id = Item.query.filter_by(title='Dan Backpack').first().id

    claim_res = client.post(f'/items/{item_id}/claim', data={
        'verification_details': 'It is mine'
    }, follow_redirects=True)
    assert b"You cannot claim an item that you reported" in claim_res.data


# ============================================================
# 7. Item Directory Search & Filters Tests
# ============================================================

def test_directory_search_and_filters(client, app):
    """Tests multi-criteria search by keyword, category, location, and date."""
    with app.app_context():
        user = User(name="Test User", email="user@campus.edu")
        user.set_password("password123")
        db.session.add(user)
        db.session.commit()

        item1 = Item(title="Apple MacBook Pro 14", category="laptop", location="Library Room 101", date_lost_or_found=date(2026, 10, 20), description="Silver M1", item_type="lost", status="open", reporter_id=user.id)
        item2 = Item(title="Leather Key Pouch", category="keys", location="Cafeteria", date_lost_or_found=date(2026, 10, 22), description="3 keys inside", item_type="found", status="open", reporter_id=user.id)
        item3 = Item(title="Winter Beanie Hat", category="clothing", location="Gym Lobby", date_lost_or_found=date(2026, 10, 24), description="Grey wool hat", item_type="lost", status="resolved", reporter_id=user.id)
        db.session.add_all([item1, item2, item3])
        db.session.commit()

    # Search keyword
    res_kw = client.get('/items/?q=MacBook')
    assert b"Apple MacBook Pro 14" in res_kw.data
    assert b"Leather Key Pouch" not in res_kw.data

    # Filter category
    res_cat = client.get('/items/?category=keys')
    assert b"Leather Key Pouch" in res_cat.data
    assert b"Apple MacBook Pro 14" not in res_cat.data

    # Filter location
    res_loc = client.get('/items/?location=Gym')
    assert b"Winter Beanie Hat" in res_loc.data
    assert b"Apple MacBook Pro 14" not in res_loc.data

    # Filter date
    res_date = client.get('/items/?date=2026-10-20')
    assert b"Apple MacBook Pro 14" in res_date.data
    assert b"Leather Key Pouch" not in res_date.data


# ============================================================
# 8. Admin Dashboard & Role Management Tests
# ============================================================

def test_admin_dashboard_access_control(client, app):
    """Verifies that only users with role=='admin' can access the administrator dashboard."""
    # 1. Anonymous visitor
    res_anon = client.get('/admin/', follow_redirects=False)
    assert res_anon.status_code == 302
    assert '/auth/login' in res_anon.headers['Location']

    # 2. Regular student
    register_user(client, name="Ordinary Student", email="student@campus.edu", password="password123", role="student")
    login_user(client, email="student@campus.edu", password="password123")
    res_student = client.get('/admin/', follow_redirects=False)
    # Blocked with redirect or 403
    assert res_student.status_code in {302, 403}

    client.post('/auth/logout')

    # 3. Administrator
    with app.app_context():
        admin_user = User(name="Campus Admin", email="admin@campus.edu", role="admin")
        admin_user.set_password("adminpassword123")
        db.session.add(admin_user)
        db.session.commit()

    login_user(client, email="admin@campus.edu", password="adminpassword123")
    res_admin = client.get('/admin/')
    assert res_admin.status_code == 200
    assert b"Administrative Oversight Dashboard" in res_admin.data
    assert b"Claims Oversight" in res_admin.data


def test_admin_change_user_role_and_cannot_self_demote(client, app):
    """Verifies that an administrator can update user roles but cannot demote themselves."""
    with app.app_context():
        admin = User(name="Master Admin", email="master.admin@campus.edu", role="admin")
        admin.set_password("adminpass")
        student = User(name="Promoted Student", email="target@campus.edu", role="student")
        student.set_password("studentpass")
        db.session.add_all([admin, student])
        db.session.commit()
        admin_id = admin.id
        student_id = student.id

    login_user(client, email="master.admin@campus.edu", password="adminpass")

    # Admin promotes student to staff
    res_promote = client.post(f'/admin/users/{student_id}/role', data={'role': 'staff'}, follow_redirects=True)
    assert res_promote.status_code == 200
    with app.app_context():
        assert db.session.get(User, student_id).role == 'staff'

    # Admin attempts to demote themselves (must be rejected)
    res_self = client.post(f'/admin/users/{admin_id}/role', data={'role': 'student'}, follow_redirects=True)
    assert b"cannot revoke your own administrator privileges" in res_self.data
    with app.app_context():
        assert db.session.get(User, admin_id).role == 'admin'


# ============================================================
# 9. SQLite Configuration & Error Handling Tests
# ============================================================

def test_sqlite_uri_formatting_and_instance_path(tmp_path):
    """Verifies that SQLite URIs use absolute paths with forward slashes on Windows."""
    from backend.config import get_database_uri
    import os

    original_url = os.environ.get("DATABASE_URL")
    try:
        os.environ["DATABASE_URL"] = ""
        uri = get_database_uri()
        assert uri.startswith("sqlite:///")
        assert "campusrecover.db" in uri
        assert "\\" not in uri

        os.environ["DATABASE_URL"] = "sqlite:///custom_dir/test.db"
        rel_uri = get_database_uri()
        assert rel_uri.startswith("sqlite:///")
        assert "custom_dir/test.db" in rel_uri
        assert "\\" not in rel_uri
    finally:
        if original_url is not None:
            os.environ["DATABASE_URL"] = original_url
        else:
            os.environ.pop("DATABASE_URL", None)


# ============================================================
# 10. Sample Dataset Seeding & Listing Tests
# ============================================================

def test_sample_dataset_seeding_and_idempotency(app, client):
    """Verifies that the seed script populates 20 fictional items and is idempotent."""
    from seed_data import seed_database

    with app.app_context():
        # 1. Run seed script in test application context
        seed_database(app)

        # 2. Verify total items is exactly 20
        items = Item.query.all()
        assert len(items) == 20

        # 3. Verify key categories are represented
        categories = {item.category.lower() for item in items}
        assert "bag" in categories
        assert "books" in categories
        assert "bottle" in categories
        assert "keys" in categories
        assert "earphones" in categories
        assert "laptop" in categories
        assert "id card" in categories

        # 4. Verify sample claims were created
        claims = Claim.query.all()
        assert len(claims) >= 3

        # 5. Rerun seed script to verify idempotency (no duplicates inserted)
        seed_database(app)
        assert Item.query.count() == 20
        assert Claim.query.count() == len(claims)

    # 6. Verify home page displays sample records
    res_home = client.get('/')
    assert res_home.status_code == 200
    assert b"Fundamentals of Physics" in res_home.data
    assert b"Browse Directory (20)" in res_home.data

    # 7. Verify directory search and category filtering with sample data
    res_bottle = client.get('/items/?category=bottle')
    assert res_bottle.status_code == 200
    assert b"Hydro Flask" in res_bottle.data
    assert b"Dell Inspiron" not in res_bottle.data

    res_backpack = client.get('/items/?category=bag')
    assert res_backpack.status_code == 200
    assert b"North Face Black Surge Backpack" in res_backpack.data

    res_status_resolved = client.get('/items/?status=resolved')
    assert res_status_resolved.status_code == 200
    assert b"Grey Champion Hooded Sweatshirt" in res_status_resolved.data


# ============================================================
# 11. Comprehensive Security, Role Boundaries & SSO Tests
# ============================================================

def test_unauthorized_user_cannot_edit_or_delete_other_user_item(client, app):
    """Verifies that ordinary users cannot edit or delete items reported by someone else."""
    # 1. User A reports an item
    register_user(client, name="Author Alice", email="alice_author@campus.edu", password="password123")
    login_user(client, email="alice_author@campus.edu", password="password123")
    client.post('/items/report-lost', data={
        'title': 'Alice Original Item',
        'category': 'bag',
        'location': 'Library Hall',
        'description': 'Original description for testing.'
    })
    with app.app_context():
        item = Item.query.filter_by(title='Alice Original Item').first()
        item_id = item.id
    client.post('/auth/logout')

    # 2. User B (intruder) attempts to edit User A's item
    register_user(client, name="Intruder Bob", email="bob_intruder@campus.edu", password="password123")
    login_user(client, email="bob_intruder@campus.edu", password="password123")

    # GET edit page should be blocked with 403
    res_edit_get = client.get(f'/items/{item_id}/edit')
    assert res_edit_get.status_code == 403

    # POST edit should be blocked with 403
    res_edit_post = client.post(f'/items/{item_id}/edit', data={
        'title': 'Hacked Title',
        'category': 'bag',
        'location': 'Hacked Location',
        'description': 'Hacked Description',
        'status': 'open'
    })
    assert res_edit_post.status_code == 403

    # POST delete should be blocked with 403
    res_del_post = client.post(f'/items/{item_id}/delete')
    assert res_del_post.status_code == 403

    # Verify item was completely untouched
    with app.app_context():
        refreshed_item = db.session.get(Item, item_id)
        assert refreshed_item is not None
        assert refreshed_item.title == 'Alice Original Item'
        assert refreshed_item.description == 'Original description for testing.'


def test_claim_private_verification_hidden_from_other_students(client, app):
    """Verifies that private verification proof is strictly hidden from unrelated students and the public."""
    # 1. Reporter posts found item
    register_user(client, name="Finder Fiona", email="finder_fiona@campus.edu", password="password123")
    login_user(client, email="finder_fiona@campus.edu", password="password123")
    client.post('/items/report-found', data={
        'title': 'Silver Apple Watch SE',
        'category': 'other',
        'location': 'Gym Treadmill 4',
        'description': 'Found smartwatch with sports band.'
    })
    with app.app_context():
        watch_item = Item.query.filter_by(title='Silver Apple Watch SE').first()
        watch_id = watch_item.id
    client.post('/auth/logout')

    # 2. True Owner posts a claim with sensitive verification secret
    secret_text = "CONFIDENTIAL_ENGRAVING_SERIAL_987ABC"
    register_user(client, name="Owner Oscar", email="owner_oscar@campus.edu", password="password123")
    login_user(client, email="owner_oscar@campus.edu", password="password123")
    client.post(f'/items/{watch_id}/claim', data={
        'verification_details': f"Back has laser engraving: {secret_text}",
        'contact_info': 'oscar@campus.edu'
    })
    client.post('/auth/logout')

    # 3. Third-party student views item detail -> secret must NOT appear
    register_user(client, name="Snooper Sam", email="snooper_sam@campus.edu", password="password123")
    login_user(client, email="snooper_sam@campus.edu", password="password123")
    res_snooper = client.get(f'/items/{watch_id}')
    assert res_snooper.status_code == 200
    assert secret_text.encode('utf-8') not in res_snooper.data
    client.post('/auth/logout')

    # 4. Public anonymous viewer views item detail -> secret must NOT appear
    res_anon = client.get(f'/items/{watch_id}')
    assert res_anon.status_code == 200
    assert secret_text.encode('utf-8') not in res_anon.data

    # 5. Reporter Finder Fiona logs in -> secret MUST appear for verification
    login_user(client, email="finder_fiona@campus.edu", password="password123")
    res_finder = client.get(f'/items/{watch_id}')
    assert res_finder.status_code == 200
    assert secret_text.encode('utf-8') in res_finder.data


def test_admin_can_approve_claim_and_record_handover(client, app):
    """Verifies that administrators have oversight authority to review claims and confirm handovers."""
    # 1. Student reports found headphones
    register_user(client, name="Student Reporter", email="reporter_student@campus.edu", password="password123")
    login_user(client, email="reporter_student@campus.edu", password="password123")
    client.post('/items/report-found', data={
        'title': 'Bose QuietComfort Headphones',
        'category': 'earphones',
        'location': 'Student Union 2nd Floor',
        'description': 'Black headphones found on couch.'
    })
    with app.app_context():
        item = Item.query.filter_by(title='Bose QuietComfort Headphones').first()
        item_id = item.id
    client.post('/auth/logout')

    # 2. Claimant submits claim
    register_user(client, name="Claimant Carl", email="carl_claimant@campus.edu", password="password123")
    login_user(client, email="carl_claimant@campus.edu", password="password123")
    client.post(f'/items/{item_id}/claim', data={
        'verification_details': 'Left ear cup has small sticker with initials CC.',
        'contact_info': 'carl@campus.edu'
    })
    with app.app_context():
        claim = Claim.query.filter_by(item_id=item_id).first()
        claim_id = claim.id
    client.post('/auth/logout')

    # 3. Create Admin user
    with app.app_context():
        admin = User(name="Campus Admin Oversight", email="admin_oversight@campus.edu", role="admin")
        admin.set_password("adminpass123")
        db.session.add(admin)
        db.session.commit()

    # 4. Admin logs in, reviews and approves claim
    login_user(client, email="admin_oversight@campus.edu", password="adminpass123")
    detail_res = client.get(f'/items/{item_id}')
    assert detail_res.status_code == 200
    assert b"Initials CC" in detail_res.data or b"initials CC" in detail_res.data

    approve_res = client.post(f'/items/claims/{claim_id}/status', data={
        'status': 'approved',
        'reviewer_notes': 'Verified in campus security office.'
    }, follow_redirects=True)
    assert approve_res.status_code == 200

    with app.app_context():
        assert db.session.get(Claim, claim_id).status == 'approved'
        assert db.session.get(Item, item_id).status == 'claimed'

    # 5. Admin records confirmed handover
    handover_res = client.post(f'/items/claims/{claim_id}/status', data={
        'status': 'handed_over',
        'reviewer_notes': 'Handed over in person with student ID verification.'
    }, follow_redirects=True)
    assert handover_res.status_code == 200

    with app.app_context():
        assert db.session.get(Claim, claim_id).status == 'handed_over'
        assert db.session.get(Item, item_id).status == 'resolved'


def test_ordinary_student_cannot_change_roles_or_approve_others_claims(client, app):
    """Verifies that ordinary students cannot approve claims for items they did not report or elevate roles."""
    # 1. Setup Student A with an item and Student B with a claim
    register_user(client, name="User One", email="user1@campus.edu", password="password123")
    login_user(client, email="user1@campus.edu", password="password123")
    client.post('/items/report-found', data={
        'title': 'Casio Watch',
        'category': 'other',
        'location': 'Field',
        'description': 'Found watch'
    })
    with app.app_context():
        item_id = Item.query.filter_by(title='Casio Watch').first().id
    client.post('/auth/logout')

    register_user(client, name="User Two", email="user2@campus.edu", password="password123")
    login_user(client, email="user2@campus.edu", password="password123")
    client.post(f'/items/{item_id}/claim', data={'verification_details': 'Has blue strap'})
    with app.app_context():
        claim_id = Claim.query.filter_by(item_id=item_id).first().id
    client.post('/auth/logout')

    # 2. Student C (ordinary user) logs in
    register_user(client, name="User Three", email="user3@campus.edu", password="password123")
    login_user(client, email="user3@campus.edu", password="password123")
    with app.app_context():
        user3_id = User.query.filter_by(email="user3@campus.edu").first().id

    # Student C attempts to approve claim for Student A's item -> 403 Forbidden
    res_claim_hack = client.post(f'/items/claims/{claim_id}/status', data={'status': 'approved'})
    assert res_claim_hack.status_code == 403

    # Student C attempts to promote themselves to admin via /admin/users/<id>/role
    res_role_hack = client.post(f'/admin/users/{user3_id}/role', data={'role': 'admin'}, follow_redirects=True)
    assert b"You do not have permission" in res_role_hack.data

    with app.app_context():
        assert db.session.get(User, user3_id).role == 'student'


def test_university_sso_pending_configuration_view(client):
    """Verifies that University SSO displays a clean pending state and IT checklist when unconfigured."""
    # 1. Accessing SSO login view directly
    sso_res = client.get('/auth/sso')
    assert sso_res.status_code == 200
    assert b"Configuration Pending" in sso_res.data
    assert b"Identity Provider Setup Pending IT Provisioning" in sso_res.data
    assert b"University IT Team Provisioning Checklist" in sso_res.data
    assert b"Technical Registration Specifications" in sso_res.data
    assert b"auth/sso/callback" in sso_res.data

    # 2. Accessing SSO callback while unconfigured
    cb_res = client.get('/auth/sso/callback', follow_redirects=True)
    assert cb_res.status_code == 200
    assert b"awaiting IT application registration" in cb_res.data

    # 3. Login page displays both local authentication and the SSO link
    login_page = client.get('/auth/login')
    assert login_page.status_code == 200
    assert b"Sign in with University SSO" in login_page.data
    assert b"College Email" in login_page.data


def test_sso_assertion_cannot_grant_admin_privileges(app):
    """Verifies that SSO authentication assertions can NEVER automatically grant or elevate to the 'admin' role."""
    from backend.routes.auth_routes import handle_sso_user_assertion

    with app.app_context():
        # Case A: External assertion claims admin role for new user -> MUST be downgraded to student
        user_new, is_new = handle_sso_user_assertion(
            email="sso.student@university.edu",
            name="SSO Student",
            asserted_role="admin"
        )
        assert is_new is True
        assert user_new.role != "admin"
        assert user_new.role == "student"

        # Case B: External assertion claims staff role -> mapped to staff
        user_staff, is_new_staff = handle_sso_user_assertion(
            email="sso.prof@university.edu",
            name="Professor Jane",
            asserted_role="staff"
        )
        assert is_new_staff is True
        assert user_staff.role == "staff"

        # Case C: Existing student asserts admin role via SSO callback -> role MUST remain student
        user_again, is_new_again = handle_sso_user_assertion(
            email="sso.student@university.edu",
            name="SSO Student Renamed",
            asserted_role="admin"
        )
        assert is_new_again is False
        assert user_again.role == "student"


def test_sso_passwords_never_exposed_or_plaintext(app):
    """Verifies that SSO-provisioned users have strong unguessable password hashes and no plain-text exposure."""
    from backend.routes.auth_routes import handle_sso_user_assertion

    with app.app_context():
        user, _ = handle_sso_user_assertion(
            email="secure.sso@university.edu",
            name="Secure SSO User"
        )
        # Password hash must exist and be cryptographically strong
        assert user.password_hash is not None
        assert len(user.password_hash) > 20
        # Common default/guessable passwords must not match
        assert user.check_password("password") is False
        assert user.check_password("admin") is False
        assert user.check_password("") is False



def test_complete_ownership_claim_workflow_rules(client, app):
    """
    Exhaustively tests the complete ownership claim workflow:
    1. Logged-in students can submit claims for found items.
    2. Students cannot claim their own reported items.
    3. Claim verification details remain strictly private.
    4. Only authorized admins can approve or reject claims.
    5. Approved claims can be marked as handed over (unapproved claims cannot).
    6. Item and claim statuses update consistently (open -> claimed -> resolved / rejection resets open).
    7. Route protection and edge case validations.
    """
    # 1. Setup Student 1 (reporter)
    register_user(client, name="Reporter Helen", email="helen@campus.edu", password="password123")
    login_user(client, email="helen@campus.edu", password="password123")

    # Reporter reports a found item and a lost item
    client.post('/items/report-found', data={
        'title': 'Vintage Wooden Umbrella',
        'category': 'other',
        'location': 'Auditorium Coat Rack',
        'description': 'Dark green umbrella with curved wooden handle.'
    })
    client.post('/items/report-lost', data={
        'title': 'Blue Denim Jacket',
        'category': 'clothing',
        'location': 'Library 1st floor',
        'description': 'Lost my denim jacket yesterday.'
    })

    with app.app_context():
        found_item = Item.query.filter_by(title='Vintage Wooden Umbrella').first()
        lost_item = Item.query.filter_by(title='Blue Denim Jacket').first()
        found_item_id = found_item.id
        lost_item_id = lost_item.id

    # 2. Rule: Student cannot claim their own reported item (even if found)
    self_claim = client.post(f'/items/{found_item_id}/claim', data={
        'verification_details': 'Self claim attempt'
    }, follow_redirects=True)
    assert b"You cannot claim an item that you reported" in self_claim.data

    client.post('/auth/logout')

    # 3. Rule: Unauthenticated visitors cannot submit claims
    unauth_claim = client.post(f'/items/{found_item_id}/claim', data={
        'verification_details': 'Unauthenticated claim attempt'
    }, follow_redirects=False)
    assert unauth_claim.status_code == 302
    assert '/auth/login' in unauth_claim.headers['Location']

    # 4. Setup Student 2 (claimant)
    register_user(client, name="Claimant Kevin", email="kevin@campus.edu", password="password123")
    login_user(client, email="kevin@campus.edu", password="password123")

    # Rule: Cannot submit ownership claim for a lost item (only found items can be claimed)
    lost_claim = client.post(f'/items/{lost_item_id}/claim', data={
        'verification_details': 'Attempting to claim a lost item'
    }, follow_redirects=True)
    assert b"Ownership claims can only be submitted for found items" in lost_claim.data

    # Submit valid claim for the found item with confidential proof
    secret_proof = "Engraved initials H.K. inside the brass tip of umbrella"
    valid_claim_res = client.post(f'/items/{found_item_id}/claim', data={
        'verification_details': secret_proof,
        'contact_info': 'kevin@campus.edu (Phone: 555-4321)'
    }, follow_redirects=True)
    assert valid_claim_res.status_code == 200
    assert b"Your ownership claim has been submitted" in valid_claim_res.data

    with app.app_context():
        claim = Claim.query.filter_by(item_id=found_item_id, claimant_id=User.query.filter_by(email="kevin@campus.edu").first().id).first()
        assert claim is not None
        assert claim.status == 'pending'
        claim_id = claim.id

    # Rule: Prevent duplicate active claim submission
    dup_claim = client.post(f'/items/{found_item_id}/claim', data={
        'verification_details': 'Duplicate claim attempt'
    }, follow_redirects=True)
    assert b"You already have an active claim submitted for this item" in dup_claim.data

    client.post('/auth/logout')

    # 5. Rule: Verification details remain private from third parties
    register_user(client, name="Third Party Luna", email="luna@campus.edu", password="password123")
    login_user(client, email="luna@campus.edu", password="password123")
    luna_view = client.get(f'/items/{found_item_id}')
    assert secret_proof.encode('utf-8') not in luna_view.data

    # Rule: Ordinary student Luna cannot approve or reject claims (403)
    luna_hack = client.post(f'/items/claims/{claim_id}/status', data={'status': 'approved'})
    assert luna_hack.status_code == 403
    client.post('/auth/logout')

    # 6. Setup Admin user
    with app.app_context():
        admin = User(name="Campus Proctor", email="proctor@campus.edu", role="admin")
        admin.set_password("proctorpass123")
        db.session.add(admin)
        db.session.commit()

    login_user(client, email="proctor@campus.edu", password="proctorpass123")

    # Rule: Cannot mark pending claim as handed over (Must be approved first)
    bad_handover = client.post(f'/items/claims/{claim_id}/status', data={'status': 'handed_over'}, follow_redirects=True)
    assert b"Only approved claims can be marked as handed over" in bad_handover.data

    # Admin rejects claim with feedback
    reject_res = client.post(f'/items/claims/{claim_id}/status', data={
        'status': 'rejected',
        'reviewer_notes': 'Initials could not be verified on current item.'
    }, follow_redirects=True)
    assert reject_res.status_code == 200
    assert b"has been rejected" in reject_res.data

    with app.app_context():
        assert db.session.get(Claim, claim_id).status == 'rejected'
        assert db.session.get(Item, found_item_id).status == 'open'

    # Admin approves the claim (e.g. after student provides physical receipt)
    approve_res = client.post(f'/items/claims/{claim_id}/status', data={
        'status': 'approved',
        'reviewer_notes': 'Receipt and identity verified in campus office.'
    }, follow_redirects=True)
    assert approve_res.status_code == 200
    assert b"has been approved" in approve_res.data

    with app.app_context():
        assert db.session.get(Claim, claim_id).status == 'approved'
        assert db.session.get(Item, found_item_id).status == 'claimed'

    # Admin marks approved claim as handed over
    handover_res = client.post(f'/items/claims/{claim_id}/status', data={'status': 'handed_over'}, follow_redirects=True)
    assert handover_res.status_code == 200
    assert b"Handover confirmed" in handover_res.data

    with app.app_context():
        assert db.session.get(Claim, claim_id).status == 'handed_over'
        assert db.session.get(Claim, claim_id).handover_confirmed_at is not None
        assert db.session.get(Item, found_item_id).status == 'resolved'

    # Rule: Once item is resolved, new claims are rejected
    client.post('/auth/logout')
    login_user(client, email="luna@campus.edu", password="password123")
    late_claim = client.post(f'/items/{found_item_id}/claim', data={
        'verification_details': 'Late claim after resolved'
    }, follow_redirects=True)
    assert b"already been resolved" in late_claim.data


# ============================================================
# 12. Development Admin Bootstrap & Admin-Only Access Tests
# ============================================================

def test_admin_bootstrap_command_success(app):
    """Verifies that the development admin bootstrap creates an authorized admin with hashed password."""
    from backend.cli import bootstrap_admin_user

    test_pass = "SuperSecureAdminPass99!"
    success, msg = bootstrap_admin_user(
        name="Bootstrapped Officer",
        email="bootstrapped.admin@campus.edu",
        password=test_pass,
        app=app
    )
    assert success is True
    assert "successfully" in msg

    with app.app_context():
        user = User.query.filter_by(email="bootstrapped.admin@campus.edu").first()
        assert user is not None
        assert user.role == "admin"
        assert user.is_admin is True
        # Plain-text password must NEVER be stored
        assert user.password_hash != test_pass
        assert user.check_password(test_pass) is True


def test_admin_bootstrap_refuses_in_production(app, monkeypatch):
    """Verifies that the admin bootstrap command strictly refuses to execute in production environments."""
    from backend.cli import bootstrap_admin_user

    monkeypatch.setenv("FLASK_ENV", "production")

    success, msg = bootstrap_admin_user(
        name="Prod Attempt",
        email="prod.attempt@campus.edu",
        password="ValidPassword123!",
        app=app
    )
    assert success is False
    assert "strictly forbidden in production" in msg

    with app.app_context():
        assert User.query.filter_by(email="prod.attempt@campus.edu").first() is None


def test_admin_bootstrap_validation_rules(app):
    """Verifies input validation on admin bootstrap (password length, valid email)."""
    from backend.cli import bootstrap_admin_user

    # Password too short (< 8 chars)
    short_pass, msg1 = bootstrap_admin_user("Admin Name", "admin1@campus.edu", "short", app=app)
    assert short_pass is False
    assert "at least 8 characters" in msg1

    # Invalid email
    bad_email, msg2 = bootstrap_admin_user("Admin Name", "not-an-email", "ValidPassword123!", app=app)
    assert bad_email is False
    assert "valid email address" in msg2

    # Short name (< 2 chars)
    short_name, msg3 = bootstrap_admin_user("A", "admin3@campus.edu", "ValidPassword123!", app=app)
    assert short_name is False
    assert "between 2 and 100 characters" in msg3


def test_admin_only_access_enforcement(client, app):
    """Comprehensive test enforcing admin-only route protection against unauthenticated visitors and ordinary students."""
    from backend.cli import bootstrap_admin_user

    # Create one student and one admin
    register_user(client, name="Ordinary Pupil", email="pupil@campus.edu", password="studentpass123")
    with app.app_context():
        pupil_id = User.query.filter_by(email="pupil@campus.edu").first().id

    bootstrap_admin_user("Dev Admin User", "dev.admin@campus.edu", "AdminPassword123!", app=app)

    # 1. Unauthenticated visitor cannot access admin dashboard
    unauth_dash = client.get('/admin/', follow_redirects=False)
    assert unauth_dash.status_code == 302
    assert '/auth/login' in unauth_dash.headers['Location']

    # 2. Ordinary student cannot access admin dashboard
    login_user(client, email="pupil@campus.edu", password="studentpass123")
    student_dash = client.get('/admin/', follow_redirects=True)
    assert b"You do not have permission" in student_dash.data

    # 3. Ordinary student cannot change user roles via admin route
    student_role_hack = client.post(f'/admin/users/{pupil_id}/role', data={'role': 'admin'}, follow_redirects=True)
    assert b"You do not have permission" in student_role_hack.data
    with app.app_context():
        assert db.session.get(User, pupil_id).role == "student"

    # 4. Admin logs in and successfully accesses dashboard and functions
    client.post('/auth/logout')
    login_user(client, email="dev.admin@campus.edu", password="AdminPassword123!")

    admin_dash = client.get('/admin/')
    assert admin_dash.status_code == 200
    assert b"Administrative Oversight Dashboard" in admin_dash.data
    assert b"Dev Admin User" in admin_dash.data


# ============================================================
# 13. Safe Demo-Testing Workflow for Ownership Claim Lifecycle
# ============================================================

def test_safe_demo_claim_approval_lifecycle_and_status_changes(client, app):
    """
    Demonstrates and verifies that a pending claim on a found item is approved
    by an authorized admin, correctly updating item status from 'open' to 'claimed'.
    Uses strictly fictional demo accounts.
    """
    with app.app_context():
        demo_finder = User(name="Demo Finder", email="demo.finder@fictional.campus.edu", role="student")
        demo_finder.set_password("FinderPass123!")
        demo_claimant = User(name="Demo Claimant", email="demo.claimant@fictional.campus.edu", role="student")
        demo_claimant.set_password("ClaimantPass123!")
        demo_admin = User(name="Demo Admin", email="demo.admin@fictional.campus.edu", role="admin")
        demo_admin.set_password("AdminPass123!")
        db.session.add_all([demo_finder, demo_claimant, demo_admin])
        db.session.commit()

        item = Item(
            title="Demo Silver Laptop Sleeve",
            category="laptop",
            location="Library Room 302",
            date_lost_or_found=date.today(),
            description="Silver neoprene sleeve with pocket containing USB drive.",
            item_type="found",
            status="open",
            reporter_id=demo_finder.id
        )
        db.session.add(item)
        db.session.commit()
        item_id = item.id

    # 1. Claimant submits claim -> status becomes 'pending', item remains 'open'
    login_user(client, email="demo.claimant@fictional.campus.edu", password="ClaimantPass123!")
    claim_res = client.post(f'/items/{item_id}/claim', data={
        'verification_details': 'USB drive inside has label Student_Project_2026',
        'contact_info': 'demo.claimant@fictional.campus.edu'
    }, follow_redirects=True)
    assert claim_res.status_code == 200
    assert b"Your ownership claim has been submitted" in claim_res.data
    client.post('/auth/logout')

    with app.app_context():
        claim = Claim.query.filter_by(item_id=item_id).first()
        assert claim.status == "pending"
        assert db.session.get(Item, item_id).status == "open"
        claim_id = claim.id

    # 2. Admin logs in and approves claim -> claim becomes 'approved', item becomes 'claimed'
    login_user(client, email="demo.admin@fictional.campus.edu", password="AdminPass123!")
    approve_res = client.post(f'/items/claims/{claim_id}/status', data={
        'status': 'approved',
        'reviewer_notes': 'USB label verified.'
    }, follow_redirects=True)
    assert approve_res.status_code == 200
    assert b"has been approved" in approve_res.data

    with app.app_context():
        assert db.session.get(Claim, claim_id).status == "approved"
        assert db.session.get(Item, item_id).status == "claimed"


def test_safe_demo_handover_restricted_to_approved_claims_only(client, app):
    """
    Verifies that in-person handover can ONLY be confirmed after a claim has been approved.
    Attempting handover on pending or rejected claims is strictly blocked.
    """
    with app.app_context():
        finder = User(name="Demo Finder 2", email="finder2@fictional.campus.edu", role="student")
        finder.set_password("Pass123!")
        claimant = User(name="Demo Claimant 2", email="claimant2@fictional.campus.edu", role="student")
        claimant.set_password("Pass123!")
        admin = User(name="Demo Admin 2", email="admin2@fictional.campus.edu", role="admin")
        admin.set_password("AdminPass123!")
        db.session.add_all([finder, claimant, admin])
        db.session.commit()

        item = Item(
            title="Demo Thermos Flask",
            description="Found blue thermos flask on cafeteria table.",
            category="bottle",
            location="Cafeteria",
            item_type="found",
            status="open",
            reporter_id=finder.id
        )
        db.session.add(item)
        db.session.commit()
        item_id = item.id

    # Submit claim
    login_user(client, email="claimant2@fictional.campus.edu", password="Pass123!")
    client.post(f'/items/{item_id}/claim', data={'verification_details': 'Dent on the bottom base'})
    client.post('/auth/logout')

    with app.app_context():
        claim_id = Claim.query.filter_by(item_id=item_id).first().id

    # Admin logs in
    login_user(client, email="admin2@fictional.campus.edu", password="AdminPass123!")

    # 1. Premature handover attempt while pending -> BLOCKED
    res_premature = client.post(f'/items/claims/{claim_id}/status', data={'status': 'handed_over'}, follow_redirects=True)
    assert b"Only approved claims can be marked as handed over" in res_premature.data
    with app.app_context():
        assert db.session.get(Claim, claim_id).status == "pending"
        assert db.session.get(Item, item_id).status == "open"

    # 2. Approve claim
    client.post(f'/items/claims/{claim_id}/status', data={'status': 'approved'}, follow_redirects=True)
    with app.app_context():
        assert db.session.get(Claim, claim_id).status == "approved"
        assert db.session.get(Item, item_id).status == "claimed"

    # 3. Confirm handover on approved claim -> SUCCEEDS
    res_handover = client.post(f'/items/claims/{claim_id}/status', data={'status': 'handed_over'}, follow_redirects=True)
    assert b"Handover confirmed" in res_handover.data

    with app.app_context():
        assert db.session.get(Claim, claim_id).status == "handed_over"
        assert db.session.get(Claim, claim_id).handover_confirmed_at is not None
        assert db.session.get(Item, item_id).status == "resolved"


def test_safe_demo_rejected_claims_and_invalid_transitions(client, app):
    """
    Verifies that rejected claims reset item status to 'open', cannot be handed over,
    and invalid transition status strings are rejected gracefully.
    """
    with app.app_context():
        finder = User(name="Demo Finder 3", email="finder3@fictional.campus.edu", role="student")
        finder.set_password("Pass123!")
        claimant = User(name="Demo Claimant 3", email="claimant3@fictional.campus.edu", role="student")
        claimant.set_password("Pass123!")
        admin = User(name="Demo Admin 3", email="admin3@fictional.campus.edu", role="admin")
        admin.set_password("AdminPass123!")
        db.session.add_all([finder, claimant, admin])
        db.session.commit()

        item = Item(
            title="Demo Calculator",
            description="Found graphing calculator on desk 12 in computer lab.",
            category="other",
            location="Lab 101",
            item_type="found",
            status="open",
            reporter_id=finder.id
        )
        db.session.add(item)
        db.session.commit()
        item_id = item.id

    login_user(client, email="claimant3@fictional.campus.edu", password="Pass123!")
    client.post(f'/items/{item_id}/claim', data={'verification_details': 'Serial 990022'})
    client.post('/auth/logout')

    with app.app_context():
        claim_id = Claim.query.filter_by(item_id=item_id).first().id

    login_user(client, email="admin3@fictional.campus.edu", password="AdminPass123!")

    # 1. Invalid status action parameter -> rejected gracefully
    res_invalid = client.post(f'/items/claims/{claim_id}/status', data={'status': 'invalid_status_xyz'}, follow_redirects=True)
    assert b"Invalid claim status action" in res_invalid.data
    with app.app_context():
        assert db.session.get(Claim, claim_id).status == "pending"

    # 2. Reject claim -> status becomes 'rejected', item remains 'open'
    res_reject = client.post(f'/items/claims/{claim_id}/status', data={
        'status': 'rejected',
        'reviewer_notes': 'Serial mismatch.'
    }, follow_redirects=True)
    assert b"has been rejected" in res_reject.data

    with app.app_context():
        assert db.session.get(Claim, claim_id).status == "rejected"
        assert db.session.get(Item, item_id).status == "open"

    # 3. Attempting handover on rejected claim -> BLOCKED
    res_bad_handover = client.post(f'/items/claims/{claim_id}/status', data={'status': 'handed_over'}, follow_redirects=True)
    assert b"Only approved claims can be marked as handed over" in res_bad_handover.data
    with app.app_context():
        assert db.session.get(Claim, claim_id).status == "rejected"
        assert db.session.get(Item, item_id).status == "open"


def test_demo_workflow_runs_in_isolation_without_modifying_database():
    """Verifies that demo_claim_workflow.py executes cleanly in memory without raising any errors."""
    from demo_claim_workflow import run_demo_workflow

    # Should run to completion without any assertion errors or exceptions
    run_demo_workflow()





