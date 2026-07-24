from dataclasses import replace
from types import SimpleNamespace

import pytest

from bot.config import get_settings
from bot.services.permissao_service import AcaoPermissao, PermissaoService


def usuario_com_cargo(cargo_id: int):
    return SimpleNamespace(roles=[SimpleNamespace(id=cargo_id)])


def settings_com_cargos():
    return replace(
        get_settings(),
        cargo_admin_id=10,
        cargo_operador_id=20,
        cargo_consulta_id=30,
    )


def test_admin_tem_acesso_total():
    service = PermissaoService(settings_com_cargos())
    usuario = usuario_com_cargo(10)
    assert all(service.usuario_pode(usuario, acao) for acao in AcaoPermissao)


def test_operador_nao_administra_nem_cancela():
    service = PermissaoService(settings_com_cargos())
    usuario = usuario_com_cargo(20)
    assert service.usuario_pode(usuario, AcaoPermissao.CRIAR)
    assert not service.usuario_pode(usuario, AcaoPermissao.ADMINISTRAR)
    assert not service.usuario_pode(usuario, AcaoPermissao.CANCELAR)


def test_consulta_apenas_visualiza_e_relatorio():
    service = PermissaoService(settings_com_cargos())
    usuario = usuario_com_cargo(30)
    assert service.usuario_pode(usuario, AcaoPermissao.CONSULTAR)
    assert service.usuario_pode(usuario, AcaoPermissao.RELATORIO)
    assert not service.usuario_pode(usuario, AcaoPermissao.CRIAR)


def test_sem_cargo_e_bloqueado():
    service = PermissaoService(settings_com_cargos())
    usuario = SimpleNamespace(roles=[])
    assert not service.usuario_pode(usuario, AcaoPermissao.CONSULTAR)


def test_sem_configuracao_nao_bloqueia_setup_inicial():
    settings = replace(
        get_settings(),
        cargo_admin_id=None,
        cargo_operador_id=None,
        cargo_consulta_id=None,
    )
    service = PermissaoService(settings)
    assert service.usuario_pode(SimpleNamespace(roles=[]), AcaoPermissao.CRIAR)


@pytest.mark.asyncio
async def test_interacao_busca_membro_do_servidor_quando_usuario_nao_tem_roles():
    service = PermissaoService(settings_com_cargos())

    class Guild:
        async def fetch_member(self, usuario_id):
            assert usuario_id == 99
            return usuario_com_cargo(10)

    interaction = SimpleNamespace(
        user=SimpleNamespace(id=99),
        guild=Guild(),
    )
    assert await service.usuario_pode_interaction(interaction, AcaoPermissao.ADMINISTRAR)
