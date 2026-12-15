import secrets
import hmac

from functools import wraps
from flask import (
    Blueprint,
    jsonify,
    request,
    session
)

from service.auth_service import (
    AuthError,
    register_user,
    authenticate_user,
    get_user_by_id
)


auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/api/auth"
)


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):

        if not session.get("user_id"):
            return jsonify({
                "status": "error",
                "message": "Silakan login terlebih dahulu."
            }), 401

        return func(*args, **kwargs)

    return wrapper


def roles_required(*allowed_roles):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):

            if not session.get("user_id"):
                return jsonify({
                    "status": "error",
                    "message": "Silakan login terlebih dahulu."
                }), 401

            if session.get("role") not in allowed_roles:
                return jsonify({
                    "status": "error",
                    "message": "Anda tidak memiliki hak akses."
                }), 403

            return func(*args, **kwargs)

        return wrapper
    return decorator


def csrf_valid():
    token = request.headers.get("X-CSRF-Token", "")
    expected = session.get("csrf_token", "")

    return bool(
        token and expected
        and hmac.compare_digest(token, expected)
    )


def csrf_error():
    return jsonify({
        "status": "error",
        "message": "Token CSRF tidak valid. Muat ulang sesi."
    }), 403


@auth_bp.route("/csrf", methods=["GET"])
def get_csrf_token():
    if not session.get("csrf_token"):
        session["csrf_token"] = secrets.token_urlsafe(32)

    return jsonify({
        "status": "success",
        "csrf_token": session["csrf_token"]
    }), 200


@auth_bp.route("/register", methods=["POST"])
def register():
    if not csrf_valid():
        return csrf_error()

    if not request.is_json:
        return jsonify({
            "status": "error",
            "message": "Content-Type harus application/json."
        }), 400

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return jsonify({
            "status": "error",
            "message": "Body JSON tidak valid."
        }), 400

    try:
        user = register_user(
            nama=payload.get("nama"),
            email=payload.get("email"),
            password=payload.get("password")
        )

        return jsonify({
            "status": "success",
            "message": "Registrasi berhasil. Silakan login.",
            "data": {
                "user": user
            }
        }), 201

    except AuthError as err:
        return jsonify({
            "status": "error",
            "message": err.message
        }), err.status_code

    except Exception:
        return jsonify({
            "status": "error",
            "message": "Terjadi kesalahan pada server."
        }), 500


@auth_bp.route("/login", methods=["POST"])
def login():
    if not csrf_valid():
        return csrf_error()

    if not request.is_json:
        return jsonify({
            "status": "error",
            "message": "Content-Type harus application/json."
        }), 400

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return jsonify({
            "status": "error",
            "message": "Body JSON tidak valid."
        }), 400

    try:
        user = authenticate_user(
            email=payload.get("email"),
            password=payload.get("password")
        )

        # Mengganti sesi lama untuk menghindari session fixation.
        session.clear()
        session.permanent = True
        session["user_id"] = user["id_user"]
        session["role"] = user["role"]
        session["csrf_token"] = secrets.token_urlsafe(32)

        return jsonify({
            "status": "success",
            "message": "Login berhasil.",
            "data": {
                "user": user
            }
        }), 200

    except AuthError as err:
        return jsonify({
            "status": "error",
            "message": err.message
        }), err.status_code

    except Exception:
        return jsonify({
            "status": "error",
            "message": "Terjadi kesalahan pada server."
        }), 500


@auth_bp.route("/me", methods=["GET"])
@login_required
def me():
    try:
        user = get_user_by_id(session["user_id"])

        if not user:
            session.clear()

            return jsonify({
                "status": "error",
                "message": "Sesi berakhir. Silakan login kembali."
            }), 401

        return jsonify({
            "status": "success",
            "data": {
                "user": user
            }
        }), 200

    except Exception:
        return jsonify({
            "status": "error",
            "message": "Gagal memeriksa sesi pengguna."
        }), 500


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    if not csrf_valid():
        return csrf_error()

    session.clear()

    return jsonify({
        "status": "success",
        "message": "Logout berhasil."
    }), 200