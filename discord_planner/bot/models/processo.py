from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum, Index, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bot.database import Base
from bot.utils.enums import StatusProcesso, TipoServico

if TYPE_CHECKING:
    from bot.models.historico import HistoricoProcesso


def utcnow() -> datetime:
    return datetime.now(UTC)


class Processo(Base):
    __tablename__ = "processos"
    __table_args__ = (
        Index("ix_processos_status_updated_at", "status", "updated_at"),
        Index("ix_processos_fornecedor", "fornecedor"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo_processo: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    numero_rc: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    numero_pc: Mapped[str | None] = mapped_column(String(50), unique=True, nullable=True)

    fornecedor: Mapped[str] = mapped_column(String(200), nullable=False)
    tipo_servico: Mapped[TipoServico] = mapped_column(
        Enum(TipoServico, native_enum=False), nullable=False
    )
    valor: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    observacao: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[StatusProcesso] = mapped_column(
        Enum(StatusProcesso, native_enum=False),
        nullable=False,
        default=StatusProcesso.AGUARDANDO_APROVACAO_RC,
    )

    data_cadastro: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    data_aprovacao_rc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    data_registro_pc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    data_conclusao: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    data_cancelamento: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status_atualizado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    motivo_cancelamento: Mapped[str | None] = mapped_column(Text)

    criado_por_id: Mapped[str] = mapped_column(String(50), nullable=False)
    criado_por_nome: Mapped[str] = mapped_column(String(120), nullable=False)
    atualizado_por_id: Mapped[str] = mapped_column(String(50), nullable=False)
    atualizado_por_nome: Mapped[str] = mapped_column(String(120), nullable=False)

    ultimo_alerta_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    historicos: Mapped[list[HistoricoProcesso]] = relationship(
        back_populates="processo",
        cascade="all, delete-orphan",
        order_by="HistoricoProcesso.data_hora",
    )
