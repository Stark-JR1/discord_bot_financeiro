from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from bot.database import SessionLocal
from bot.services.painel_relatorio_service import PainelRelatorioService
from bot.services.permissao_service import AcaoPermissao, PermissaoService
from bot.services.relatorio_service import RelatorioService
from bot.views.painel_relatorio import PainelRelatorioView


class RelatoriosCog(commands.Cog):
    processo_relatorio = app_commands.Group(
        name="relatorio",
        description="Relatórios de processos RC/PC.",
    )

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @processo_relatorio.command(
        name="processos",
        description="Gera o relatório manual de processos em aberto.",
    )
    async def processos(self, interaction: discord.Interaction) -> None:
        permissoes = PermissaoService()
        if not await permissoes.usuario_pode_interaction(
            interaction,
            AcaoPermissao.RELATORIO,
        ):
            await interaction.response.send_message(
                permissoes.mensagem_negada(AcaoPermissao.RELATORIO),
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        with SessionLocal() as session:
            blocos = RelatorioService(session).gerar_blocos_texto()

        primeiro, *restantes = blocos
        await interaction.followup.send(primeiro, ephemeral=True)
        for bloco in restantes:
            await interaction.followup.send(bloco, ephemeral=True)

    @processo_relatorio.command(
        name="painel", description="Cria ou atualiza o painel fixo de processos."
    )
    async def painel(self, interaction: discord.Interaction) -> None:
        permissoes = PermissaoService()
        if not await permissoes.usuario_pode_interaction(interaction, AcaoPermissao.RELATORIO):
            await interaction.response.send_message(
                permissoes.mensagem_negada(AcaoPermissao.RELATORIO), ephemeral=True
            )
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        await PainelRelatorioService().atualizar(self.bot, lambda: PainelRelatorioView(self.bot))
        await interaction.followup.send("✅ Painel criado ou atualizado.", ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(RelatoriosCog(bot))
