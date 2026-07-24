from __future__ import annotations

import logging
from typing import Any

import discord
from discord import app_commands

from bot.services.processo_service import RegraNegocioError
from bot.utils.correlation import new_correlation_id

logger = logging.getLogger(__name__)


async def handle_app_command_error(
    interaction: discord.Interaction,
    error: app_commands.AppCommandError,
) -> None:
    correlation_id = new_correlation_id()
    original: Exception = getattr(error, "original", error)

    if isinstance(original, RegraNegocioError):
        message = f"❌ {original}"
        logger.warning(
            "Regra de negócio rejeitou comando=%s usuario=%s motivo=%s",
            getattr(interaction.command, "qualified_name", "desconhecido"),
            interaction.user.id,
            original,
        )
    elif isinstance(error, app_commands.MissingPermissions):
        message = "❌ Você não possui as permissões necessárias para esta ação."
        logger.warning(
            "Permissão Discord negada comando=%s usuario=%s",
            getattr(interaction.command, "qualified_name", "desconhecido"),
            interaction.user.id,
        )
    elif isinstance(error, app_commands.CommandOnCooldown):
        message = f"⏳ Aguarde {error.retry_after:.1f}s antes de tentar novamente."
    else:
        message = (
            "❌ Ocorreu um erro inesperado. "
            f"Código para suporte: `{correlation_id}`."
        )
        logger.exception(
            "Erro não tratado em comando=%s usuario=%s",
            getattr(interaction.command, "qualified_name", "desconhecido"),
            interaction.user.id,
            exc_info=original,
        )

    try:
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)
    except discord.HTTPException:
        logger.exception("Falha ao enviar mensagem de erro ao Discord.")
