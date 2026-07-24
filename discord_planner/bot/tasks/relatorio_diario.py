from __future__ import annotations

from datetime import datetime
import logging

import discord
from discord.ext import tasks

from bot.config import get_settings
from bot.database import SessionLocal
from bot.repositories.configuracao_repository import ConfiguracaoRepository
from bot.services.relatorio_service import RelatorioService
from bot.utils.correlation import new_correlation_id

logger = logging.getLogger(__name__)
CHAVE_ULTIMO_RELATORIO = "ultimo_relatorio_diario"


class RelatorioDiarioTask:
    def __init__(self, bot) -> None:
        self.bot = bot
        self.settings = get_settings()
        self.enviar.start()

    def cog_unload(self) -> None:
        if self.enviar.is_running():
            self.enviar.cancel()

    @tasks.loop(minutes=1, reconnect=True)
    async def enviar(self) -> None:
        new_correlation_id()
        agora = datetime.now(self.settings.timezone)
        if (
            agora.hour != self.settings.relatorio_hora
            or agora.minute != self.settings.relatorio_minuto
        ):
            return
        if not self.settings.canal_relatorios_id:
            return

        hoje = agora.date().isoformat()
        try:
            with SessionLocal() as session:
                configs = ConfiguracaoRepository(session)
                if configs.get_value(CHAVE_ULTIMO_RELATORIO) == hoje:
                    return

                canal = self.bot.get_channel(self.settings.canal_relatorios_id)
                if canal is None:
                    logger.error(
                        "Canal de relatórios não encontrado: %s",
                        self.settings.canal_relatorios_id,
                    )
                    return

                blocos = RelatorioService(session).gerar_blocos_texto()
                for bloco in blocos:
                    await canal.send(bloco)

                configs.set_value(
                    CHAVE_ULTIMO_RELATORIO,
                    hoje,
                    "Data do último relatório diário enviado.",
                )
                session.commit()
                logger.info("Relatório diário enviado.")
        except discord.HTTPException:
            logger.exception("Falha do Discord durante envio do relatório diário.")
        except Exception:
            logger.exception("Falha inesperada na rotina de relatório diário.")

    @enviar.before_loop
    async def before_enviar(self) -> None:
        await self.bot.wait_until_ready()

    @enviar.error
    async def erro_enviar(self, error: Exception) -> None:
        logger.exception("Loop de relatório diário falhou.", exc_info=error)
