from bot.services.processo_service import ProcessoService, UsuarioOperacao
from bot.utils.enums import StatusProcesso, TipoServico


USUARIO = UsuarioOperacao(id="1", nome="Paulo")


def test_fluxo_da_sprint_6(session):
    service = ProcessoService(session)
    processo = service.criar(
        numero_rc="RC-600",
        fornecedor="Hotel Teste",
        valor="1.200,00",
        tipo_servico=TipoServico.HOTEL,
        usuario=USUARIO,
    )
    service.aprovar_rc(referencia=processo.numero_rc, usuario=USUARIO)
    service.registrar_pc(
        referencia=processo.numero_rc,
        numero_pc="PC-600",
        usuario=USUARIO,
    )
    service.concluir(referencia=processo.numero_rc, usuario=USUARIO)

    assert processo.status == StatusProcesso.CONCLUIDO
    _, historicos = service.historico(processo.numero_rc)
    assert len(historicos) == 4
