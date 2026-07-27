from datetime import UTC, datetime

from bot.utils.enums import StatusProcesso
from bot.views.processo_detalhe import ProcessoDetalheView


def test_view_recebe_snapshot_sem_consultar_banco(monkeypatch):
    def falhar_se_consultar():
        raise AssertionError("o construtor não deve consultar o banco")

    monkeypatch.setattr("bot.views.processo_detalhe.SessionLocal", falhar_se_consultar)
    view = ProcessoDetalheView(
        10,
        20,
        None,  # type: ignore[arg-type]
        status_esperado=StatusProcesso.AGUARDANDO_GERACAO_PC,
        updated_at_esperado=datetime.now(UTC),
    )

    assert view.processo_id == 10
    assert [item.label for item in view.children] == [
        "Registrar PC",
        "Editar",
        "Cancelar",
        "Histórico",
        "Fechar",
    ]
