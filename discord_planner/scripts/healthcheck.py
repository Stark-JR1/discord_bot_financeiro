from __future__ import annotations

import sys
from importlib.util import find_spec
from pathlib import Path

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
        print("[OK] Configuração, timezone e banco")
        try:
            import discord

            print(f"[OK] discord.py {discord.__version__}")
        except ImportError:
            print("[WARN] discord.py ausente")
        if find_spec("nacl"):
            print("[OK] PyNaCl instalado")
        else:
            print("[WARN] PyNaCl ausente; Voice não será utilizado")
        if find_spec("davey"):
            print("[INFO] Davey instalado")
        else:
            print("[INFO] Davey é opcional para Voice e não afeta comandos administrativos")
        print(
            "[OK] Message Content Intent habilitado"
            if settings.enable_message_content
            else "[WARN] Message Content Intent desabilitado por ENABLE_MESSAGE_CONTENT"
        )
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
