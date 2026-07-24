from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import text

from bot.config import ConfigurationError, get_settings
from bot.database import engine, init_db


def main() -> int:
    try:
        settings = get_settings()
        _ = settings.timezone
        init_db()
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        print("OK: configuração, timezone e banco estão funcionando.")
        if not settings.discord_token:
            print("AVISO: DISCORD_TOKEN ainda não foi configurado.")
        return 0
    except ConfigurationError as exc:
        print(f"ERRO DE CONFIGURAÇÃO: {exc}")
        return 2
    except Exception as exc:
        print(f"ERRO NO HEALTHCHECK: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
