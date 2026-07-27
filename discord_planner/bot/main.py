from __future__ import annotations

import logging

from bot.config import ConfigurationError, Settings, get_settings
from bot.database import init_db
from bot.error_handler import handle_app_command_error
from bot.logging_config import configure_logging
from bot.tasks.cobrancas import CobrancasTask
from bot.tasks.relatorio_diario import RelatorioDiarioTask

logger = logging.getLogger(__name__)


async def validate_configured_roles(bot, settings: Settings) -> None:
    """Garante que os IDs de cargo pertencem ao servidor configurado."""
    if not settings.guild_id:
        return

    configured_roles = {
        "CARGO_ADMIN_ID": settings.cargo_admin_id,
        "CARGO_OPERADOR_ID": settings.cargo_operador_id,
        "CARGO_CONSULTA_ID": settings.cargo_consulta_id,
    }
    configured_roles = {name: role_id for name, role_id in configured_roles.items() if role_id}
    if not configured_roles:
        return

    guild = await bot.fetch_guild(settings.guild_id)
    role_ids = {role.id for role in await guild.fetch_roles()}
    invalid = {
        name: role_id for name, role_id in configured_roles.items() if role_id not in role_ids
    }
    if invalid:
        details = ", ".join(f"{name}={role_id}" for name, role_id in invalid.items())
        raise ConfigurationError(
            "Cargo(s) configurado(s) não pertencem ao GUILD_ID "
            f"{settings.guild_id}: {details}. Copie o ID do cargo neste servidor."
        )


def create_bot():
    try:
        import discord
        from discord.ext import commands
    except ImportError as exc:
        raise RuntimeError(
            "discord.py não está instalado. Execute: pip install -r requirements.txt"
        ) from exc

    settings = get_settings(require_token=True)
    intents = discord.Intents.default()
    intents.message_content = settings.enable_message_content

    class PlannerBot(commands.Bot):
        relatorio_diario_task: RelatorioDiarioTask | None = None
        cobrancas_task: CobrancasTask | None = None

        async def setup_hook(self) -> None:
            await self.load_extension("bot.cogs.processos")
            await self.load_extension("bot.cogs.relatorios")
            await self.load_extension("bot.cogs.administracao")

            self.tree.error(handle_app_command_error)
            self.relatorio_diario_task = RelatorioDiarioTask(self)
            self.cobrancas_task = CobrancasTask(self)

            await validate_configured_roles(self, settings)
            from bot.views.painel_relatorio import PainelRelatorioView

            self.add_view(PainelRelatorioView(self))

            if settings.guild_id:
                guild = discord.Object(id=settings.guild_id)
                self.tree.copy_global_to(guild=guild)
                synced = await self.tree.sync(guild=guild)
                logger.info(
                    "Comandos sincronizados no servidor de teste: %s",
                    len(synced),
                )
            else:
                synced = await self.tree.sync()
                logger.info("Comandos globais sincronizados: %s", len(synced))

        async def close(self) -> None:
            if self.relatorio_diario_task:
                self.relatorio_diario_task.cog_unload()
            if self.cobrancas_task:
                self.cobrancas_task.cog_unload()
            await super().close()
            logger.info("Bot encerrado com segurança.")

    bot = PlannerBot(command_prefix="!", intents=intents)

    @bot.event
    async def on_ready() -> None:
        logger.info(
            "Bot conectado como %s em %s servidor(es).",
            bot.user,
            len(bot.guilds),
        )

    @bot.event
    async def on_disconnect() -> None:
        logger.warning("Bot desconectado do Discord.")

    @bot.event
    async def on_resumed() -> None:
        logger.info("Conexão com o Discord retomada.")

    @bot.tree.command(name="ping", description="Verifica se o bot está online.")
    async def ping(interaction: discord.Interaction) -> None:
        latency_ms = round(bot.latency * 1000)
        await interaction.response.send_message(
            f"Pong 🟢 `{latency_ms} ms`",
            ephemeral=True,
        )

    return bot


def run() -> None:
    configure_logging()
    init_db()
    settings = get_settings(require_token=True)
    bot = create_bot()
    logger.info(
        "Discord Planner RC/PC | Python=OK | Banco=OK | Discord=OK | "
        "Slash Commands=OK | Voice=Não utilizado | OCR=Desativado | "
        "Message Intent=%s",
        "OK" if settings.enable_message_content else "Desativado",
    )
    bot.run(settings.discord_token, log_handler=None)
