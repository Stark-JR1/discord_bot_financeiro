from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class ConfigurationError(RuntimeError):
    """Erro gerado quando uma configuração obrigatória está ausente ou inválida."""


def _optional_int(name: str) -> int | None:
    value = os.getenv(name, "").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError as exc:
        raise ConfigurationError(f"{name} deve conter um número inteiro.") from exc


def _int(name: str, default: int) -> int:
    value = os.getenv(name, str(default)).strip()
    try:
        return int(value)
    except ValueError as exc:
        raise ConfigurationError(f"{name} deve conter um número inteiro.") from exc


def _bool(name: str, default: bool) -> bool:
    value = os.getenv(name, str(default)).strip().lower()
    if value in {"1", "true", "yes", "on"}:
        return True
    if value in {"0", "false", "no", "off"}:
        return False
    raise ConfigurationError(f"{name} deve ser true ou false.")


@dataclass(frozen=True, slots=True)
class Settings:
    discord_token: str
    guild_id: int | None
    database_url: str
    timezone_name: str
    log_level: str
    canal_relatorios_id: int | None
    canal_alertas_id: int | None
    relatorio_hora: int
    relatorio_minuto: int
    dias_alerta_aprovacao_rc: int
    dias_critico_aprovacao_rc: int
    dias_alerta_geracao_pc: int
    dias_critico_geracao_pc: int
    dias_alerta_pc_registrada: int
    dias_critico_pc_registrada: int
    cargo_admin_id: int | None
    cargo_operador_id: int | None
    cargo_consulta_id: int | None
    enable_message_content: bool

    @property
    def timezone(self) -> ZoneInfo:
        try:
            return ZoneInfo(self.timezone_name)
        except Exception as exc:
            raise ConfigurationError(f"Timezone inválido: {self.timezone_name}") from exc

    @property
    def is_discord_configured(self) -> bool:
        return bool(self.discord_token)


def get_settings(require_token: bool = False) -> Settings:
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if require_token and not token:
        raise ConfigurationError("DISCORD_TOKEN não configurado. Copie .env.example para .env.")

    database_url = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'data' / 'planner.db').as_posix()}",
    ).strip()

    settings = Settings(
        discord_token=token,
        guild_id=_optional_int("GUILD_ID"),
        database_url=database_url,
        timezone_name=os.getenv("TIMEZONE", "America/Sao_Paulo").strip(),
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper(),
        canal_relatorios_id=_optional_int("CANAL_RELATORIOS_ID"),
        canal_alertas_id=_optional_int("CANAL_ALERTAS_ID"),
        relatorio_hora=_int("RELATORIO_HORA", 8),
        relatorio_minuto=_int("RELATORIO_MINUTO", 0),
        dias_alerta_aprovacao_rc=_int("DIAS_ALERTA_APROVACAO_RC", 2),
        dias_critico_aprovacao_rc=_int("DIAS_CRITICO_APROVACAO_RC", 4),
        dias_alerta_geracao_pc=_int("DIAS_ALERTA_GERACAO_PC", 2),
        dias_critico_geracao_pc=_int("DIAS_CRITICO_GERACAO_PC", 4),
        dias_alerta_pc_registrada=_int("DIAS_ALERTA_PC_REGISTRADA", 1),
        dias_critico_pc_registrada=_int("DIAS_CRITICO_PC_REGISTRADA", 3),
        cargo_admin_id=_optional_int("CARGO_ADMIN_ID"),
        cargo_operador_id=_optional_int("CARGO_OPERADOR_ID"),
        cargo_consulta_id=_optional_int("CARGO_CONSULTA_ID"),
        enable_message_content=_bool("ENABLE_MESSAGE_CONTENT", True),
    )

    if not 0 <= settings.relatorio_hora <= 23:
        raise ConfigurationError("RELATORIO_HORA deve estar entre 0 e 23.")
    if not 0 <= settings.relatorio_minuto <= 59:
        raise ConfigurationError("RELATORIO_MINUTO deve estar entre 0 e 59.")
    return settings
