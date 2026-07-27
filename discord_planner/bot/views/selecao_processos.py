from __future__ import annotations

from typing import Any

import discord

from bot.database import SessionLocal
from bot.services.relatorio_service import RelatorioService
from bot.utils.embeds import criar_embed_processo
from bot.views.processo_detalhe import ProcessoDetalheView


class ProcessosSelect(discord.ui.Select[Any]):
    def __init__(self, owner: SelecaoProcessosView, options: list[discord.SelectOption]) -> None:
        super().__init__(
            placeholder="Selecione um processo", options=options, custom_id="selecao:processo"
        )
        self.owner = owner

    async def callback(self, interaction: discord.Interaction) -> None:
        with SessionLocal() as session:
            processo = RelatorioService(session).processos.get_by_codigo(self.values[0])
        if processo is None:
            await interaction.response.edit_message(content="Processo não encontrado.", view=None)
            return
        await interaction.response.edit_message(
            content=None,
            embed=criar_embed_processo(processo),
            view=ProcessoDetalheView(
                processo.id,
                self.owner.usuario_id,
                self.owner.bot,
                status_esperado=processo.status,
                updated_at_esperado=processo.updated_at,
            ),
        )


class SelecaoProcessosView(discord.ui.View):
    """Seleção paginada; cada página respeita o limite Discord de 25 opções."""

    def __init__(self, bot: discord.Client, usuario_id: int, pagina: int = 0) -> None:
        super().__init__(timeout=300)
        self.bot = bot
        self.usuario_id = usuario_id
        self.pagina = pagina
        with SessionLocal() as session:
            self.codigos = [
                p.codigo_processo for p in RelatorioService(session).gerar_resumo().processos
            ]
        self._adicionar_select()
        self.anterior.disabled = pagina <= 0
        self.proximo.disabled = (pagina + 1) * 25 >= len(self.codigos)

    def _adicionar_select(self) -> None:
        inicio = self.pagina * 25
        options: list[discord.SelectOption] = []
        with SessionLocal() as session:
            service = RelatorioService(session)
            for codigo in self.codigos[inicio : inicio + 25]:
                processo = service.processos.get_by_codigo(codigo)
                if processo:
                    options.append(
                        discord.SelectOption(
                            label=f"{processo.codigo_processo} | RC {processo.numero_rc}"[:100],
                            value=processo.codigo_processo,
                            description=(
                                f"{processo.fornecedor} | {processo.status.descricao} | "
                                f"{service.dias_parado(processo)} dias"
                            )[:100],
                        )
                    )
        if options:
            self.add_item(ProcessosSelect(self, options))

    async def _trocar_pagina(self, interaction: discord.Interaction, delta: int) -> None:
        if interaction.user.id != self.usuario_id:
            await interaction.response.send_message(
                "Somente quem abriu a seleção pode usá-la.", ephemeral=True
            )
            return
        view = SelecaoProcessosView(self.bot, self.usuario_id, self.pagina + delta)
        await interaction.response.edit_message(
            content=f"Selecione um processo — página {view.pagina + 1}.", view=view
        )

    @discord.ui.button(
        label="Página anterior",
        style=discord.ButtonStyle.secondary,
        custom_id="selecao:anterior",
        row=1,
    )
    async def anterior(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        await self._trocar_pagina(interaction, -1)

    @discord.ui.button(
        label="Próxima página",
        style=discord.ButtonStyle.secondary,
        custom_id="selecao:proximo",
        row=1,
    )
    async def proximo(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        await self._trocar_pagina(interaction, 1)
