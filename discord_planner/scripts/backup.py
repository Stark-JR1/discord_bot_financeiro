from __future__ import annotations

from datetime import datetime
from pathlib import Path
import shutil
import sqlite3
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bot.config import BASE_DIR, get_settings


def sqlite_path_from_url(url: str) -> Path:
    prefix = "sqlite:///"
    if not url.startswith(prefix):
        raise RuntimeError("O backup automático atual suporta apenas SQLite.")
    raw = url.removeprefix(prefix)
    path = Path(raw)
    if not path.is_absolute():
        path = BASE_DIR / path
    return path


def create_backup() -> Path:
    source = sqlite_path_from_url(get_settings().database_url)
    if not source.exists():
        raise FileNotFoundError(
            f"Banco não encontrado: {source}. Execute scripts/init_db.py primeiro."
        )

    backup_dir = BASE_DIR / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    target = backup_dir / f"planner_{datetime.now():%Y%m%d_%H%M%S}.db"

    source_connection = sqlite3.connect(source)
    target_connection = sqlite3.connect(target)
    try:
        source_connection.backup(target_connection)
    finally:
        target_connection.close()
        source_connection.close()

    return target


if __name__ == "__main__":
    arquivo = create_backup()
    print(f"Backup criado: {arquivo}")
