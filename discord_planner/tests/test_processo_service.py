from decimal import Decimal

import pytest

from bot.services.processo_service import (
    ProcessoService,
    RegraNegocioError,
    UsuarioOperacao,
    parse_valor,
)
from bot.utils.enums import AcaoHistorico, StatusProcesso, TipoServico


USUARIO = UsuarioOperacao(id="123", nome="Paulo")


def criar(service: ProcessoService, rc: str = "14000"):
    return service.criar(
        numero_rc=rc,
        fornecedor="Hotel Caminho do Mar",
        valor="R$ 10.000,00",
        tipo_servico=TipoServico.HOTEL,
        usuario=USUARIO,
    )


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("R$ 10.000,00", Decimal("10000.00")),
        ("10000", Decimal("10000.00")),
        ("10.000", Decimal("10000.00")),
        ("10000.50", Decimal("10000.50")),
    ],
)
def test_parse_valor(entrada, esperado):
    assert parse_valor(entrada) == esperado


def test_criar_processo_e_historico(session):
    service = ProcessoService(session)
    processo = criar(service)

    assert processo.codigo_processo == "PROC-2026-0001"
    assert processo.status == StatusProcesso.AGUARDANDO_APROVACAO_RC
    assert processo.valor == Decimal("10000.00")

    _, historicos = service.historico("14000")
    assert len(historicos) == 1
    assert historicos[0].acao == AcaoHistorico.PROCESSO_CRIADO


def test_bloqueia_rc_duplicada(session):
    service = ProcessoService(session)
    criar(service)

    with pytest.raises(RegraNegocioError, match="já está cadastrada"):
        criar(service)


def test_fluxo_completo(session):
    service = ProcessoService(session)
    processo = criar(service)

    service.aprovar_rc(referencia=processo.numero_rc, usuario=USUARIO)
    assert processo.status == StatusProcesso.AGUARDANDO_GERACAO_PC

    service.registrar_pc(
        referencia=processo.numero_rc,
        numero_pc="45872",
        usuario=USUARIO,
    )
    assert processo.status == StatusProcesso.PC_REGISTRADA
    assert processo.numero_pc == "45872"

    service.concluir(referencia=processo.numero_rc, usuario=USUARIO)
    assert processo.status == StatusProcesso.CONCLUIDO


def test_impede_pc_antes_da_aprovacao(session):
    service = ProcessoService(session)
    processo = criar(service)

    with pytest.raises(RegraNegocioError, match="precisa estar aprovada"):
        service.registrar_pc(
            referencia=processo.numero_rc,
            numero_pc="45872",
            usuario=USUARIO,
        )


def test_editar_campos_permitidos(session):
    service = ProcessoService(session)
    processo = criar(service)
    atualizado = service.editar(
        referencia=processo.numero_rc,
        fornecedor="Hotel Novo",
        valor="9.500,00",
        usuario=USUARIO,
    )
    assert atualizado.fornecedor == "Hotel Novo"
    assert atualizado.valor == Decimal("9500.00")


def test_cancelamento_exige_motivo(session):
    service = ProcessoService(session)
    processo = criar(service)

    with pytest.raises(RegraNegocioError, match="motivo"):
        service.cancelar(
            referencia=processo.numero_rc,
            motivo=" ",
            usuario=USUARIO,
        )


def test_cancelamento_valido(session):
    service = ProcessoService(session)
    processo = criar(service)
    service.cancelar(
        referencia=processo.numero_rc,
        motivo="Medição cancelada.",
        usuario=USUARIO,
    )
    assert processo.status == StatusProcesso.CANCELADO
