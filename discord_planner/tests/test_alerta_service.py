from dataclasses import replace
from datetime import UTC, datetime, timedelta

from bot.config import get_settings
from bot.services.alerta_service import AlertaService, NivelAlerta
from bot.services.processo_service import ProcessoService, UsuarioOperacao
from bot.utils.enums import TipoServico

USUARIO = UsuarioOperacao(id="1", nome="Paulo")
SETTINGS_TESTE = replace(
    get_settings(),
    dias_alerta_aprovacao_rc=2,
    dias_critico_aprovacao_rc=4,
)


def criar_parado(session, dias: int):
    momento = datetime.now(UTC) - timedelta(days=dias)
    return ProcessoService(session).criar(
        numero_rc=f"RC-{dias}",
        fornecedor="Hotel",
        valor="100",
        tipo_servico=TipoServico.HOTEL,
        usuario=USUARIO,
        agora=momento,
    )


def test_sem_alerta_antes_do_prazo(session):
    criar_parado(session, 1)
    assert AlertaService(session, SETTINGS_TESTE).localizar_pendentes() == []


def test_alerta_e_critico(session):
    criar_parado(session, 2)
    criar_parado(session, 5)
    itens = AlertaService(session, SETTINGS_TESTE).localizar_pendentes()
    assert len(itens) == 2
    assert itens[0].nivel == NivelAlerta.CRITICO
    assert itens[1].nivel == NivelAlerta.ALERTA


def test_nao_duplica_alerta_no_mesmo_dia(session):
    criar_parado(session, 5)
    service = AlertaService(session, SETTINGS_TESTE)
    item = service.localizar_pendentes()[0]
    service.registrar_envio(item)
    assert service.localizar_pendentes() == []


def test_edicao_comum_nao_reinicia_prazo_do_alerta(session):
    processo = criar_parado(session, 2)
    ProcessoService(session).editar(
        referencia=processo.codigo_processo,
        fornecedor="Hotel atualizado",
        usuario=USUARIO,
    )
    itens = AlertaService(session, SETTINGS_TESTE).localizar_pendentes()
    assert itens[0].processo.id == processo.id
