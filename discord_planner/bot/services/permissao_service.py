from __future__ import annotations

import logging
from enum import StrEnum
from typing import Any

import discord

from bot.config import Settings, get_settings

logger = logging.getLogger(__name__)


class AcaoPermissao(StrEnum):
    CRIAR = "CRIAR"
    EDITAR = "EDITAR"
    APROVAR_RC = "APROVAR_RC"
    REGISTRAR_PC = "REGISTRAR_PC"
    CONCLUIR = "CONCLUIR"
    CANCELAR = "CANCELAR"
    CONSULTAR = "CONSULTAR"
    RELATORIO = "RELATORIO"
    ADMINISTRAR = "ADMINISTRAR"


PERMISSOES_ADMIN = set(AcaoPermissao)
PERMISSOES_OPERADOR = {
    AcaoPermissao.CRIAR,
    AcaoPermissao.EDITAR,
    AcaoPermissao.APROVAR_RC,
    AcaoPermissao.REGISTRAR_PC,
    AcaoPermissao.CONCLUIR,
    AcaoPermissao.CONSULTAR,
    AcaoPermissao.RELATORIO,
}
PERMISSOES_CONSULTA = {
    AcaoPermissao.CONSULTAR,
    AcaoPermissao.RELATORIO,
}


class PermissaoService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    @property
    def controle_configurado(self) -> bool:
        return any(
            (
                self.settings.cargo_admin_id,
                self.settings.cargo_operador_id,
                self.settings.cargo_consulta_id,
            )
        )

    def usuario_pode(self, usuario: Any, acao: AcaoPermissao) -> bool:
        if not self.controle_configurado:
            return True

        role_ids = {
            int(role.id)
            for role in getattr(usuario, "roles", [])
            if getattr(role, "id", None) is not None
        }

        if self.settings.cargo_admin_id in role_ids:
            return acao in PERMISSOES_ADMIN
        if self.settings.cargo_operador_id in role_ids:
            return acao in PERMISSOES_OPERADOR
        if self.settings.cargo_consulta_id in role_ids:
            return acao in PERMISSOES_CONSULTA
        return False

    async def usuario_pode_interaction(
        self,
        interaction: discord.Interaction,
        acao: AcaoPermissao,
    ) -> bool:
        """Autoriza usando o membro obtido diretamente do servidor.

        Em interações de servidor ``interaction.user`` normalmente já é um
        ``discord.Member``. A consulta REST evita, porém, depender do cache de
        membros ou de o objeto recebido ser um ``discord.User`` sem ``roles``.
        Ela não exige o privileged intent de membros.
        """
        membro = await self._membro_da_interacao(interaction)
        return membro is not None and self.usuario_pode(membro, acao)

    def mensagem_negada(self, acao: AcaoPermissao) -> str:
        return (
            "❌ Você não possui permissão para esta ação. "
            f"Permissão necessária: `{acao.value}`."
        )

    def perfil_usuario(self, usuario: Any) -> str:
        if not self.controle_configurado:
            return "Controle de cargos ainda não configurado"

        role_ids = {
            int(role.id)
            for role in getattr(usuario, "roles", [])
            if getattr(role, "id", None) is not None
        }
        if self.settings.cargo_admin_id in role_ids:
            return "Administrador"
        if self.settings.cargo_operador_id in role_ids:
            return "Operador"
        if self.settings.cargo_consulta_id in role_ids:
            return "Consulta"
        return "Sem acesso"

    async def perfil_interaction(self, interaction: discord.Interaction) -> str:
        membro = await self._membro_da_interacao(interaction)
        if membro is None:
            return "Sem acesso"
        return self.perfil_usuario(membro)

    async def _membro_da_interacao(
        self, interaction: discord.Interaction
    ) -> discord.Member | None:
        if interaction.guild is None:
            logger.warning(
                "Tentativa de validar cargo fora de servidor: usuario=%s",
                interaction.user.id,
            )
            return None
        try:
            return await interaction.guild.fetch_member(interaction.user.id)
        except discord.HTTPException:
            logger.exception(
                "Não foi possível obter membro para validar cargos: guild=%s usuario=%s",
                interaction.guild.id,
                interaction.user.id,
            )
            return None
