from pathlib import Path
import sqlite3

from scripts.backup import sqlite_path_from_url


def test_sqlite_path_relativo():
    path = sqlite_path_from_url("sqlite:///data/planner.db")
    assert path.name == "planner.db"
    assert path.parent.name == "data"
