import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]


def database_path():
    load_dotenv(ROOT / ".env")
    return ROOT / os.getenv("ROUTEDISPATCH_DB", "instance/routedispatch.sqlite3")
