from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from bot.models.historico import HistoricoProcesso


class HistoricoRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, historico: HistoricoProcesso) -> HistoricoProcesso:
        self.session.add(historico)
        self.session.flush()
        return historico

    def list_by_processo(self, processo_id: int) -> Sequence[HistoricoProcesso]:
        stmt = (
            select(HistoricoProcesso)
            .where(HistoricoProcesso.processo_id == processo_id)
            .order_by(HistoricoProcesso.data_hora.asc())
        )
        return self.session.scalars(stmt).all()

    def get_last(self, processo_id: int) -> HistoricoProcesso | None:
        stmt = (
            select(HistoricoProcesso)
            .where(HistoricoProcesso.processo_id == processo_id)
            .order_by(HistoricoProcesso.data_hora.desc())
            .limit(1)
        )
        return self.session.scalar(stmt)
