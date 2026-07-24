from bot.repositories.configuracao_repository import ConfiguracaoRepository


def test_set_e_get_configuracao(session):
    repo = ConfiguracaoRepository(session)
    repo.set_value("chave", "valor")
    session.commit()
    assert repo.get_value("chave") == "valor"
