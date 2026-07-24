from sqlalchemy import inspect


def test_tabelas_foram_criadas(session):
    nomes = set(inspect(session.bind).get_table_names())
    assert {"processos", "historico_processos", "configuracoes"} <= nomes
