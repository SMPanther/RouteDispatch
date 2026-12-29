"""Optional local HTTP access to the same services as the desktop client."""

from functools import wraps
import sqlite3

from flask import Blueprint, current_app, jsonify, request
from app.services.dispatch import Dispatch

operations = Blueprint("operations", __name__, url_prefix="/api")


def authenticated(function):
    @wraps(function)
    def endpoint(*args, **kwargs):
        auth = request.authorization
        if auth is None or auth.type.lower() != "basic":
            return {"error": "Sign in with a demo account."}, 401
        try:
            user = Dispatch.login(
                current_app.config["DATABASE"], auth.username or "", auth.password or ""
            )
        except ValueError:
            return {"error": "Invalid username or password."}, 401
        return function(user, *args, **kwargs)

    return endpoint


@operations.errorhandler(ValueError)
def bad_input(exc):
    return {"error": str(exc)}, 400


@operations.errorhandler(PermissionError)
def forbidden(exc):
    return {"error": str(exc)}, 403


@operations.errorhandler(sqlite3.Error)
def db_unavailable(exc):
    current_app.logger.exception("Database operation failed")
    return {"error": "Check your database configuration and run the seed script."}, 503


def payload():
    obj = request.get_json(silent=True)
    if not isinstance(obj, dict):
        raise ValueError("Supply a JSON object.")
    return obj


@operations.route("/orders", methods=["GET", "POST"])
@authenticated
def orders(user):
    if request.method == "GET":
        return jsonify(user.orders())
    data = payload()
    oid = user.place(
        data.get("pickup"), data.get("stops"), data.get("kind", "Delivery")
    )
    return user.snapshot(oid), 201


@operations.get("/orders/<int:oid>")
@authenticated
def order(user, oid):
    return user.snapshot(oid)


@operations.post("/clock")
@authenticated
def step(user):
    user.advance(payload().get("minutes", 1))
    return {"minute": user.reports()["minute"]}


@operations.post("/traffic")
@authenticated
def traffic(user):
    data = payload()
    user.traffic(data.get("from_id"), data.get("to_id"), data.get("multiplier"))
    return {"updated": True}


@operations.get("/reports")
@authenticated
def reports(user):
    return user.reports()
