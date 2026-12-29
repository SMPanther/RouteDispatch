from pathlib import Path


def create_app(database=None):
    from flask import Flask
    from app.api.demo import demo
    from app.api.operations import operations
    from app.utils.config import database_path

    app = Flask(__name__)
    app.config["DATABASE"] = Path(database) if database is not None else database_path()
    app.register_blueprint(demo)
    app.register_blueprint(operations)
    return app
