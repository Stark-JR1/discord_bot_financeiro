from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from bot.models.processo import Processo
from bot.utils.enums import StatusProcesso, TipoServico


class ProcessoRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, processo: Processo) -> Processo:
        self.session.add(processo)
        self.session.flush()
        return processo

    def get_by_id(self, processo_id: int) -> Processo | None:
        return self.session.get(Processo, processo_id)

    def get_by_codigo(self, codigo: str) -> Processo | None:
        return self.session.scalar(
            select(Processo).where(Processo.codigo_processo == codigo)
        )

    def get_by_rc(self, numero_rc: str) -> Processo | None:
        return self.session.scalar(
            select(Processo).where(Processo.numero_rc == numero_rc)
        )

    def get_by_pc(self, numero_pc: str) -> Processo | None:
        return self.session.scalar(
            select(Processo).where(Processo.numero_pc == numero_pc)
        )

    def rc_exists(self, numero_rc: str, exclude_id: int | None = None) -> bool:
        stmt = select(func.count()).select_from(Processo).where(
            Processo.numero_rc == numero_rc
        )
        if exclude_id is not None:
            stmt = stmt.where(Processo.id != exclude_id)
        return bool(self.session.scalar(stmt))

    def pc_exists(self, numero_pc: str, exclude_id: int | None = None) -> bool:
        stmt = select(func.count()).select_from(Processo).where(
            Processo.numero_pc == numero_pc
        )
        if exclude_id is not None:
            stmt = stmt.where(Processo.id != exclude_id)
        return bool(self.session.scalar(stmt))

    def count_codes_by_prefix(self, prefix: str) -> int:
        stmt = select(func.count()).select_from(Processo).where(
            Processo.codigo_processo.like(f"{prefix}%")
        )
        return int(self.session.scalar(stmt) or 0)

    def list(
        self,
        *,
        status: StatusProcesso | None = None,
        fornecedor: str | None = None,
        tipo_servico: TipoServico | None = None,
        data_inicial: datetime | None = None,
        data_final: datetime | None = None,
        somente_ativos: bool = True,
        limit: int = 100,
    ) -> Sequence[Processo]:
        stmt: Select[tuple[Processo]] = select(Processo)

        if somente_ativos:
            stmt = stmt.where(Processo.ativo.is_(True))
        if status:
            stmt = stmt.where(Processo.status == status)
        if fornecedor:
            stmt = stmt.where(Processo.fornecedor.ilike(f"%{fornecedor.strip()}%"))
        if tipo_servico:
            stmt = stmt.where(Processo.tipo_servico == tipo_servico)
        if data_inicial:
            stmt = stmt.where(Processo.data_cadastro >= data_inicial)
        if data_final:
            stmt = stmt.where(Processo.data_cadastro <= data_final)

        stmt = stmt.order_by(Processo.updated_at.asc()).limit(limit)
        return self.session.scalars(stmt).all()

    def save(self, processo: Processo) -> Processo:
        self.session.add(processo)
        self.session.flush()
        return processo
