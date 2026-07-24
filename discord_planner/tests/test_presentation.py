from bot.utils.enums import StatusProcesso
from bot.utils.presentation import status_com_emoji


def test_status_com_emoji():
    assert status_com_emoji(
        StatusProcesso.CONCLUIDO
    ) == "🟢 Concluído"
