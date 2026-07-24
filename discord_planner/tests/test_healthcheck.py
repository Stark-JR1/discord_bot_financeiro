from scripts.healthcheck import main


def test_healthcheck_retorna_sucesso(monkeypatch, tmp_path):
    assert main() == 0
