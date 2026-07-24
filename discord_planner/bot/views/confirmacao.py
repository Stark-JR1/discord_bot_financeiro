from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

import discord

CallbackConfirmacao = Callable[[discord.Interaction], Awaitable[None]]


class ConfirmacaoView(discord.ui.View):
    """Confirma uma ação crítica e impede uso por outro usuário."""

    def __init__(
        self,
        *,
        usuario_id: int,
        ao_confirmar: CallbackConfirmacao,
        timeout: float = 60,
    ) -> None:
        super().__init__(timeout=timeout)
        self.usuario_id = usuario_id
        self.ao_confirmar = ao_confirmar
        self.confirmado: bool | None = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.usuario_id:
            await interaction.response.send_message(
                "Somente quem iniciou a operação pode confirmar.",
                ephemeral=True,
            )
            return False
        return True

    @discord.ui.button(label="Confirmar", style=discord.ButtonStyle.danger, emoji="✅")
    async def confirmar(
        self,
        interaction: discord.Interaction,
        _button: discord.ui.Button[Any],
    ) -> None:
        self.confirmado = True
        for item in self.children:
            if isinstance(item, discord.ui.Button):
                item.disabled = True
        await self.ao_confirmar(interaction)
        self.stop()

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary, emoji="✖️")
    async def cancelar(
        self,
        interaction: discord.Interaction,
        _button: discord.ui.Button[Any],
    ) -> None:
        self.confirmado = False
        for item in self.children:
            if isinstance(item, discord.ui.Button):
                item.disabled = True
        await interaction.response.edit_message(
            content="Operação cancelada.",
            view=self,
        )
        self.stop()
