# Northbridge Student Support Case Management System

A role-based Flask portal for students to submit and follow support cases, university support staff to manage assigned work, and administrators to oversee users, categories, assignments, reports, and audit history.

The project is built as a COM7033 secure software development lifecycle demonstration. It includes a working multi-role application, separate application and audit databases, private encrypted case content, upload controls, automated tests, a threat model, and traceability documentation.

## Technology
s
- Python 3.11 or newer, Flask 3, Flask-Login, Flask-WTF, Flask-Limiter
- Flask-SQLAlchemy and SQLite
- Werkzeug scrypt password hashes and Fernet encryption for selected fields
- Bootstrap 5, custom responsive CSS, and JavaScript
- Pytest

## Project layout

```text
app/                  Flask application factory, models, blueprints, services, templates, assets
instance/             Local SQLite databases and private uploaded documents (ignored by Git)
migrations/           Versioned migrations for each database bind
tests/                Authentication, RBAC, workflow, upload, audit, and CSRF tests
docs/                 Assessment requirements, design, threat model, traceability, and evaluation
.env.example          Environment variable template
```

## Install and run

1. Create and activate a virtual environment, then install dependencies:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

   On systems where `py` is unavailable, use the installed Python executable or `python3`.

2. Copy `.env.example` to `.env`, then set a unique `SECRET_KEY` and a generated Fernet key. Generate values with:

   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```

   In local development only, the application can start without `FERNET_KEY` and derives a stable development key from `SECRET_KEY`. That fallback must not be used for production data.

3. Apply both database migrations and create the six standard support categories:

   ```powershell
   flask --app wsgi upgrade-db
   ```

4. Create the first administrator interactively. The password is not stored in source or passed as a command-line argument:

   ```powershell
   flask --app wsgi create-admin
   ```

5. Run the application:

   ```powershell
   flask --app wsgi run
   ```

   Open `http://127.0.0.1:5000`. Students can self-register. Administrators can create staff accounts from **People**.

## Configuration

| Variable | Purpose |
| --- | --- |
| `APP_ENV` | Set to `production` to require explicit secrets and secure cookies. |
| `SECRET_KEY` | Flask signing and session key. Keep it secret and stable. |
| `FERNET_KEY` | Fernet key for encrypted course, contact, case description, and message fields. |
| `DATABASE_URL` | Optional application database URL; defaults to `instance/application.db`. |
| `AUDIT_DATABASE_URL` | Optional audit database URL; defaults to `instance/audit.db`. |
| `RATELIMIT_STORAGE_URI` | Rate-limit storage; defaults to in-memory for local development. Use a shared backend such as Redis with multiple production workers. |

Changing `FERNET_KEY` makes existing encrypted values unreadable. Plan key rotation and backups before changing it. The two SQLite databases are separate stores; deployments should back them up together. The service code writes application and audit rows in one SQLAlchemy session, but SQLite does not provide a distributed transaction across the two files.

## Tests

Run the automated suite with:

```powershell
python -m pytest
```

The suite covers registration, login, role restrictions, case ownership, internal-note privacy, validation, CSRF, file checks, audit events, staff updates, assignment, and workflow completion. The current run outcome is recorded in [docs/test_plan_results.md](docs/test_plan_results.md).

## Security features

- Strict server-side role checks for student, staff, and administrator routes
- Case queries scoped to the student owner or assigned staff member; inaccessible records return 404
- Passwords stored as Werkzeug scrypt hashes
- Fernet encryption for case descriptions, messages, student course, and phone fields
- CSRF protection on state-changing forms, secure cookie defaults, a 30-minute session lifetime, CSP and response security headers
- Login and registration rate limits
- Private uploads outside `static/`, extension and content-signature checks, size caps, random storage names, and role-checked download routes
- Separate audit SQLite file with security, administrative, and case activity records. Passwords, message text, email addresses from failed login attempts, and file contents are excluded from event details.

## Development notes

- Never commit `.env`, databases, uploads, generated keys, or real student data.
- Apply database changes by adding a new numbered migration in `migrations/versions/` and registering it in `app/services/migrations.py`. Do not edit an already-applied migration.
- The default accounts are intentionally empty. Use `create-admin` and then add staff; do not add published default credentials.
- Bootstrap assets are loaded from jsDelivr, so the polished interface needs network access to that CDN. Core routes and form processing remain served by Flask.
- This is an assessment and demonstration implementation. Read the residual-risk and deployment notes before using it with real student data.

## Assessment documents

The [docs folder](docs/) contains the requirements specification, stakeholder analysis, project plan, system and architecture design, use-case and DFD diagrams, STRIDE threat model, control mapping, test evidence, deployment guide, evaluation, and requirements-to-threat-control-test traceability.

admin email :admin@studentsupport.com
name: admin support 
password : Admin@123#123