from __future__ import annotations

from datetime import datetime

from bot.config import get_settings


def formatar_data_hora(value: datetime | None) -> str:
    if value is None:
        return "Não informado"
    timezone = get_settings().timezone
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone)
    return value.astimezone(timezone).strftime("%d/%m/%Y %H:%M")
