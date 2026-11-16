# CampusRecover — University Lost-and-Found Platform

CampusRecover is an authenticated, privacy-focused lost-and-found web platform designed for university campuses. It enables students, faculty, and campus administrators to report lost or found property, submit confidential ownership claims with private verification details, and safely track confirmed handovers.

---

## 🛠️ Technology Stack

- **Backend:** Python Flask
- **Database:** SQLite (local development in `instance/campusrecover.db`), engineered with Flask-SQLAlchemy for seamless migration to Azure Database for PostgreSQL
- **Security & Forms:** Flask-WTF (CSRF protection), Werkzeug password hashing, role-based backend authorization, and sensitive data privacy guards
- **Frontend:** HTML5, CSS3, JavaScript (ES6+), Bootstrap 5

---

## 📁 Project Structure

```text
CampusRecover/
├── backend/                  # Flask backend source code
│   ├── models/               # SQLAlchemy models (User, Item, Claim)
│   ├── routes/               # Blueprints (Main, Auth, Items, Admin)
│   ├── auth_utils.py         # @login_required, @role_required, and upload helpers
│   ├── config.py             # Config settings, domain restriction, and paths
│   ├── extensions.py         # db (SQLAlchemy) and csrf (CSRFProtect)
│   └── __init__.py           # Application factory with writable instance checks
├── frontend/                 # Client-side presentation layer
│   ├── templates/            # Jinja2 HTML templates
│   │   ├── admin/            # Administrative dashboard template
│   │   ├── items/            # Directory, detail, claim, and report templates
│   │   ├── base.html         # Master layout
│   │   ├── profile.html      # Student profile & claims tracking
│   │   ├── index.html        # Landing page
│   │   └── ...
│   └── static/               # CSS, JS, and image uploads
├── instance/                 # Local SQLite database (instance/campusrecover.db)
├── database/                 # Schema migration notes & legacy storage
├── azure/                    # Azure Blob Storage integration (Phase 2)
├── docs/                     # Architectural documentation
├── tests/                    # Comprehensive Pytest test suite
├── create_admin.py           # Safe administrator account creation CLI
├── seed_data.py              # Idempotent fictional sample data seeder
├── requirements.txt          # Python dependencies
├── run.py                    # Server launch script
├── .env.example              # Environment variables template
└── README.md                 # Project guide
```

---

## 🌟 Core Features

1. **University Authentication & Profile:**
   - Student and staff registration with university email addresses.
   - Configurable allowed domain restriction via `ALLOWED_EMAIL_DOMAINS` in `.env`.
   - Dedicated **Student Profile** page (`/auth/profile`) tracking reported items, submitted claims, and claims received.
   - No unnecessary collection of student ID numbers or ID scans.
2. **Items Directory & Standard Categories:**
   - 10 standard categories: `ID card`, `bag`, `laptop`, `phone`, `books`, `bottle`, `keys`, `earphones`, `clothing`, and `other`.
   - Multi-criteria search and filters by keyword, category, campus location, date, status, and item type.
   - **ID Card Privacy:** Details and numbers on found ID cards are masked from the public; rightful owners must verify their identity privately via ownership claims.
3. **Private Ownership Claims & Handover:**
   - Students submit claims with private verification details (serial numbers, hidden stickers, wallpaper photos).
   - Verification details are confidential and accessible only to the reporter and campus administrators.
   - Status tracking (`pending`, `approved`, `rejected`, `handed_over`) with timestamps on confirmed handovers.
4. **Administrator Dashboard (`/admin/`):**
   - Accessible only to accounts with `role='admin'`.
   - Real-time campus metrics, item listings oversight, claim reviews, and student role management.
5. **Sample Data Seeder (`seed_data.py`):**
   - 18 fictional sample items and 3 realistic claims ready for demonstration.
   - Idempotent and safe to run multiple times without creating duplicates.

---

## 🚀 Getting Started (Local Development)

### 1. Prerequisites
- Python 3.9+ installed on your computer.
- A terminal (PowerShell, Command Prompt, or Bash).

### 2. Activate Virtual Environment

**Windows (PowerShell):**
```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install Required Packages
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy `.env.example` to create your local `.env`:
```bash
copy .env.example .env
```

To restrict registration to specific university domains, edit `.env`:
```ini
ALLOWED_EMAIL_DOMAINS=university.edu, campus.edu
```
*(Leave blank to accept any valid email domain during development).*

### 5. Seed Sample Data (Optional)
Populate the database with 18 realistic fictional items and sample claims:
```bash
python seed_data.py
```

### 6. Create an Administrator Account
Run the secure provisioning tool to create an admin without hardcoded passwords:
```bash
python create_admin.py
```

### 7. Run the Application
```bash
python run.py
```
Open your browser and navigate to:
**[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 🧪 Running Unit Tests

Run the test suite with `pytest`:
```bash
python -m pytest -v
```

---

## 🔒 Security & Privacy Notice
- Never commit the `.env` file or hardcode secret keys/passwords in source files.
- CampusRecover is an independent university community project and does not replace official university SSO or security operations.
