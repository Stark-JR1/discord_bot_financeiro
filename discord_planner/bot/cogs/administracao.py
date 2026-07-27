from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from bot.services.permissao_service import AcaoPermissao, PermissaoService


class AdministracaoCog(commands.Cog):
    administracao = app_commands.Group(
        name="administracao",
        description="Comandos administrativos do bot.",
    )

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @administracao.command(
        name="meu-perfil",
        description="Mostra o perfil de acesso reconhecido pelo bot.",
    )
    async def meu_perfil(self, interaction: discord.Interaction) -> None:
        perfil = await PermissaoService().perfil_interaction(interaction)
        await interaction.response.send_message(
            f"Seu perfil no planner é: **{perfil}**.",
            ephemeral=True,
        )

    @administracao.command(
        name="status",
        description="Mostra o estado das configurações principais.",
    )
    async def status(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        permissoes = PermissaoService()
        if not await permissoes.usuario_pode_interaction(
            interaction,
            AcaoPermissao.ADMINISTRAR,
        ):
            await interaction.edit_original_response(
                content=permissoes.mensagem_negada(AcaoPermissao.ADMINISTRAR),
            )
            return

        settings = permissoes.settings
        linhas = [
            "🛠️ **STATUS DA CONFIGURAÇÃO**",
            f"Servidor de teste: {'configurado' if settings.guild_id else 'não configurado'}",
            "Canal de relatórios: "
            f"{'configurado' if settings.canal_relatorios_id else 'não configurado'}",
            "Canal de alertas: "
            f"{'configurado' if settings.canal_alertas_id else 'não configurado'}",
            "Cargo administrador: "
            f"{'configurado' if settings.cargo_admin_id else 'não configurado'}",
            f"Cargo operador: {'configurado' if settings.cargo_operador_id else 'não configurado'}",
            f"Cargo consulta: {'configurado' if settings.cargo_consulta_id else 'não configurado'}",
        ]
        await interaction.edit_original_response(content="\n".join(linhas))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AdministracaoCog(bot))
