# CampusRecover Database Layer

This directory holds local database artifacts, initial schema designs, and migration strategies.

## Local Development: SQLite
- CampusRecover creates a local SQLite database in the standard Flask instance folder:
  `instance/campusrecover.db`
- Both `instance/` and `database/` SQLite database files are automatically ignored by `.gitignore` so personal local test data is never committed to GitHub.

## Clean Migration Pathway: Azure PostgreSQL
CampusRecover uses **Flask-SQLAlchemy** (`backend/extensions.py` and `backend/models/`). 
Because SQLAlchemy provides an Object-Relational Mapping (ORM) layer:
1. **Zero Model Changes Required:** Your Python models (`User`, `Item`) remain 100% identical when switching from SQLite to PostgreSQL.
2. **Configuration Switch Only:** To connect to PostgreSQL on Azure, update the single `DATABASE_URL` line in `.env`:
   ```ini
   DATABASE_URL=postgresql://username:password@your-azure-pg.postgres.database.azure.com:5432/campus_recover?sslmode=require
   ```
3. **Database Driver:** Install `psycopg2-binary` (already listed as commented optional dependency in `requirements.txt`).
