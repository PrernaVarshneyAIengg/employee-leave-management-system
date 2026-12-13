# Employee Leave Management System

A Flask full-stack leave management application with a separate REST API and Flask client. Employees can create accounts, submit and track leave requests. Administrators can review all requests, filter records, approve/reject pending requests, and inspect each employee's complete leave history.

## Features

- Employee self-registration with server-side validation and Werkzeug password hashing.
- Admin account provisioning through a protected Flask CLI command (there is no public Admin sign-up).
- JWT authentication between the Client and REST API; the JWT is stored only in the Client's server-side session.
- Employee dashboard with leave request creation, editing/cancellation while Pending, and personal request tracking.
- Admin dashboard with organisation-wide metrics, status/employee/date filters, decisions and employee history modal.
- Two core SQLAlchemy business tables: `Employee` and `LeaveRequest`, with a bidirectional one-to-many relationship.
- API-side role and ownership enforcement, input validation, CSRF protection on Client state-changing routes.
- Flask-Caching read cache with invalidation after mutations, rotating application logs and pytest suites.
- jQuery AJAX calls go to Client routes; the Client forwards requests to the API server-side. The browser never receives the API token.

## Architecture

```text
Browser
  | jQuery AJAX (Client routes only)
  v
Flask Client :5001
  | server-side API request + JWT from Flask-Session
  v
Flask REST API :5000
  | SQLAlchemy ORM
  v
SQLite database
```

## Project structure

```text
leave_management/
├── server/                 # REST API
│   ├── app/                # models, routes, services, validation, security
│   ├── migrations/         # Flask-Migrate migrations
│   ├── tests/              # API pytest tests
│   ├── .env.example
│   └── requirements.txt
├── client/                 # Separate Flask UI application
│   ├── app/templates/      # Jinja pages
│   ├── app/static/css/     # UI styles
│   ├── app/static/js/      # jQuery AJAX interactions
│   ├── tests/              # Client pytest tests
│   ├── .env.example
│   └── requirements.txt
├── README.md
└── .gitignore
```

## Prerequisites (Ubuntu / Linux)

- Ubuntu 20.04+ or another Linux distribution.
- Python 3.10 or newer and `venv` support.
- Git and a modern browser.

Install system packages:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git
```

Check Python:

```bash
python3 --version
```

## Installation and setup

Clone the repository and enter the project directory:

```bash
git clone <YOUR_REPOSITORY_URL>
cd leave_management
```

Do not include angle brackets literally; replace the URL with your repository URL. If you already downloaded the source ZIP, extract it and `cd` into the extracted `leave_management` directory instead.

### 1. Configure and run the REST API

Open Terminal 1:

```bash
cd leave_management/server
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Generate strong random secrets:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Run the command twice and put the two different values in `server/.env` as `SECRET_KEY` and `JWT_SECRET_KEY`. Set a unique admin email and strong admin password in the same file:

```dotenv
SECRET_KEY=<first-generated-secret>
JWT_SECRET_KEY=<second-generated-secret>
ADMIN_NAME=System Admin
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=<strong-admin-password>
DATABASE_URL=sqlite:///leave_management.db
CACHE_TTL_SECONDS=60
LOG_LEVEL=INFO
```

The `.env` file is local configuration and must never be committed. Initialize the database and provision the administrator:

```bash
flask --app run.py db upgrade
flask --app run.py create-admin
```

Optional: create demo employees using a password configured as `DEMO_EMPLOYEE_PASSWORD` in `server/.env`:

```bash
flask --app run.py seed-demo
```

Start the API:

```bash
python run.py
```

The API listens on `http://127.0.0.1:5000` by default. Keep this terminal running.

### 2. Configure and run the Flask Client

Open Terminal 2 from the project root:

```bash
cd leave_management/client
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Generate a separate secret for the Client:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Set it in `client/.env` and confirm the API URL:

```dotenv
SECRET_KEY=<different-client-secret>
API_BASE_URL=http://127.0.0.1:5000
SESSION_COOKIE_SECURE=0
CLIENT_HOST=127.0.0.1
CLIENT_PORT=5001
```

Start the Client:

```bash
python run.py
```

Open **http://127.0.0.1:5001** in your browser. Employees can use **Create an account** on the login page. Admins sign in with the account created by the API CLI command.

> Run the API and Client in separate terminals, each with its own virtual environment. Local HTTP is for development only. For deployment, use HTTPS, set `SESSION_COOKIE_SECURE=1`, use production secrets and a production WSGI server.

## Account creation and access control

- **Employee:** Public self-registration is available at `/register`. The API always assigns the `Employee` role and rejects role fields supplied by the browser. Duplicate emails are rejected.
- **Admin:** No public Admin registration exists. Create an administrator from the API directory using `flask --app run.py create-admin`. This prevents a visitor from granting themselves elevated privileges.
- Passwords are hashed; password hashes are never returned by the API.

## Admin History feature

In the Admin dashboard, select **History** on any employee request. A modal opens with all leave requests belonging to that employee, including submission date, leave type, date range, number of days, current status and administrator comment. This is an employee-level history view; it does not change or approve any request. Use the employee filter to narrow the main table when you want to review that employee's records in the dashboard itself.

## API endpoints

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| POST | `/api/auth/register` | Create an Employee account | Public; Employee role only |
| POST | `/api/auth/login` | Validate credentials and issue JWT | Public |
| GET | `/api/auth/me` | Current authenticated user | Authenticated |
| GET | `/api/leaves` | List requests; role-scoped; supports filters | Admin / Employee |
| POST | `/api/leaves` | Create leave request | Employee |
| GET | `/api/leaves/<id>` | Retrieve one request | Admin / Owner |
| PUT/PATCH | `/api/leaves/<id>` | Edit a Pending request | Owner |
| DELETE | `/api/leaves/<id>` | Cancel a Pending request | Owner |
| PATCH | `/api/leaves/<id>/decision` | Approve/reject a Pending request | Admin |
| GET | `/api/employees` | List active employees for filtering | Admin |

The browser does not call these API endpoints directly. It calls the corresponding Flask Client routes, which attach the JWT server-side.

## Tests (Ubuntu / Linux)

The API and Client each have a separate test suite. Tests use Flask's test client and do not require either development server to be running. The API test configuration uses an isolated in-memory SQLite database.

Run API tests:

```bash
cd leave_management/server
source .venv/bin/activate
pytest -v
```

Run Client tests in another terminal:

```bash
cd leave_management/client
source .venv/bin/activate
pytest -v
```

Run both suites separately; each folder has its own pytest configuration and dependencies. For a concise result use `pytest -q`.

## Useful development commands

```bash
# Show available API CLI commands (from server/)
flask --app run.py --help

# Create an additional Employee from the command line (from server/)
flask --app run.py create-employee

# Create a migration after changing SQLAlchemy models (from server/)
flask --app run.py db migrate -m "describe schema change"
flask --app run.py db upgrade

# Check changed files (from project root)
git status
```

## Security and operational notes

- Never commit `.env`, virtual environments, SQLite databases with real data, logs, session files, access tokens or credentials.
- Admin/Employee permissions and request ownership are enforced by the REST API, not only by hiding UI controls.
- Employees cannot change `status` or `admin_comment`; only Admins can decide Pending requests. Decisions are final.
- CSRF tokens are sent with Client AJAX state-changing requests. Session cookies are HttpOnly and SameSite=Lax.
- Cache keys are scoped to the request context and mutation services invalidate relevant cached reads. Authentication responses and tokens are not cached.
- Logs are written under each application's `logs/` directory. Never log passwords, password hashes, JWTs, session cookies or secret values.
- Use HTTPS, secure cookie settings, managed secrets and an appropriate production database before deployment.
