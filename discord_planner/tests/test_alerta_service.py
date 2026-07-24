from datetime import datetime, timedelta, timezone

from bot.services.alerta_service import AlertaService, NivelAlerta
from bot.services.processo_service import ProcessoService, UsuarioOperacao
from bot.utils.enums import TipoServico


USUARIO = UsuarioOperacao(id="1", nome="Paulo")


def criar_parado(session, dias: int):
    momento = datetime.now(timezone.utc) - timedelta(days=dias)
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
    assert AlertaService(session).localizar_pendentes() == []


def test_alerta_e_critico(session):
    criar_parado(session, 2)
    criar_parado(session, 5)
    itens = AlertaService(session).localizar_pendentes()
    assert len(itens) == 2
    assert itens[0].nivel == NivelAlerta.CRITICO
    assert itens[1].nivel == NivelAlerta.ALERTA


def test_nao_duplica_alerta_no_mesmo_dia(session):
    criar_parado(session, 5)
    service = AlertaService(session)
    item = service.localizar_pendentes()[0]
    service.registrar_envio(item)
    assert service.localizar_pendentes() == []
