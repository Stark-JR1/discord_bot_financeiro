from __future__ import annotations

from typing import Any

import discord

from bot.database import SessionLocal
from bot.services.painel_relatorio_service import atualizar_painel_seguro
from bot.services.permissao_service import AcaoPermissao, PermissaoService
from bot.services.processo_service import ProcessoService, RegraNegocioError, UsuarioOperacao
from bot.utils.embeds import historico_para_embed, processo_para_embed
from bot.utils.enums import StatusProcesso


class ProcessoDetalheView(discord.ui.View):
    def __init__(self, processo_id: int, usuario_id: int, bot: discord.Client) -> None:
        super().__init__(timeout=600)
        self.processo_id, self.usuario_id, self.bot = processo_id, usuario_id, bot
        with SessionLocal() as session:
            processo = ProcessoService(session).processos.get_by_id(processo_id)
        status = processo.status if processo else None
        self.aprovar.disabled = status != StatusProcesso.AGUARDANDO_APROVACAO_RC
        self.registrar.disabled = status != StatusProcesso.AGUARDANDO_GERACAO_PC
        self.concluir.disabled = status != StatusProcesso.PC_REGISTRADA

    async def _permitir(self, interaction: discord.Interaction, acao: AcaoPermissao) -> bool:
        if interaction.user.id != self.usuario_id:
            await interaction.response.send_message("Você não possui permissão para executar esta ação.", ephemeral=True); return False
        if await PermissaoService().usuario_pode_interaction(interaction, acao): return True
        await interaction.response.send_message("Você não possui permissão para executar esta ação.", ephemeral=True); return False

    def _usuario(self, interaction: discord.Interaction) -> UsuarioOperacao:
        return UsuarioOperacao(str(interaction.user.id), interaction.user.display_name)

    async def _atualizar(self, interaction: discord.Interaction) -> None:
        with SessionLocal() as session:
            processo = ProcessoService(session).processos.get_by_id(self.processo_id)
        if processo is None:
            await interaction.response.edit_message(content="Processo não encontrado.", view=None); return
        novo = ProcessoDetalheView(self.processo_id, self.usuario_id, self.bot)
        await interaction.response.edit_message(embed=processo_para_embed(processo), view=novo)

    @discord.ui.button(label="Aprovar RC", style=discord.ButtonStyle.success, custom_id="detalhe:aprovar")
    async def aprovar(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if not await self._permitir(interaction, AcaoPermissao.APROVAR_RC): return
        try:
            with SessionLocal() as session: ProcessoService(session).aprovar_rc(referencia=ProcessoService(session).processos.get_by_id(self.processo_id).codigo_processo, usuario=self._usuario(interaction))
            await atualizar_painel_seguro(self.bot); await self._atualizar(interaction)
        except RegraNegocioError as exc: await interaction.response.send_message(f"❌ {exc}", ephemeral=True)

    @discord.ui.button(label="Registrar PC", style=discord.ButtonStyle.primary, custom_id="detalhe:registrar")
    async def registrar(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if await self._permitir(interaction, AcaoPermissao.REGISTRAR_PC): await interaction.response.send_message("Use a fila para informar o número da PC.", ephemeral=True)

    @discord.ui.button(label="Concluir processo", style=discord.ButtonStyle.success, custom_id="detalhe:concluir")
    async def concluir(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if not await self._permitir(interaction, AcaoPermissao.CONCLUIR): return
        try:
            with SessionLocal() as session: ProcessoService(session).concluir(referencia=ProcessoService(session).processos.get_by_id(self.processo_id).codigo_processo, usuario=self._usuario(interaction))
            await atualizar_painel_seguro(self.bot); await self._atualizar(interaction)
        except RegraNegocioError as exc: await interaction.response.send_message(f"❌ {exc}", ephemeral=True)

    @discord.ui.button(label="Histórico", style=discord.ButtonStyle.secondary, custom_id="detalhe:historico")
    async def historico(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if not await self._permitir(interaction, AcaoPermissao.CONSULTAR): return
        with SessionLocal() as session:
            processo, itens = ProcessoService(session).historico(ProcessoService(session).processos.get_by_id(self.processo_id).codigo_processo)
        await interaction.response.send_message(embed=historico_para_embed(processo, itens), ephemeral=True)

    @discord.ui.button(label="Fechar", style=discord.ButtonStyle.secondary, custom_id="detalhe:fechar")
    async def fechar(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        for item in self.children:
            if isinstance(item, discord.ui.Button): item.disabled = True
        await interaction.response.edit_message(view=self)
