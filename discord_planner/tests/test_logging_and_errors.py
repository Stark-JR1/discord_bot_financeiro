from bot.utils.correlation import get_correlation_id, new_correlation_id


def test_correlation_id_e_gerado():
    value = new_correlation_id()
    assert len(value) == 12
    assert get_correlation_id() == value
