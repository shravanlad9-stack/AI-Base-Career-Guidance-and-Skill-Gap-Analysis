"""
create_admin.py — Seeds or resets the admin user in the CareerAI database.
Run once:  python scripts/create_admin.py
"""

import os
import sys

# Make sure the project root is on sys.path
basedir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, basedir)

from werkzeug.security import generate_password_hash
from database.db import Database

# ── Admin credentials ──────────────────────────────────────────────────────────
ADMIN_EMAIL    = "admin@careerai.com"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "Admin@12345"          # Change this in production!
ADMIN_NAME     = "Administrator"
# ──────────────────────────────────────────────────────────────────────────────

def create_admin():
    print("=" * 55)
    print("  CareerAI — Admin User Setup")
    print("=" * 55)

    if not Database.check_connection():
        print("\n[ERROR] Cannot connect to MySQL.")
        print("  Make sure your .env credentials are correct and MySQL is running.\n")
        sys.exit(1)

    # Ensure schema exists
    Database.initialize_schema()

    conn = Database.get_connection()
    if not conn:
        print("[ERROR] Failed to get DB connection after schema init.")
        sys.exit(1)

    cursor = conn.cursor(dictionary=True)

    try:
        # Check if admin already exists
        cursor.execute("SELECT id, email, role FROM users WHERE email = %s", (ADMIN_EMAIL,))
        existing = cursor.fetchone()

        password_hash = generate_password_hash(ADMIN_PASSWORD, method='scrypt')

        if existing:
            # Update password and ensure role is 'admin'
            cursor.execute(
                "UPDATE users SET password_hash = %s, role = 'admin' WHERE email = %s",
                (password_hash, ADMIN_EMAIL)
            )
            conn.commit()
            print(f"\n[OK] Admin user already exists — password reset & role confirmed.")
        else:
            # Insert new admin user
            cursor.execute(
                "INSERT INTO users (username, email, password_hash, role) VALUES (%s, %s, %s, 'admin')",
                (ADMIN_USERNAME, ADMIN_EMAIL, password_hash)
            )
            user_id = cursor.lastrowid

            # Create profile row
            cursor.execute(
                "INSERT INTO profiles (user_id, full_name) VALUES (%s, %s)",
                (user_id, ADMIN_NAME)
            )
            conn.commit()
            print(f"\n[OK] Admin user created successfully (id={user_id}).")

        print("\n  Login credentials:")
        print(f"    Email    : {ADMIN_EMAIL}")
        print(f"    Password : {ADMIN_PASSWORD}")
        print(f"    Role     : admin")
        print("\n  Go to:  http://127.0.0.1:5000/login")
        print("=" * 55 + "\n")

    except Exception as e:
        conn.rollback()
        print(f"\n[ERROR] {e}\n")
        sys.exit(1)
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    create_admin()
