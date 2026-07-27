from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from bot.database import SessionLocal
from bot.services.painel_relatorio_service import atualizar_painel_seguro
from bot.services.permissao_service import AcaoPermissao, PermissaoService
from bot.services.processo_service import (
    ProcessoService,
    RegraNegocioError,
    UsuarioOperacao,
)
from bot.utils.embeds import criar_embed_processo, historico_para_embed, processo_para_embed
from bot.utils.enums import StatusProcesso, TipoServico
from bot.views.confirmacao import ConfirmacaoView
from bot.views.processo_detalhe import ProcessoDetalheView

TIPOS = [
    app_commands.Choice(name="Hotel", value=TipoServico.HOTEL.value),
    app_commands.Choice(name="Restaurante", value=TipoServico.RESTAURANTE.value),
    app_commands.Choice(name="Gráfica", value=TipoServico.GRAFICA.value),
    app_commands.Choice(name="Alojamento", value=TipoServico.ALOJAMENTO.value),
    app_commands.Choice(name="Locação", value=TipoServico.LOCACAO.value),
    app_commands.Choice(name="Serviço", value=TipoServico.SERVICO.value),
    app_commands.Choice(name="Outros", value=TipoServico.OUTROS.value),
]

STATUS = [app_commands.Choice(name=item.descricao, value=item.value) for item in StatusProcesso]


def _usuario(interaction: discord.Interaction) -> UsuarioOperacao:
    return UsuarioOperacao(
        id=str(interaction.user.id),
        nome=interaction.user.display_name,
    )


async def _validar_permissao(
    interaction: discord.Interaction,
    acao: AcaoPermissao,
) -> bool:
    service = PermissaoService()
    if await service.usuario_pode_interaction(interaction, acao):
        return True
    mensagem = service.mensagem_negada(acao)
    if interaction.response.is_done():
        await interaction.followup.send(mensagem, ephemeral=True)
    else:
        await interaction.response.send_message(mensagem, ephemeral=True)
    return False


class ProcessosCog(commands.Cog):
    processo = app_commands.Group(
        name="processo",
        description="Cadastro e acompanhamento de processos RC/PC.",
    )

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @processo.command(name="criar", description="Cadastra um novo processo.")
    @app_commands.describe(
        rc="Número da requisição de compras",
        fornecedor="Nome do fornecedor",
        valor="Valor no formato 10000 ou 10.000,00",
        tipo="Tipo de serviço",
        observacao="Observação opcional",
    )
    @app_commands.choices(tipo=TIPOS)
    async def criar(
        self,
        interaction: discord.Interaction,
        rc: str,
        fornecedor: str,
        valor: str,
        tipo: app_commands.Choice[str],
        observacao: str | None = None,
    ) -> None:
        if not await _validar_permissao(interaction, AcaoPermissao.CRIAR):
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        with SessionLocal() as session:
            try:
                processo = ProcessoService(session).criar(
                    numero_rc=rc,
                    fornecedor=fornecedor,
                    valor=valor,
                    tipo_servico=TipoServico(tipo.value),
                    observacao=observacao,
                    usuario=_usuario(interaction),
                )
            except RegraNegocioError as exc:
                await interaction.followup.send(f"❌ {exc}", ephemeral=True)
                return
        await interaction.followup.send(
            content="✅ Processo cadastrado com sucesso.",
            embed=processo_para_embed(processo),
            ephemeral=True,
        )
        await atualizar_painel_seguro(self.bot)

    @processo.command(name="ver", description="Consulta um processo por código, RC ou PC.")
    async def ver(self, interaction: discord.Interaction, referencia: str) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        if not await _validar_permissao(interaction, AcaoPermissao.CONSULTAR):
            return
        with SessionLocal() as session:
            try:
                processo = ProcessoService(session).obter(referencia)
            except RegraNegocioError as exc:
                await interaction.edit_original_response(content=f"❌ {exc}", embed=None, view=None)
                return
            embed = criar_embed_processo(processo)
            processo_id = processo.id
            status_esperado = processo.status
            updated_at_esperado = processo.updated_at
        await interaction.edit_original_response(
            embed=embed,
            view=ProcessoDetalheView(
                processo_id,
                interaction.user.id,
                self.bot,
                status_esperado=status_esperado,
                updated_at_esperado=updated_at_esperado,
            ),
        )

    @processo.command(name="listar", description="Lista processos cadastrados.")
    @app_commands.choices(status=STATUS, tipo=TIPOS)
    async def listar(
        self,
        interaction: discord.Interaction,
        status: app_commands.Choice[str] | None = None,
        fornecedor: str | None = None,
        tipo: app_commands.Choice[str] | None = None,
        limite: app_commands.Range[int, 1, 25] = 10,
    ) -> None:
        if not await _validar_permissao(interaction, AcaoPermissao.CONSULTAR):
            return
        with SessionLocal() as session:
            processos = ProcessoService(session).listar(
                status=StatusProcesso(status.value) if status else None,
                fornecedor=fornecedor,
                tipo_servico=TipoServico(tipo.value) if tipo else None,
                limit=limite,
            )
            if not processos:
                await interaction.response.send_message(
                    "Nenhum processo encontrado.",
                    ephemeral=True,
                )
                return
            linhas = [
                (
                    f"**{p.codigo_processo}** | RC `{p.numero_rc}` | "
                    f"{p.fornecedor} | {p.status.descricao}"
                )
                for p in processos
            ]
        await interaction.response.send_message(
            "\n".join(linhas)[:1900],
            ephemeral=True,
        )

    @processo.command(name="editar", description="Edita campos comuns de um processo aberto.")
    @app_commands.choices(tipo=TIPOS)
    async def editar(
        self,
        interaction: discord.Interaction,
        referencia: str,
        fornecedor: str | None = None,
        valor: str | None = None,
        tipo: app_commands.Choice[str] | None = None,
        observacao: str | None = None,
    ) -> None:
        if not await _validar_permissao(interaction, AcaoPermissao.EDITAR):
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        with SessionLocal() as session:
            try:
                processo = ProcessoService(session).editar(
                    referencia=referencia,
                    usuario=_usuario(interaction),
                    fornecedor=fornecedor,
                    valor=valor,
                    tipo_servico=TipoServico(tipo.value) if tipo else None,
                    observacao=observacao,
                )
            except RegraNegocioError as exc:
                await interaction.followup.send(f"❌ {exc}", ephemeral=True)
                return
        await interaction.followup.send(
            content="✅ Processo atualizado.",
            embed=processo_para_embed(processo),
            ephemeral=True,
        )
        await atualizar_painel_seguro(self.bot)

    @processo.command(name="historico", description="Mostra o histórico de um processo.")
    async def historico(
        self,
        interaction: discord.Interaction,
        referencia: str,
    ) -> None:
        if not await _validar_permissao(interaction, AcaoPermissao.CONSULTAR):
            return
        with SessionLocal() as session:
            try:
                processo, historicos = ProcessoService(session).historico(referencia)
            except RegraNegocioError as exc:
                await interaction.response.send_message(f"❌ {exc}", ephemeral=True)
                return
            embed = historico_para_embed(processo, historicos)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @processo.command(name="aprovar-rc", description="Marca uma RC como aprovada.")
    async def aprovar_rc(
        self,
        interaction: discord.Interaction,
        referencia: str,
    ) -> None:
        if not await _validar_permissao(interaction, AcaoPermissao.APROVAR_RC):
            return
        with SessionLocal() as session:
            try:
                processo = ProcessoService(session).aprovar_rc(
                    referencia=referencia,
                    usuario=_usuario(interaction),
                )
            except RegraNegocioError as exc:
                await interaction.response.send_message(f"❌ {exc}", ephemeral=True)
                return
            embed = processo_para_embed(processo)
        await interaction.response.send_message(
            "✅ RC aprovada. Próxima etapa: registrar a PC.",
            embed=embed,
            ephemeral=True,
        )
        await atualizar_painel_seguro(self.bot)

    @processo.command(name="registrar-pc", description="Registra a PC vinculada à RC.")
    async def registrar_pc(
        self,
        interaction: discord.Interaction,
        referencia: str,
        numero_pc: str,
    ) -> None:
        if not await _validar_permissao(interaction, AcaoPermissao.REGISTRAR_PC):
            return
        with SessionLocal() as session:
            try:
                processo = ProcessoService(session).registrar_pc(
                    referencia=referencia,
                    numero_pc=numero_pc,
                    usuario=_usuario(interaction),
                )
            except RegraNegocioError as exc:
                await interaction.response.send_message(f"❌ {exc}", ephemeral=True)
                return
            embed = processo_para_embed(processo)
        await interaction.response.send_message(
            "✅ PC registrada. O processo já pode ser concluído.",
            embed=embed,
            ephemeral=True,
        )
        await atualizar_painel_seguro(self.bot)

    @processo.command(name="concluir", description="Conclui um processo com PC registrada.")
    async def concluir(
        self,
        interaction: discord.Interaction,
        referencia: str,
    ) -> None:
        if not await _validar_permissao(interaction, AcaoPermissao.CONCLUIR):
            return

        async def confirmar(confirm_interaction: discord.Interaction) -> None:
            with SessionLocal() as session:
                try:
                    processo = ProcessoService(session).concluir(
                        referencia=referencia,
                        usuario=_usuario(confirm_interaction),
                    )
                except RegraNegocioError as exc:
                    await confirm_interaction.response.edit_message(
                        content=f"❌ {exc}",
                        view=None,
                    )
                    return
                embed = processo_para_embed(processo)
            await confirm_interaction.response.edit_message(
                content="✅ Processo concluído.",
                embed=embed,
                view=None,
            )

        view = ConfirmacaoView(
            usuario_id=interaction.user.id,
            ao_confirmar=confirmar,
        )
        await interaction.response.send_message(
            f"Confirma a conclusão do processo `{referencia}`?",
            view=view,
            ephemeral=True,
        )

    @processo.command(name="cancelar", description="Cancela um processo aberto.")
    async def cancelar(
        self,
        interaction: discord.Interaction,
        referencia: str,
        motivo: str,
    ) -> None:
        if not await _validar_permissao(interaction, AcaoPermissao.CANCELAR):
            return

        async def confirmar(confirm_interaction: discord.Interaction) -> None:
            with SessionLocal() as session:
                try:
                    processo = ProcessoService(session).cancelar(
                        referencia=referencia,
                        motivo=motivo,
                        usuario=_usuario(confirm_interaction),
                    )
                except RegraNegocioError as exc:
                    await confirm_interaction.response.edit_message(
                        content=f"❌ {exc}",
                        view=None,
                    )
                    return
                embed = processo_para_embed(processo)
            await confirm_interaction.response.edit_message(
                content="✅ Processo cancelado.",
                embed=embed,
                view=None,
            )

        view = ConfirmacaoView(
            usuario_id=interaction.user.id,
            ao_confirmar=confirmar,
        )
        await interaction.response.send_message(
            f"Confirma o cancelamento de `{referencia}`?\nMotivo: {motivo}",
            view=view,
            ephemeral=True,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ProcessosCog(bot))
