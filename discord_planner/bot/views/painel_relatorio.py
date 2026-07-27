from __future__ import annotations

from typing import Any

import discord

from bot.services.painel_relatorio_service import PainelRelatorioService
from bot.services.permissao_service import AcaoPermissao, PermissaoService


class PainelRelatorioView(discord.ui.View):
    def __init__(self, bot: discord.Client) -> None:
        super().__init__(timeout=None)
        self.bot = bot

    async def _permitir(self, interaction: discord.Interaction, acao: AcaoPermissao) -> bool:
        service = PermissaoService()
        if await service.usuario_pode_interaction(interaction, acao):
            return True
        await interaction.response.send_message(service.mensagem_negada(acao), ephemeral=True)
        return False

    @discord.ui.button(
        label="Atender processos", style=discord.ButtonStyle.primary, custom_id="painel:atender"
    )
    async def atender(
        self, interaction: discord.Interaction, _button: discord.ui.Button[Any]
    ) -> None:
        if not await self._permitir(interaction, AcaoPermissao.CONSULTAR):
            return
        from bot.views.selecao_processos import SelecaoProcessosView

        view = SelecaoProcessosView(self.bot, interaction.user.id)
        await interaction.response.send_message(
            content="Selecione um processo para atendimento.", view=view, ephemeral=True
        )

    @discord.ui.button(
        label="Atualizar painel", style=discord.ButtonStyle.secondary, custom_id="painel:atualizar"
    )
    async def atualizar(
        self, interaction: discord.Interaction, _button: discord.ui.Button[Any]
    ) -> None:
        if not await self._permitir(interaction, AcaoPermissao.ADMINISTRAR):
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        await PainelRelatorioService().atualizar(self.bot, lambda: PainelRelatorioView(self.bot))
        await interaction.followup.send("✅ Painel atualizado.", ephemeral=True)

    @discord.ui.button(
        label="Selecionar processo",
        style=discord.ButtonStyle.secondary,
        custom_id="painel:selecionar",
    )
    async def selecionar(
        self, interaction: discord.Interaction, _button: discord.ui.Button[Any]
    ) -> None:
        if not await self._permitir(interaction, AcaoPermissao.CONSULTAR):
            return
        from bot.views.selecao_processos import SelecaoProcessosView

        view = SelecaoProcessosView(self.bot, interaction.user.id)
        await interaction.response.send_message(
            content="Selecione um processo.", view=view, ephemeral=True
        )

    @discord.ui.button(
        label="Ver críticos", style=discord.ButtonStyle.danger, custom_id="painel:criticos"
    )
    async def criticos(
        self, interaction: discord.Interaction, _button: discord.ui.Button[Any]
    ) -> None:
        if not await self._permitir(interaction, AcaoPermissao.CONSULTAR):
            return
        from bot.views.atendimento_processos import AtendimentoProcessosView

        view = AtendimentoProcessosView(self.bot, interaction.user.id, somente_criticos=True)
        await interaction.response.send_message(content=view.texto(), view=view, ephemeral=True)
