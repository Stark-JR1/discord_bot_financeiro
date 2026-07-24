from __future__ import annotations

import discord

from bot.database import SessionLocal
from bot.services.processo_service import ProcessoService, RegraNegocioError, UsuarioOperacao
from bot.services.painel_relatorio_service import atualizar_painel_seguro


class CancelarProcessoModal(discord.ui.Modal, title="Cancelar processo"):
    motivo: discord.ui.TextInput = discord.ui.TextInput(
        label="Motivo do cancelamento", min_length=3, style=discord.TextStyle.paragraph
    )

    def __init__(self, referencia: str, usuario: UsuarioOperacao, bot: discord.Client) -> None:
        super().__init__()
        self.referencia, self.usuario, self.bot = referencia, usuario, bot

    async def on_submit(self, interaction: discord.Interaction) -> None:
        try:
            with SessionLocal() as session:
                ProcessoService(session).cancelar(
                    referencia=self.referencia, motivo=str(self.motivo), usuario=self.usuario
                )
            await atualizar_painel_seguro(self.bot)
            await interaction.response.send_message("✅ Processo cancelado.", ephemeral=True)
        except RegraNegocioError as exc:
            await interaction.response.send_message(f"❌ {exc}", ephemeral=True)
