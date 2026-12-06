from flask import Flask, jsonify, request
from flask_cors import CORS

from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    jwt_required
)

from werkzeug.security import check_password_hash
from database import get_db_connection

from datetime import timedelta


# ==========================================
# 1. FLASK CONFIGURATION
# ==========================================

app = Flask(__name__)

CORS(app, origins=["http://localhost:5173"])

app.config["JWT_SECRET_KEY"] = None

# database.py loads the backend .env file
import os

from dotenv import load_dotenv
from pathlib import Path

env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path)

app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")

if not app.config["JWT_SECRET_KEY"]:
    raise RuntimeError("JWT_SECRET_KEY is missing from backend/.env")

app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=30)

jwt = JWTManager(app)


# ==========================================
# 2. HEALTH CHECK API
# ==========================================

@app.route("/api/health", methods=["GET"])
def health():

    return jsonify({
        "status": "success",
        "message": "Digital Heritage Karnataka backend is running!"
    }), 200


# ==========================================
# 3. ADMIN LOGIN API
# ==========================================

@app.route("/api/login", methods=["POST"])
def admin_login():

    data = request.get_json(silent=True) or {}

    username = data.get("username")
    password = data.get("password")

    if (
        not isinstance(username, str)
        or not isinstance(password, str)
        or not username.strip()
        or not password
    ):
        return jsonify({
            "status": "error",
            "message": "Username and password are required"
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id, username, password_hash
            FROM admins
            WHERE username = %s
            """,
            (username.strip(),)
        )

        admin = cursor.fetchone()

        if not admin or not check_password_hash(
            admin["password_hash"], password
        ):
            return jsonify({
                "status": "error",
                "message": "Invalid username or password"
            }), 401

        access_token = create_access_token(
            identity=str(admin["id"])
        )

        return jsonify({
            "status": "success",
            "message": "Login successful",
            "access_token": access_token,
            "username": admin["username"]
        }), 200

    except Exception:
        app.logger.exception("Admin login failed")

        return jsonify({
            "status": "error",
            "message": "Unable to process login"
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# 4. GET HERITAGE API - READ
# ==========================================

@app.route("/api/heritage", methods=["GET"])
def get_heritage():

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                id,
                name,
                district,
                category,
                dynasty,
                description,
                image_url
            FROM heritage_sites
            ORDER BY id
        """)

        heritage_sites = cursor.fetchall()

        return jsonify(heritage_sites), 200

    except Exception:
        app.logger.exception("Unable to fetch heritage sites")

        return jsonify({
            "status": "error",
            "message": "Unable to fetch heritage sites"
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# 5. POST HERITAGE API - CREATE
# ==========================================

@app.route("/api/heritage", methods=["POST"])
@jwt_required()
def add_heritage():

    data = request.get_json(silent=True) or {}

    name = data.get("name")
    district = data.get("district")
    category = data.get("category")

    if not all(
        isinstance(value, str) and value.strip()
        for value in [name, district, category]
    ):
        return jsonify({
            "status": "error",
            "message": "Name, district and category are required"
        }), 400

    dynasty = data.get("dynasty") or ""
    description = data.get("description") or ""
    image_url = data.get("image_url") or ""

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO heritage_sites
            (name, district, category, dynasty, description, image_url)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                name.strip(),
                district.strip(),
                category.strip(),
                dynasty,
                description,
                image_url
            )
        )

        connection.commit()

        new_id = cursor.lastrowid

        return jsonify({
            "status": "success",
            "message": "Heritage site added successfully",
            "id": new_id
        }), 201

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Unable to add heritage site")

        return jsonify({
            "status": "error",
            "message": "Unable to add heritage site"
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# 6. PUT HERITAGE API - UPDATE
# ==========================================

@app.route("/api/heritage/<int:site_id>", methods=["PUT"])
@jwt_required()
def update_heritage(site_id):

    data = request.get_json(silent=True) or {}

    name = data.get("name")
    district = data.get("district")
    category = data.get("category")

    if not all(
        isinstance(value, str) and value.strip()
        for value in [name, district, category]
    ):
        return jsonify({
            "status": "error",
            "message": "Name, district and category are required"
        }), 400

    dynasty = data.get("dynasty") or ""
    description = data.get("description") or ""
    image_url = data.get("image_url") or ""

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        # Check whether the heritage site exists
        cursor.execute(
            "SELECT id FROM heritage_sites WHERE id = %s",
            (site_id,)
        )

        existing_site = cursor.fetchone()

        if not existing_site:
            return jsonify({
                "status": "error",
                "message": "Heritage site not found"
            }), 404

        cursor.execute(
            """
            UPDATE heritage_sites
            SET name = %s,
                district = %s,
                category = %s,
                dynasty = %s,
                description = %s,
                image_url = %s
            WHERE id = %s
            """,
            (
                name.strip(),
                district.strip(),
                category.strip(),
                dynasty,
                description,
                image_url,
                site_id
            )
        )

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Heritage site updated successfully",
            "id": site_id
        }), 200

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Unable to update heritage site")

        return jsonify({
            "status": "error",
            "message": "Unable to update heritage site"
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# 7. DELETE HERITAGE API - DELETE
# ==========================================

@app.route("/api/heritage/<int:site_id>", methods=["DELETE"])
@jwt_required()
def delete_heritage(site_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM heritage_sites WHERE id = %s",
            (site_id,)
        )

        if cursor.rowcount == 0:
            connection.rollback()

            return jsonify({
                "status": "error",
                "message": "Heritage site not found"
            }), 404

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Heritage site deleted successfully",
            "id": site_id
        }), 200

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Unable to delete heritage site")

        return jsonify({
            "status": "error",
            "message": "Unable to delete heritage site"
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# 8. START FLASK SERVER
# ==========================================

if __name__ == "__main__":
    app.run(debug=True, port=5000)
