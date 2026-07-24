from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from datetime import datetime

import discord

from bot.config import get_settings
from bot.database import SessionLocal
from bot.repositories.configuracao_repository import ConfiguracaoRepository
from bot.services.relatorio_service import RelatorioService
from bot.utils.enums import StatusProcesso
from bot.utils.moeda import formatar_brl
from bot.utils.presentation import status_com_emoji

logger = logging.getLogger(__name__)
CHAVE_CANAL = "painel_relatorio_canal_id"
CHAVE_MENSAGEM = "painel_relatorio_mensagem_id"


async def atualizar_painel_seguro(bot: discord.Client) -> None:
    """Atualiza o resumo sem comprometer uma alteração já confirmada no banco."""
    try:
        from bot.views.painel_relatorio import PainelRelatorioView

        await PainelRelatorioService().atualizar(bot, lambda: PainelRelatorioView(bot))
    except Exception:
        logger.exception("Falha ao atualizar painel após alteração de processo.")


class PainelRelatorioService:
    """Mantém uma única mensagem pública de resumo, sem regras de processo na View."""

    _lock = asyncio.Lock()

    @staticmethod
    def conteudo() -> str:
        with SessionLocal() as session:
            resumo = RelatorioService(session).gerar_resumo()
        linhas = [
            "📊 **PAINEL DE PROCESSOS RC/PC**",
            f"Total em aberto: **{resumo.total_aberto}**",
            f"Valor total: **{formatar_brl(resumo.valor_total_aberto)}**",
        ]
        for status in (
            StatusProcesso.AGUARDANDO_APROVACAO_RC,
            StatusProcesso.AGUARDANDO_GERACAO_PC,
            StatusProcesso.PC_REGISTRADA,
        ):
            linhas.append(
                f"{status_com_emoji(status)} {status.descricao}: "
                f"**{resumo.por_status.get(status, 0)}**"
            )
        linhas.append(f"Última atualização: {datetime.now(get_settings().timezone):%d/%m/%Y %H:%M}")
        return "\n".join(linhas)

    async def atualizar(
        self,
        bot: discord.Client,
        view_factory: Callable[[], discord.ui.View],
    ) -> discord.Message | None:
        settings = get_settings()
        if not settings.canal_relatorios_id:
            logger.warning("Painel não atualizado: CANAL_RELATORIOS_ID não configurado.")
            return None
        async with self._lock:
            with SessionLocal() as session:
                configs = ConfiguracaoRepository(session)
                canal_id = int(configs.get_value(CHAVE_CANAL) or settings.canal_relatorios_id)
                mensagem_id = configs.get_value(CHAVE_MENSAGEM)
                channel = bot.get_channel(canal_id) or await bot.fetch_channel(canal_id)
                if not isinstance(channel, (discord.TextChannel, discord.Thread)):
                    raise ValueError("CANAL_RELATORIOS_ID não é um canal de texto.")
                message = None
                if mensagem_id:
                    try:
                        message = await channel.fetch_message(int(mensagem_id))
                    except (discord.NotFound, ValueError):
                        message = None
                content = self.conteudo()
                if message is None:
                    message = await channel.send(content, view=view_factory())
                else:
                    await message.edit(content=content, view=view_factory())
                configs.set_value(CHAVE_CANAL, str(channel.id), "Canal da mensagem fixa do painel.")
                configs.set_value(CHAVE_MENSAGEM, str(message.id), "Mensagem fixa do painel.")
                session.commit()
                return message
