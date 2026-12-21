import hashlib
import hmac
import os
import secrets
import sqlite3


# ==================================================
# 1. DATABASE CONFIGURATION
# ==================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "employees.db")

DEFAULT_DOCUMENTS = [
    "Government Identity Proof",
    "Address Proof",
    "Educational Certificates",
    "Passport Size Photograph",
    "Bank Account Details",
]


# ==================================================
# 2. DATABASE CONNECTION
# ==================================================

def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# ==================================================
# 3. PASSWORD SECURITY
# ==================================================

def hash_password(password):
    salt = secrets.token_hex(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        260000,
    ).hex()
    return salt, password_hash


def verify_password(password, salt, stored_hash):
    if not salt or not stored_hash:
        return False
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        260000,
    ).hex()
    return hmac.compare_digest(password_hash, stored_hash)


# ==================================================
# 4. INITIALIZE DATABASE TABLES
# ==================================================

def _ensure_employee_columns(cursor):
    columns = {
        row["name"]
        for row in cursor.execute("PRAGMA table_info(employees)").fetchall()
    }
    if "password_salt" not in columns:
        cursor.execute(
            "ALTER TABLE employees ADD COLUMN password_salt TEXT NOT NULL DEFAULT ''"
        )
    if "password_hash" not in columns:
        cursor.execute(
            "ALTER TABLE employees ADD COLUMN password_hash TEXT NOT NULL DEFAULT ''"
        )


def initialize_database():
    connection = get_connection()
    cursor = connection.cursor()

    # EMPLOYEE TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            department TEXT NOT NULL,
            password_salt TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    _ensure_employee_columns(cursor)

    # DOCUMENT CHECKLIST TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS onboarding_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            document_name TEXT NOT NULL,
            submitted INTEGER DEFAULT 0,
            FOREIGN KEY (employee_id)
                REFERENCES employees(id)
                ON DELETE CASCADE,
            UNIQUE(employee_id, document_name)
        )
    """)

    # CHATBOT FEEDBACK TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chatbot_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
            comments TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (employee_id)
                REFERENCES employees(id)
                ON DELETE CASCADE
        )
    """)

    connection.commit()
    connection.close()


# ==================================================
# 5. EMPLOYEE REGISTRATION
# ==================================================

def register_employee(name, email, department, password):
    connection = get_connection()

    try:
        salt, password_hash = hash_password(password)
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO employees (
                name,
                email,
                department,
                password_salt,
                password_hash
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            name,
            email.strip().lower(),
            department,
            salt,
            password_hash,
        ))

        employee_id = cursor.lastrowid

        # CREATE DEFAULT DOCUMENT CHECKLIST
        for document in DEFAULT_DOCUMENTS:
            cursor.execute("""
                INSERT INTO onboarding_documents (
                    employee_id,
                    document_name,
                    submitted
                )
                VALUES (?, ?, 0)
            """, (
                employee_id,
                document,
            ))

        connection.commit()
        return True, "Registration successful!"

    except sqlite3.IntegrityError:
        connection.rollback()
        return False, "An account with this email already exists."

    except Exception as error:
        connection.rollback()
        return False, f"Registration failed: {error}"

    finally:
        connection.close()


# ==================================================
# 6. EMPLOYEE LOGIN
# ==================================================

def login_employee(email, password):
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, name, email, department, password_salt, password_hash
            FROM employees
            WHERE email = ?
        """, (
            email.strip().lower(),
        ))

        employee = cursor.fetchone()
        if employee is None:
            return None

        salt = employee["password_salt"]
        stored_hash = employee["password_hash"]
        if not salt:
            return None

        if verify_password(password, salt, stored_hash):
            return {
                "id": employee["id"],
                "name": employee["name"],
                "email": employee["email"],
                "department": employee["department"],
            }

        return None

    finally:
        connection.close()


# ==================================================
# 7. RESET EMPLOYEE PASSWORD (DEV / MIGRATION)
# ==================================================

def reset_employee_password(email, new_password):
    salt, password_hash = hash_password(new_password)
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE employees
            SET password_salt = ?, password_hash = ?
            WHERE email = ?
        """, (
            salt,
            password_hash,
            email.strip().lower(),
        ))
        connection.commit()
        return cursor.rowcount > 0

    finally:
        connection.close()


# ==================================================
# 8. GET EMPLOYEE DETAILS
# ==================================================

def get_employee(employee_id):
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, name, email, department, created_at
            FROM employees
            WHERE id = ?
        """, (
            employee_id,
        ))

        employee = cursor.fetchone()
        if employee:
            return dict(employee)
        return None

    finally:
        connection.close()


# ==================================================
# 9. GET DOCUMENT CHECKLIST STATUS
# ==================================================

def get_document_status(employee_id):
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT document_name, submitted
            FROM onboarding_documents
            WHERE employee_id = ?
            ORDER BY id
        """, (
            employee_id,
        ))

        documents = cursor.fetchall()
        return [
            (document["document_name"], bool(document["submitted"]))
            for document in documents
        ]

    finally:
        connection.close()


# ==================================================
# 10. UPDATE DOCUMENT CHECKLIST STATUS
# ==================================================

def update_document_status(employee_id, document_name, submitted):
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE onboarding_documents
            SET submitted = ?
            WHERE employee_id = ?
            AND document_name = ?
        """, (
            1 if submitted else 0,
            employee_id,
            document_name,
        ))
        connection.commit()

    finally:
        connection.close()


# ==================================================
# 11. CHATBOT FEEDBACK
# ==================================================

def save_chatbot_feedback(employee_id, rating, comments=""):
    if isinstance(rating, bool) or not isinstance(rating, int) or not 1 <= rating <= 5:
        return False
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO chatbot_feedback (
                employee_id,
                rating,
                comments
            )
            VALUES (?, ?, ?)
        """, (
            employee_id,
            rating,
            (comments or "").strip(),
        ))
        connection.commit()
        return True
    except Exception:
        connection.rollback()
        return False
    finally:
        connection.close()


# ==================================================
# 12. INITIALIZE DATABASE AUTOMATICALLY
# ==================================================

initialize_database()
