from datetime import datetime, timedelta, timezone
from decimal import Decimal

from bot.services.processo_service import ProcessoService, UsuarioOperacao
from bot.services.relatorio_service import RelatorioService
from bot.utils.enums import TipoServico


USUARIO = UsuarioOperacao(id="1", nome="Paulo")


def test_relatorio_vazio(session):
    resumo = RelatorioService(session).gerar_resumo()
    assert resumo.total_aberto == 0
    assert resumo.valor_total_aberto == Decimal("0.00")


def test_relatorio_com_processos(session):
    service = ProcessoService(session)
    service.criar(
        numero_rc="701",
        fornecedor="Hotel A",
        valor="1000",
        tipo_servico=TipoServico.HOTEL,
        usuario=USUARIO,
    )
    service.criar(
        numero_rc="702",
        fornecedor="Restaurante B",
        valor="500",
        tipo_servico=TipoServico.RESTAURANTE,
        usuario=USUARIO,
    )

    resumo = RelatorioService(session).gerar_resumo()
    assert resumo.total_aberto == 2
    assert resumo.valor_total_aberto == Decimal("1500.00")
    assert len(RelatorioService(session).gerar_blocos_texto()) >= 1


def test_dias_parado(session):
    service = ProcessoService(session)
    processo = service.criar(
        numero_rc="703",
        fornecedor="Hotel",
        valor="100",
        tipo_servico=TipoServico.HOTEL,
        usuario=USUARIO,
        agora=datetime.now(timezone.utc) - timedelta(days=3),
    )
    assert RelatorioService.dias_parado(processo) >= 3
