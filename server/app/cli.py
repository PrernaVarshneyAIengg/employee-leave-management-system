"""Flask CLI commands for database setup and account creation.

Usage (from the ``server`` folder)::

    flask --app run.py init-db        # quick create_all (alternative to migrations)
    flask --app run.py create-admin   # reads ADMIN_* values from .env
    flask --app run.py create-employee
    flask --app run.py seed-demo      # optional demo employees
"""

import os

import click
from sqlalchemy import select

from app.extensions import db
from app.models import ROLE_ADMIN, ROLE_EMPLOYEE, Employee
from app.utils.errors import ValidationError
from app.utils.validators import validate_email, validate_password


def _create_account(full_name, email, password, role) -> bool:
    """Create an account; return False when the email already exists."""
    email = validate_email(email)
    validate_password(password)

    if db.session.scalar(select(Employee).where(Employee.email == email)):
        return False

    employee = Employee(full_name=full_name.strip(), email=email, role=role)
    employee.set_password(password)
    db.session.add(employee)
    db.session.commit()
    return True


def register_cli(app) -> None:
    """Register all custom commands on the Flask app."""

    @app.cli.command("init-db")
    def init_db():
        """Create all tables directly from the models."""
        db.create_all()
        click.echo("Database tables created.")

    @app.cli.command("create-admin")
    def create_admin():
        """Create the Admin account from ADMIN_* environment variables."""
        name = os.environ.get("ADMIN_NAME", "System Admin")
        email = os.environ.get("ADMIN_EMAIL")
        password = os.environ.get("ADMIN_PASSWORD")
        if not email or not password:
            raise click.ClickException("Set ADMIN_EMAIL and ADMIN_PASSWORD in .env.")

        try:
            created = _create_account(name, email, password, ROLE_ADMIN)
        except ValidationError as error:
            raise click.ClickException(error.message)
        click.echo("Admin created." if created else "Admin already exists.")

    @app.cli.command("create-employee")
    @click.option("--name", prompt="Full name")
    @click.option("--email", prompt="Email")
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def create_employee(name, email, password):
        """Create a regular Employee account."""
        try:
            created = _create_account(name, email, password, ROLE_EMPLOYEE)
        except ValidationError as error:
            raise click.ClickException(error.message)
        click.echo("Employee created." if created else "Email already exists.")

    @app.cli.command("seed-demo")
    def seed_demo():
        """Create two demo employees (password from DEMO_EMPLOYEE_PASSWORD)."""
        password = os.environ.get("DEMO_EMPLOYEE_PASSWORD")
        if not password:
            raise click.ClickException("Set DEMO_EMPLOYEE_PASSWORD in .env.")

        demo_users = [
            ("Alice Employee", "alice@example.com"),
            ("Bob Employee", "bob@example.com"),
        ]
        for name, email in demo_users:
            created = _create_account(name, email, password, ROLE_EMPLOYEE)
            click.echo(f"{email}: {'created' if created else 'already exists'}")
