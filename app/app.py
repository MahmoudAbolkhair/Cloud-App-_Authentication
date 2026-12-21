

import os
import time

import psycopg
from flask import Flask, jsonify, request

app = Flask(__name__)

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
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS visits (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(100) NOT NULL
                    )
                """)
            print("Database connected successfully!")
            return
        except psycopg.OperationalError:
            print(f"Waiting for database... attempt {attempt + 1}")
            time.sleep(3)

    raise RuntimeError("Could not connect to database")


@app.route("/")
def home():
    return jsonify({
        "message": "Cloud Project API is running!",
        "status": "success"
    })


@app.route("/health")
def health():
    return jsonify({"status": "healthy"})


@app.route("/visits", methods=["GET"])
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
def add_visit():
    data = request.get_json(silent=True) or {}
    name = data.get("name")

    if not isinstance(name, str) or not name.strip():
        return jsonify({"error": "Name is required"}), 400

    with get_db_connection() as conn:
        row = conn.execute(
            "INSERT INTO visits (name) VALUES (%s) RETURNING id, name",
            (name.strip(),)
        ).fetchone()

    return jsonify({"id": row[0], "name": row[1]}), 201


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)
