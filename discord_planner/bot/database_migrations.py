from __future__ import annotations

import shutil
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import Engine, inspect, text

from bot.config import BASE_DIR

MIGRATION_001 = "001_status_atualizado_em"


def _backup_sqlite(engine: Engine) -> None:
    database = engine.url.database
    if engine.url.get_backend_name() != "sqlite" or database in {None, ":memory:"}:
        return
    if database is None:
        return
    source = Path(database)
    if not source.is_absolute():
        source = BASE_DIR / source
    if not source.exists():
        return
    target = BASE_DIR / "backups" / f"planner-pre-migration-{datetime.now(UTC):%Y%m%d%H%M%S}.db"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def run_migrations(engine: Engine) -> None:
    """Aplica mudanças incrementais sem recriar nem apagar tabelas existentes."""
    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE TABLE IF NOT EXISTS schema_migrations (version VARCHAR(100) PRIMARY KEY, applied_at DATETIME NOT NULL)"
            )
        )
        applied = {
            row[0] for row in connection.execute(text("SELECT version FROM schema_migrations"))
        }
    if MIGRATION_001 in applied:
        return

    tables = set(inspect(engine).get_table_names())
    if "processos" not in tables:
        return
    columns = {column["name"] for column in inspect(engine).get_columns("processos")}
    _backup_sqlite(engine)
    with engine.begin() as connection:
        if "status_atualizado_em" not in columns:
            connection.execute(
                text("ALTER TABLE processos ADD COLUMN status_atualizado_em DATETIME")
            )
        connection.execute(
            text(
                "UPDATE processos SET status_atualizado_em = updated_at WHERE status_atualizado_em IS NULL"
            )
        )
        connection.execute(
            text(
                "INSERT OR IGNORE INTO configuracoes (chave, valor, descricao, updated_at) VALUES ('painel_relatorio_canal_id', '', 'Canal da mensagem fixa do painel.', CURRENT_TIMESTAMP)"
            )
        )
        connection.execute(
            text(
                "INSERT OR IGNORE INTO configuracoes (chave, valor, descricao, updated_at) VALUES ('painel_relatorio_mensagem_id', '', 'Mensagem fixa do painel.', CURRENT_TIMESTAMP)"
            )
        )
        connection.execute(
            text(
                "INSERT INTO schema_migrations (version, applied_at) VALUES (:version, CURRENT_TIMESTAMP)"
            ),
            {"version": MIGRATION_001},
        )
