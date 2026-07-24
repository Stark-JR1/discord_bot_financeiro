from __future__ import annotations

import logging

import discord
from discord.ext import tasks

from bot.config import get_settings
from bot.database import SessionLocal
from bot.services.alerta_service import AlertaService
from bot.utils.correlation import new_correlation_id

logger = logging.getLogger(__name__)


class CobrancasTask:
    def __init__(self, bot) -> None:
        self.bot = bot
        self.settings = get_settings()
        self.executar.start()

    def cog_unload(self) -> None:
        if self.executar.is_running():
            self.executar.cancel()

    @tasks.loop(hours=1, reconnect=True)
    async def executar(self) -> None:
        new_correlation_id()
        if not self.settings.canal_alertas_id:
            return

        canal = self.bot.get_channel(self.settings.canal_alertas_id)
        if canal is None:
            logger.error(
                "Canal de alertas não encontrado: %s",
                self.settings.canal_alertas_id,
            )
            return

        try:
            with SessionLocal() as session:
                service = AlertaService(session, self.settings)
                itens = service.localizar_pendentes()
                for item in itens:
                    await canal.send(service.gerar_mensagem(item))
                    service.registrar_envio(item)

            if itens:
                logger.info("%s cobrança(s) automática(s) enviada(s).", len(itens))
        except discord.HTTPException:
            logger.exception("Falha do Discord durante envio de cobranças.")
        except Exception:
            logger.exception("Falha inesperada na rotina de cobranças.")

    @executar.before_loop
    async def before_executar(self) -> None:
        await self.bot.wait_until_ready()

    @executar.error
    async def erro_executar(self, error: Exception) -> None:
        logger.exception("Loop de cobranças falhou.", exc_info=error)
