from decimal import Decimal

from bot.models.processo import Processo
from bot.repositories.processo_repository import ProcessoRepository
from bot.utils.enums import StatusProcesso, TipoServico


def criar_modelo() -> Processo:
    return Processo(
        codigo_processo="PROC-2026-0001",
        numero_rc="14000",
        fornecedor="Hotel Caminho do Mar",
        tipo_servico=TipoServico.HOTEL,
        valor=Decimal("10000.00"),
        status=StatusProcesso.AGUARDANDO_APROVACAO_RC,
        criado_por_id="1",
        criado_por_nome="Paulo",
        atualizado_por_id="1",
        atualizado_por_nome="Paulo",
    )


def test_crud_repositorio(session):
    repo = ProcessoRepository(session)
    processo = repo.add(criar_modelo())
    session.commit()

    assert repo.get_by_id(processo.id) is not None
    assert repo.get_by_rc("14000") is not None
    assert repo.get_by_codigo("PROC-2026-0001") is not None
    assert len(repo.list()) == 1
