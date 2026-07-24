from __future__ import annotations

import discord

from bot.database import SessionLocal
from bot.services.processo_service import ProcessoService, RegraNegocioError, UsuarioOperacao
from bot.services.painel_relatorio_service import atualizar_painel_seguro


class EditarProcessoModal(discord.ui.Modal, title="Editar processo"):
    fornecedor: discord.ui.TextInput = discord.ui.TextInput(
        label="Fornecedor", required=False, max_length=200
    )
    valor: discord.ui.TextInput = discord.ui.TextInput(label="Valor", required=False, max_length=30)
    observacao: discord.ui.TextInput = discord.ui.TextInput(
        label="Observação", required=False, style=discord.TextStyle.paragraph
    )

    def __init__(self, referencia: str, usuario: UsuarioOperacao, bot: discord.Client) -> None:
        super().__init__()
        self.referencia, self.usuario, self.bot = referencia, usuario, bot

    async def on_submit(self, interaction: discord.Interaction) -> None:
        try:
            with SessionLocal() as session:
                ProcessoService(session).editar(
                    referencia=self.referencia,
                    usuario=self.usuario,
                    fornecedor=str(self.fornecedor) or None,
                    valor=str(self.valor) or None,
                    observacao=str(self.observacao) or None,
                )
            await atualizar_painel_seguro(self.bot)
            await interaction.response.send_message("✅ Processo atualizado.", ephemeral=True)
        except RegraNegocioError as exc:
            await interaction.response.send_message(f"❌ {exc}", ephemeral=True)
