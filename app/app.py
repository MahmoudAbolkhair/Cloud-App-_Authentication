
import os
import time
from functools import wraps

import psycopg
from flask import (
    Flask, jsonify, request, render_template,
    session, redirect, url_for
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ["FLASK_SECRET_KEY"]
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.getenv("COOKIE_SECURE", "false").lower() == "true"
)


def get_db_connection():
    return psycopg.connect(
        host=os.getenv("DB_HOST", "db"),
        dbname=os.getenv("DB_NAME", "cloud_db"),
        user=os.getenv("DB_USER", "cloud_user"),
        password=os.getenv("DB_PASSWORD"),
        port=5432
    )


def init_db():
    for attempt in range(10):
        try:
            with get_db_connection() as conn:
                # Existing visits table
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS visits (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(100) NOT NULL
                    )
                """)

                # New users table
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(100) NOT NULL,
                        email VARCHAR(255) UNIQUE NOT NULL,
                        password_hash TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

            print("Database initialized successfully!")
            return

        except psycopg.OperationalError:
            print(f"Waiting for database... attempt {attempt + 1}")
            time.sleep(3)

    raise RuntimeError("Could not connect to database")


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Authentication required"}), 401
        return func(*args, **kwargs)
    return wrapper


# Home page
@app.route("/")
def home():
    return render_template(
        "index.html",
        user_name=session.get("user_name")
    )


# Sign Up
@app.route("/signup", methods=["POST"])
def signup():
    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({"error": "All fields are required"}), 400

    if len(name) > 100 or len(email) > 255:
        return jsonify({"error": "Input is too long"}), 400

    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        return jsonify({"error": "Invalid email address"}), 400

    if len(password) < 8:
        return jsonify({
            "error": "Password must be at least 8 characters"
        }), 400

    password_hash = generate_password_hash(password)

    try:
        with get_db_connection() as conn:
            user = conn.execute("""
                INSERT INTO users (name, email, password_hash)
                VALUES (%s, %s, %s)
                RETURNING id, name, email
            """, (name, email, password_hash)).fetchone()

    except psycopg.errors.UniqueViolation:
        return jsonify({"error": "Email already registered"}), 409

    session.clear()
    session["user_id"] = user[0]
    session["user_name"] = user[1]

    return jsonify({
        "message": "Account created successfully",
        "user": {
            "id": user[0],
            "name": user[1],
            "email": user[2]
        }
    }), 201


# Login
@app.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    with get_db_connection() as conn:
        user = conn.execute("""
            SELECT id, name, email, password_hash
            FROM users
            WHERE email = %s
        """, (email,)).fetchone()

    if not user or not check_password_hash(user[3], password):
        return jsonify({"error": "Invalid email or password"}), 401

    session.clear()
    session["user_id"] = user[0]
    session["user_name"] = user[1]

    return jsonify({
        "message": "Login successful",
        "user": {
            "id": user[0],
            "name": user[1],
            "email": user[2]
        }
    })


# Logout
@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out successfully"})


# Health check
@app.route("/health")
def health():
    return jsonify({"status": "healthy"})


# Existing visits API - now protected
@app.route("/visits", methods=["GET"])
@login_required
def get_visits():
    with get_db_connection() as conn:
        rows = conn.execute(
            "SELECT id, name FROM visits ORDER BY id"
        ).fetchall()

    return jsonify([
        {"id": row[0], "name": row[1]}
        for row in rows
    ])


@app.route("/visits", methods=["POST"])
@login_required
def add_visit():
    data = request.get_json(silent=True) or {}
    name = data.get("name")

    if not isinstance(name, str) or not name.strip():
        return jsonify({"error": "Name is required"}), 400

    with get_db_connection() as conn:
        row = conn.execute("""
            INSERT INTO visits (name)
            VALUES (%s)
            RETURNING id, name
        """, (name.strip(),)).fetchone()

    return jsonify({"id": row[0], "name": row[1]}), 201


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)
