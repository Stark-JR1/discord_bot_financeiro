from __future__ import annotations

from bot.utils.enums import StatusProcesso


STATUS_EMOJI = {
    StatusProcesso.AGUARDANDO_APROVACAO_RC: "🔴",
    StatusProcesso.AGUARDANDO_GERACAO_PC: "🟡",
    StatusProcesso.PC_REGISTRADA: "🟠",
    StatusProcesso.CONCLUIDO: "🟢",
    StatusProcesso.CANCELADO: "⚫",
}


def status_com_emoji(status: StatusProcesso) -> str:
    return f"{STATUS_EMOJI[status]} {status.descricao}"
