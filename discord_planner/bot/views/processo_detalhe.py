from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

import discord

from bot.database import SessionLocal
from bot.services.painel_relatorio_service import atualizar_painel_seguro
from bot.services.permissao_service import AcaoPermissao, PermissaoService
from bot.services.processo_service import ProcessoService, RegraNegocioError, UsuarioOperacao
from bot.utils.embeds import criar_embed_processo, historico_para_embed
from bot.utils.enums import StatusProcesso, TipoServico
from bot.views.confirmacao import ConfirmacaoView


def _usuario(interaction: discord.Interaction) -> UsuarioOperacao:
    return UsuarioOperacao(str(interaction.user.id), interaction.user.display_name)


class RegistrarPCModal(discord.ui.Modal, title="Registrar PC"):
    numero_pc: discord.ui.TextInput[Any] = discord.ui.TextInput(label="Número da PC", max_length=50)
    observacao: discord.ui.TextInput[Any] = discord.ui.TextInput(
        label="Observação", required=False, style=discord.TextStyle.paragraph
    )

    def __init__(self, view: ProcessoDetalheView, message: discord.Message) -> None:
        super().__init__()
        self.view, self.message = view, message

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.view._executar_modal(
            interaction,
            self.message,
            "registrar",
            (str(self.numero_pc).strip(), str(self.observacao).strip() or None),
        )


class EditarProcessoModal(discord.ui.Modal, title="Editar processo"):
    fornecedor: discord.ui.TextInput[Any] = discord.ui.TextInput(label="Fornecedor", max_length=200)
    valor: discord.ui.TextInput[Any] = discord.ui.TextInput(label="Valor", max_length=30)
    tipo: discord.ui.TextInput[Any] = discord.ui.TextInput(label="Tipo", max_length=30)
    observacao: discord.ui.TextInput[Any] = discord.ui.TextInput(
        label="Observação", required=False, style=discord.TextStyle.paragraph
    )

    def __init__(self, view: ProcessoDetalheView, message: discord.Message, processo: Any) -> None:
        super().__init__()
        self.view, self.message = view, message
        self.fornecedor.default = processo.fornecedor
        self.valor.default = str(processo.valor)
        self.tipo.default = processo.tipo_servico.value
        self.observacao.default = processo.observacao or ""

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.view._executar_modal(
            interaction,
            self.message,
            "editar",
            (str(self.fornecedor), str(self.valor), str(self.tipo), str(self.observacao)),
        )


class CancelarProcessoModal(discord.ui.Modal, title="Cancelar processo"):
    motivo: discord.ui.TextInput[Any] = discord.ui.TextInput(
        label="Motivo do cancelamento", min_length=1, style=discord.TextStyle.paragraph
    )

    def __init__(self, view: ProcessoDetalheView, message: discord.Message) -> None:
        super().__init__()
        self.view, self.message = view, message

    async def on_submit(self, interaction: discord.Interaction) -> None:
        motivo = str(self.motivo).strip()
        if not motivo:
            await interaction.response.send_message(
                "❌ O motivo do cancelamento é obrigatório.", ephemeral=True
            )
            return
        await self.view._confirmar_modal(interaction, self.message, "cancelar", motivo)


@dataclass(frozen=True, slots=True)
class ProcessoSnapshot:
    id: int
    codigo: str
    status: StatusProcesso
    updated_at: datetime


class ProcessoDetalheView(discord.ui.View):
    """Interface efêmera; somente IDs e o snapshot são mantidos entre callbacks."""

    def __init__(
        self,
        processo_id: int,
        usuario_id: int,
        bot: discord.Client,
        *,
        status_esperado: StatusProcesso,
        updated_at_esperado: datetime,
    ) -> None:
        super().__init__(timeout=600)
        self.processo_id = processo_id
        self.usuario_id = usuario_id
        self.bot = bot
        self.status_esperado = status_esperado
        self.updated_at_esperado = updated_at_esperado
        self._montar_botoes()

    def _montar_botoes(self) -> None:
        status = self.status_esperado
        if status != StatusProcesso.AGUARDANDO_APROVACAO_RC:
            self.remove_item(self.aprovar)
        if status != StatusProcesso.AGUARDANDO_GERACAO_PC:
            self.remove_item(self.registrar)
        if status != StatusProcesso.PC_REGISTRADA:
            self.remove_item(self.concluir)
        if status in {StatusProcesso.CONCLUIDO, StatusProcesso.CANCELADO}:
            self.remove_item(self.editar)
            self.remove_item(self.cancelar)

    async def _permitir(self, interaction: discord.Interaction, acao: AcaoPermissao) -> bool:
        if interaction.user.id != self.usuario_id:
            await interaction.response.send_message(
                "Você não possui permissão para executar esta ação.", ephemeral=True
            )
            return False
        if await PermissaoService().usuario_pode_interaction(interaction, acao):
            return True
        await interaction.response.send_message(
            "Você não possui permissão para executar esta ação.", ephemeral=True
        )
        return False

    def _atual(self) -> ProcessoSnapshot | None:
        with SessionLocal() as session:
            processo = ProcessoService(session).processos.get_by_id(self.processo_id)
            if processo is None:
                return None
            return ProcessoSnapshot(
                id=processo.id,
                codigo=processo.codigo_processo,
                status=processo.status,
                updated_at=processo.updated_at,
            )

    def _conflito(self, processo: Any | None) -> bool:
        return processo is None or (
            processo.status != self.status_esperado
            or processo.updated_at != self.updated_at_esperado
        )

    @staticmethod
    def _nova_view(processo: Any, usuario_id: int, bot: discord.Client) -> ProcessoDetalheView:
        return ProcessoDetalheView(
            processo.id,
            usuario_id,
            bot,
            status_esperado=processo.status,
            updated_at_esperado=processo.updated_at,
        )

    async def _atualizar_mensagem(
        self, message: discord.Message, *, content: str | None = None
    ) -> None:
        with SessionLocal() as session:
            processo = ProcessoService(session).processos.get_by_id(self.processo_id)
            if processo is not None:
                embed = criar_embed_processo(processo)
                novo = self._nova_view(processo, self.usuario_id, self.bot)
            else:
                embed = novo = None
        if processo is None:
            await message.edit(content="Processo não encontrado.", embed=None, view=None)
            return
        await message.edit(
            content=content,
            embed=embed,
            view=novo,
        )

    async def _conflito_resposta(self, interaction: discord.Interaction) -> None:
        with SessionLocal() as session:
            processo = ProcessoService(session).processos.get_by_id(self.processo_id)
            if processo is not None:
                embed = criar_embed_processo(processo)
                novo = self._nova_view(processo, self.usuario_id, self.bot)
            else:
                embed = novo = None
        if processo is None:
            await interaction.response.edit_message(
                content="Processo não encontrado.", embed=None, view=None
            )
            return
        await interaction.response.edit_message(
            content=(
                "Este processo foi alterado por outro usuário. Os dados exibidos foram atualizados."
            ),
            embed=embed,
            view=novo,
        )

    async def _confirmar(self, interaction: discord.Interaction, acao: str) -> None:
        snapshot = self._atual()
        if self._conflito(snapshot):
            await self._conflito_resposta(interaction)
            return
        message = interaction.message
        if message is None:
            await interaction.response.send_message(
                "Não foi possível atualizar o card.", ephemeral=True
            )
            return

        async def executar(confirmacao: discord.Interaction) -> None:
            try:
                with SessionLocal() as session:
                    service = ProcessoService(session)
                    atual = service.processos.get_by_id(self.processo_id)
                    if self._conflito(atual):
                        raise RegraNegocioError("Este processo foi alterado por outro usuário.")
                    assert atual is not None
                    if acao == "aprovar":
                        service.aprovar_rc(
                            referencia=atual.codigo_processo, usuario=_usuario(confirmacao)
                        )
                    else:
                        service.concluir(
                            referencia=atual.codigo_processo, usuario=_usuario(confirmacao)
                        )
                await atualizar_painel_seguro(self.bot)
                await self._atualizar_mensagem(message)
                await confirmacao.response.edit_message(content="✅ Operação concluída.", view=None)
            except RegraNegocioError as exc:
                await confirmacao.response.edit_message(content=f"❌ {exc}", view=None)

        texto = (
            "Confirma a aprovação da RC?"
            if acao == "aprovar"
            else "Confirma a conclusão do processo?"
        )
        await interaction.response.send_message(
            texto,
            view=ConfirmacaoView(usuario_id=self.usuario_id, ao_confirmar=executar),
            ephemeral=True,
        )

    async def _confirmar_modal(
        self, interaction: discord.Interaction, message: discord.Message, acao: str, valor: str
    ) -> None:
        if not await self._permitir(interaction, AcaoPermissao.CANCELAR):
            return
        if self._conflito(self._atual()):
            await interaction.response.send_message(
                "Este processo foi alterado por outro usuário. Reabra o card.", ephemeral=True
            )
            await self._atualizar_mensagem(message)
            return

        async def executar(confirmacao: discord.Interaction) -> None:
            try:
                with SessionLocal() as session:
                    service = ProcessoService(session)
                    atual = service.processos.get_by_id(self.processo_id)
                    if self._conflito(atual):
                        raise RegraNegocioError("Este processo foi alterado por outro usuário.")
                    assert atual is not None
                    service.cancelar(
                        referencia=atual.codigo_processo,
                        motivo=valor,
                        usuario=_usuario(confirmacao),
                    )
                await atualizar_painel_seguro(self.bot)
                await self._atualizar_mensagem(message)
                await confirmacao.response.edit_message(content="✅ Processo cancelado.", view=None)
            except RegraNegocioError as exc:
                await confirmacao.response.edit_message(content=f"❌ {exc}", view=None)

        await interaction.response.send_message(
            f"Confirma o cancelamento?\nMotivo: {valor}",
            view=ConfirmacaoView(usuario_id=self.usuario_id, ao_confirmar=executar),
            ephemeral=True,
        )

    async def _executar_modal(
        self, interaction: discord.Interaction, message: discord.Message, acao: str, valor: Any
    ) -> None:
        permissao = AcaoPermissao.REGISTRAR_PC if acao == "registrar" else AcaoPermissao.EDITAR
        if not await self._permitir(interaction, permissao):
            return
        if self._conflito(self._atual()):
            await interaction.response.send_message(
                "Este processo foi alterado por outro usuário. Reabra o card.", ephemeral=True
            )
            await self._atualizar_mensagem(message)
            return
        try:
            with SessionLocal() as session:
                service = ProcessoService(session)
                atual = service.processos.get_by_id(self.processo_id)
                if self._conflito(atual):
                    raise RegraNegocioError("Este processo foi alterado por outro usuário.")
                assert atual is not None
                if acao == "registrar":
                    numero_pc, observacao = valor
                    service.registrar_pc(
                        referencia=atual.codigo_processo,
                        numero_pc=numero_pc,
                        usuario=_usuario(interaction),
                        observacao=observacao,
                    )
                else:
                    fornecedor, valor_monetario, tipo, observacao = valor
                    try:
                        tipo_servico = TipoServico(tipo.strip().upper())
                    except ValueError as exc:
                        raise RegraNegocioError("Tipo de serviço inválido.") from exc
                    service.editar(
                        referencia=atual.codigo_processo,
                        usuario=_usuario(interaction),
                        fornecedor=fornecedor,
                        valor=valor_monetario,
                        tipo_servico=tipo_servico,
                        observacao=observacao,
                    )
            await atualizar_painel_seguro(self.bot)
            await self._atualizar_mensagem(message)
            await interaction.response.send_message("✅ Processo atualizado.", ephemeral=True)
        except RegraNegocioError as exc:
            await interaction.response.send_message(f"❌ {exc}", ephemeral=True)

    @discord.ui.button(
        label="Aprovar RC", style=discord.ButtonStyle.success, custom_id="detalhe:aprovar"
    )
    async def aprovar(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if await self._permitir(interaction, AcaoPermissao.APROVAR_RC):
            await self._confirmar(interaction, "aprovar")

    @discord.ui.button(
        label="Registrar PC", style=discord.ButtonStyle.primary, custom_id="detalhe:registrar"
    )
    async def registrar(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if not await self._permitir(interaction, AcaoPermissao.REGISTRAR_PC):
            return
        snapshot = self._atual()
        if self._conflito(snapshot):
            await self._conflito_resposta(interaction)
            return
        if interaction.message is None:
            await interaction.response.send_message(
                "Não foi possível abrir o formulário.", ephemeral=True
            )
            return
        await interaction.response.send_modal(RegistrarPCModal(self, interaction.message))

    @discord.ui.button(
        label="Concluir processo", style=discord.ButtonStyle.success, custom_id="detalhe:concluir"
    )
    async def concluir(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if await self._permitir(interaction, AcaoPermissao.CONCLUIR):
            await self._confirmar(interaction, "concluir")

    @discord.ui.button(
        label="Editar", style=discord.ButtonStyle.secondary, custom_id="detalhe:editar"
    )
    async def editar(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if not await self._permitir(interaction, AcaoPermissao.EDITAR):
            return
        processo = self._atual()
        if self._conflito(processo):
            await self._conflito_resposta(interaction)
            return
        if interaction.message is None:
            await interaction.response.send_message(
                "Não foi possível abrir o formulário.", ephemeral=True
            )
            return
        with SessionLocal() as session:
            processo_modal = ProcessoService(session).processos.get_by_id(self.processo_id)
            if processo_modal is None:
                await interaction.response.send_message("Processo não encontrado.", ephemeral=True)
                return
            await interaction.response.send_modal(
                EditarProcessoModal(self, interaction.message, processo_modal)
            )

    @discord.ui.button(
        label="Cancelar", style=discord.ButtonStyle.danger, custom_id="detalhe:cancelar"
    )
    async def cancelar(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if not await self._permitir(interaction, AcaoPermissao.CANCELAR):
            return
        if self._conflito(self._atual()):
            await self._conflito_resposta(interaction)
            return
        if interaction.message is None:
            await interaction.response.send_message(
                "Não foi possível abrir o formulário.", ephemeral=True
            )
            return
        await interaction.response.send_modal(CancelarProcessoModal(self, interaction.message))

    @discord.ui.button(
        label="Histórico", style=discord.ButtonStyle.secondary, custom_id="detalhe:historico"
    )
    async def historico(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if not await self._permitir(interaction, AcaoPermissao.CONSULTAR):
            return
        with SessionLocal() as session:
            processo = ProcessoService(session).processos.get_by_id(self.processo_id)
            if processo is None:
                await interaction.response.send_message("Processo não encontrado.", ephemeral=True)
                return
            _, itens = ProcessoService(session).historico(processo.codigo_processo)
        await interaction.response.send_message(
            embed=historico_para_embed(processo, itens), ephemeral=True
        )

    @discord.ui.button(
        label="Fechar", style=discord.ButtonStyle.secondary, custom_id="detalhe:fechar"
    )
    async def fechar(self, interaction: discord.Interaction, _: discord.ui.Button[Any]) -> None:
        if interaction.user.id != self.usuario_id:
            await interaction.response.send_message(
                "Você não possui permissão para executar esta ação.", ephemeral=True
            )
            return
        for item in self.children:
            if isinstance(item, discord.ui.Button):
                item.disabled = True
        await interaction.response.edit_message(view=self)
        self.stop()
