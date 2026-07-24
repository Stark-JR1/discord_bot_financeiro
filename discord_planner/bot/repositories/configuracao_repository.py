from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from bot.models.configuracao import Configuracao


class ConfiguracaoRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, chave: str) -> Configuracao | None:
        return self.session.scalar(
            select(Configuracao).where(Configuracao.chave == chave)
        )

    def get_value(self, chave: str) -> str | None:
        item = self.get(chave)
        return item.valor if item else None

    def set_value(
        self,
        chave: str,
        valor: str,
        descricao: str | None = None,
    ) -> Configuracao:
        item = self.get(chave)
        if item is None:
            item = Configuracao(
                chave=chave,
                valor=valor,
                descricao=descricao,
            )
            self.session.add(item)
        else:
            item.valor = valor
            if descricao is not None:
                item.descricao = descricao
        self.session.flush()
        return item
