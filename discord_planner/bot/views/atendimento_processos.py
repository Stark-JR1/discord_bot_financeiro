from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import discord

from bot.database import SessionLocal
from bot.models.processo import Processo
from bot.services.permissao_service import AcaoPermissao, PermissaoService
from bot.services.processo_service import ProcessoService, RegraNegocioError, UsuarioOperacao
from bot.services.relatorio_service import RelatorioService
from bot.services.painel_relatorio_service import atualizar_painel_seguro
from bot.utils.enums import StatusProcesso
from bot.utils.moeda import formatar_brl


@dataclass(frozen=True, slots=True)
class ReferenciaFila:
    codigo: str
    status: StatusProcesso
    updated_at: object


def usuario_da_interacao(interaction: discord.Interaction) -> UsuarioOperacao:
    return UsuarioOperacao(str(interaction.user.id), interaction.user.display_name)


class RegistrarPCModal(discord.ui.Modal, title="Registrar PC"):
    numero_pc: discord.ui.TextInput[Any] = discord.ui.TextInput(label="Número da PC", max_length=50)

    def __init__(self, view: AtendimentoProcessosView) -> None:
        super().__init__()
        self.view = view

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.view.executar_registro_pc(interaction, str(self.numero_pc))


class AtendimentoProcessosView(discord.ui.View):
    """Fila efêmera que conserva IDs e snapshots, nunca modelos ORM."""

    def __init__(
        self,
        bot: discord.Client,
        usuario_id: int,
        *,
        codigos: list[str] | None = None,
        somente_criticos: bool = False,
    ) -> None:
        super().__init__(timeout=300)
        self.bot = bot
        self.usuario_id = usuario_id
        self.somente_criticos = somente_criticos
        self.index = 0
        self.referencias = self._montar_referencias(codigos)
        self._sincronizar_botoes()

    def _montar_referencias(self, codigos: list[str] | None) -> list[ReferenciaFila]:
        with SessionLocal() as session:
            resumo = RelatorioService(session).gerar_resumo()
            processos = list(resumo.processos)
            if codigos is not None:
                permitidos = set(codigos)
                processos = [p for p in processos if p.codigo_processo in permitidos]
            if self.somente_criticos:
                from bot.services.alerta_service import AlertaService, NivelAlerta

                criticos = {
                    item.processo.codigo_processo
                    for item in AlertaService(session).localizar_pendentes()
                    if item.nivel == NivelAlerta.CRITICO
                }
                processos = [p for p in processos if p.codigo_processo in criticos]
            processos.sort(key=self._chave_ordenacao)
            return [ReferenciaFila(p.codigo_processo, p.status, p.updated_at) for p in processos]

    @staticmethod
    def _chave_ordenacao(processo: Any) -> tuple[int, int, object, str]:
        dias = RelatorioService.dias_parado(processo)
        return (
            0,
            -dias,
            processo.status_atualizado_em or processo.updated_at,
            processo.codigo_processo,
        )

    def _processo_atual(self):
        if not self.referencias:
            return None
        with SessionLocal() as session:
            try:
                return ProcessoService(session).obter(self.referencias[self.index].codigo)
            except RegraNegocioError:
                return None

    def texto(self) -> str:
        processo = self._processo_atual()
        if processo is None:
            return "✅ Nenhum processo em aberto nesta fila."
        return (
            f"**PROCESSO {self.index + 1} DE {len(self.referencias)}**\n\n"
            f"Código: **{processo.codigo_processo}**\nRC: `{processo.numero_rc}`\n"
            f"PC: `{processo.numero_pc or 'Não informada'}`\n"
            f"Fornecedor: {processo.fornecedor}\nValor: {formatar_brl(processo.valor)}\n"
            f"Tipo: {processo.tipo_servico.descricao}\nStatus: {processo.status.descricao}\n"
            f"Parado há: {RelatorioService.dias_parado(processo)} dia(s)"
        )

    def _sincronizar_botoes(self) -> None:
        processo = self._processo_atual()
        status = processo.status if processo else None
        self.aprovar.disabled = status != StatusProcesso.AGUARDANDO_APROVACAO_RC
        self.registrar.disabled = status != StatusProcesso.AGUARDANDO_GERACAO_PC
        self.concluir.disabled = status != StatusProcesso.PC_REGISTRADA
        self.editar.disabled = processo is None
        self.cancelar.disabled = processo is None
        self.anterior.disabled = self.index <= 0
        self.proximo.disabled = self.index >= len(self.referencias) - 1

    async def _permitir(self, interaction: discord.Interaction, acao: AcaoPermissao) -> bool:
        if interaction.user.id != self.usuario_id:
            await interaction.response.send_message(
                "Somente quem abriu a fila pode usá-la.", ephemeral=True
            )
            return False
        permissoes = PermissaoService()
        if await permissoes.usuario_pode_interaction(interaction, acao):
            return True
        await interaction.response.send_message(permissoes.mensagem_negada(acao), ephemeral=True)
        return False

    async def _recarregar(
        self, interaction: discord.Interaction, mensagem: str | None = None
    ) -> None:
        codigos = [referencia.codigo for referencia in self.referencias]
        self.referencias = self._montar_referencias(codigos)
        self.index = min(self.index, max(0, len(self.referencias) - 1))
        self._sincronizar_botoes()
        content = self.texto() if mensagem is None else f"{mensagem}\n\n{self.texto()}"
        if interaction.response.is_done():
            await interaction.edit_original_response(content=content, view=self)
        else:
            await interaction.response.edit_message(content=content, view=self)

    def _validar_snapshot(self) -> tuple[Processo | None, str | None]:
        processo = self._processo_atual()
        if processo is None or not self.referencias:
            return None, "O processo não está mais disponível."
        referencia = self.referencias[self.index]
        if processo.status != referencia.status or processo.updated_at != referencia.updated_at:
            return (
                None,
                "Este processo foi alterado por outro usuário. "
                "Os dados foram atualizados antes de continuar.",
            )
        return processo, None

    async def executar_registro_pc(self, interaction: discord.Interaction, numero_pc: str) -> None:
        if not await self._permitir(interaction, AcaoPermissao.REGISTRAR_PC):
            return
        processo, erro = self._validar_snapshot()
        if erro:
            await self._recarregar(interaction, erro)
            return
        if processo is None:
            return
        try:
            with SessionLocal() as session:
                ProcessoService(session).registrar_pc(
                    referencia=processo.codigo_processo,
                    numero_pc=numero_pc,
                    usuario=usuario_da_interacao(interaction),
                )
            await atualizar_painel_seguro(self.bot)
            await self._recarregar(interaction)
        except RegraNegocioError as exc:
            await interaction.response.send_message(f"❌ {exc}", ephemeral=True)

    @discord.ui.button(
        label="Anterior",
        style=discord.ButtonStyle.secondary,
        custom_id="atendimento:anterior",
        row=2,
    )
    async def anterior(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if await self._permitir(interaction, AcaoPermissao.CONSULTAR):
            self.index -= 1
            await self._recarregar(interaction)

    @discord.ui.button(
        label="Próximo", style=discord.ButtonStyle.secondary, custom_id="atendimento:proximo", row=2
    )
    async def proximo(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if await self._permitir(interaction, AcaoPermissao.CONSULTAR):
            self.index += 1
            await self._recarregar(interaction)

    @discord.ui.button(
        label="Aprovar RC", style=discord.ButtonStyle.success, custom_id="atendimento:aprovar"
    )
    async def aprovar(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if not await self._permitir(interaction, AcaoPermissao.APROVAR_RC):
            return
        processo, erro = self._validar_snapshot()
        if erro:
            await self._recarregar(interaction, erro)
            return
        if processo is None:
            return
        try:
            with SessionLocal() as session:
                ProcessoService(session).aprovar_rc(
                    referencia=processo.codigo_processo, usuario=usuario_da_interacao(interaction)
                )
            await atualizar_painel_seguro(self.bot)
            await self._recarregar(interaction)
        except RegraNegocioError as exc:
            await interaction.response.send_message(f"❌ {exc}", ephemeral=True)

    @discord.ui.button(
        label="Registrar PC", style=discord.ButtonStyle.primary, custom_id="atendimento:registrar"
    )
    async def registrar(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if await self._permitir(interaction, AcaoPermissao.REGISTRAR_PC):
            await interaction.response.send_modal(RegistrarPCModal(self))

    @discord.ui.button(
        label="Concluir", style=discord.ButtonStyle.success, custom_id="atendimento:concluir"
    )
    async def concluir(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if not await self._permitir(interaction, AcaoPermissao.CONCLUIR):
            return
        processo, erro = self._validar_snapshot()
        if erro:
            await self._recarregar(interaction, erro)
            return
        if processo is None:
            return
        try:
            with SessionLocal() as session:
                ProcessoService(session).concluir(
                    referencia=processo.codigo_processo, usuario=usuario_da_interacao(interaction)
                )
            await atualizar_painel_seguro(self.bot)
            await self._recarregar(interaction)
        except RegraNegocioError as exc:
            await interaction.response.send_message(f"❌ {exc}", ephemeral=True)

    @discord.ui.button(
        label="Editar", style=discord.ButtonStyle.secondary, custom_id="atendimento:editar", row=1
    )
    async def editar(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if not await self._permitir(interaction, AcaoPermissao.EDITAR):
            return
        processo, erro = self._validar_snapshot()
        if erro:
            await self._recarregar(interaction, erro)
            return
        if processo is None:
            return
        from bot.modals.editar_processo import EditarProcessoModal

        await interaction.response.send_modal(
            EditarProcessoModal(
                processo.codigo_processo, usuario_da_interacao(interaction), self.bot
            )
        )

    @discord.ui.button(
        label="Cancelar", style=discord.ButtonStyle.danger, custom_id="atendimento:cancelar", row=1
    )
    async def cancelar(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if not await self._permitir(interaction, AcaoPermissao.CANCELAR):
            return
        processo, erro = self._validar_snapshot()
        if erro:
            await self._recarregar(interaction, erro)
            return
        if processo is None:
            return
        from bot.modals.cancelar_processo import CancelarProcessoModal

        await interaction.response.send_modal(
            CancelarProcessoModal(
                processo.codigo_processo, usuario_da_interacao(interaction), self.bot
            )
        )
