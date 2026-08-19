"""
Secure admin account creation.

Run with:
    python create_admin.py

- Prompts for username, email, and password (password input is hidden).
- Enforces a minimum password length.
- Hashes the password with Argon2id before storing it.
- Never prints or logs the plaintext password.
- Refuses to create a duplicate username/email.

There is no default admin/admin account created automatically - you
must run this script deliberately.
"""
import getpass
import re
import sys

from sqlalchemy import select

from app.database import SessionLocal
from app.models import AdminUser
from app.security import hash_password

USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.-]{3,64}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 12


def prompt_username() -> str:
    while True:
        username = input("Admin username: ").strip()
        if USERNAME_RE.match(username):
            return username
        print("Invalid username. Use 3-64 characters: letters, numbers, _ . -")


def prompt_email() -> str:
    while True:
        email = input("Admin email: ").strip()
        if EMAIL_RE.match(email):
            return email
        print("Invalid email address.")


def prompt_password() -> str:
    while True:
        password = getpass.getpass(f"Admin password (min {MIN_PASSWORD_LENGTH} chars): ")
        if len(password) < MIN_PASSWORD_LENGTH:
            print(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
            continue
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("Passwords do not match. Try again.")
            continue
        return password


def main() -> None:
    print("=== Create Admin Account ===")
    username = prompt_username()
    email = prompt_email()
    password = prompt_password()

    db = SessionLocal()
    try:
        existing = db.scalar(
            select(AdminUser).where(
                (AdminUser.username == username) | (AdminUser.email == email)
            )
        )
        if existing:
            print("An admin with this username or email already exists. Aborting.")
            sys.exit(1)

        admin = AdminUser(
            username=username,
            email=email,
            password_hash=hash_password(password),
        )
        db.add(admin)
        db.commit()
        print(f"Admin account '{username}' created successfully.")
    finally:
        db.close()

    # Explicitly drop the reference; nothing was ever printed or logged.
    del password


if __name__ == "__main__":
    main()
