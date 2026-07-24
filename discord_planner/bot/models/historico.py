from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bot.database import Base
from bot.utils.enums import AcaoHistorico, StatusProcesso

if TYPE_CHECKING:
    from bot.models.processo import Processo


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class HistoricoProcesso(Base):
    __tablename__ = "historico_processos"

    id: Mapped[int] = mapped_column(primary_key=True)
    processo_id: Mapped[int] = mapped_column(
        ForeignKey("processos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    acao: Mapped[AcaoHistorico] = mapped_column(
        Enum(AcaoHistorico, native_enum=False), nullable=False
    )
    status_anterior: Mapped[StatusProcesso | None] = mapped_column(
        Enum(StatusProcesso, native_enum=False), nullable=True
    )
    status_novo: Mapped[StatusProcesso | None] = mapped_column(
        Enum(StatusProcesso, native_enum=False), nullable=True
    )
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    usuario_id: Mapped[str] = mapped_column(String(50), nullable=False)
    usuario_nome: Mapped[str] = mapped_column(String(120), nullable=False)
    data_hora: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    processo: Mapped["Processo"] = relationship(back_populates="historicos")
