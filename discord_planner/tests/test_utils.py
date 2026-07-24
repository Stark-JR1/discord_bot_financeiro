from decimal import Decimal

from bot.utils.moeda import formatar_brl


def test_formatar_brl():
    assert formatar_brl(Decimal("10000.00")) == "R$ 10.000,00"
