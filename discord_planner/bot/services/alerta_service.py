from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy.orm import Session

from bot.config import Settings, get_settings
from bot.models.historico import HistoricoProcesso
from bot.models.processo import Processo
from bot.repositories.historico_repository import HistoricoRepository
from bot.repositories.processo_repository import ProcessoRepository
from bot.utils.enums import AcaoHistorico, StatusProcesso


class NivelAlerta(StrEnum):
    ALERTA = "ALERTA"
    CRITICO = "CRITICO"


@dataclass(frozen=True, slots=True)
class ItemAlerta:
    processo: Processo
    dias_parado: int
    nivel: NivelAlerta


class AlertaService:
    def __init__(
        self,
        session: Session,
        settings: Settings | None = None,
    ) -> None:
        self.session = session
        self.settings = settings or get_settings()
        self.processos = ProcessoRepository(session)
        self.historicos = HistoricoRepository(session)

    def localizar_pendentes(
        self,
        *,
        agora: datetime | None = None,
    ) -> list[ItemAlerta]:
        momento = agora or datetime.now(UTC)
        itens: list[ItemAlerta] = []

        for processo in self.processos.list(limit=500):
            limites = self._limites(processo.status)
            if limites is None:
                continue

            prazo_alerta, prazo_critico = limites
            # Edições administrativas não reiniciam o prazo do status.
            # O fallback mantém compatibilidade com registros anteriores à migração.
            atualizado = processo.status_atualizado_em or processo.updated_at
            if atualizado.tzinfo is None:
                atualizado = atualizado.replace(tzinfo=UTC)
            dias = max(0, (momento - atualizado).days)

            if self._ja_alertado_hoje(processo, momento):
                continue
            if dias >= prazo_critico:
                itens.append(ItemAlerta(processo, dias, NivelAlerta.CRITICO))
            elif dias >= prazo_alerta:
                itens.append(ItemAlerta(processo, dias, NivelAlerta.ALERTA))

        return sorted(
            itens,
            key=lambda item: (
                item.nivel != NivelAlerta.CRITICO,
                -item.dias_parado,
            ),
        )

    def registrar_envio(
        self,
        item: ItemAlerta,
        *,
        agora: datetime | None = None,
    ) -> None:
        momento = agora or datetime.now(UTC)
        item.processo.ultimo_alerta_em = momento
        self.processos.save(item.processo)
        self.historicos.add(
            HistoricoProcesso(
                processo_id=item.processo.id,
                acao=AcaoHistorico.ALERTA_ENVIADO,
                status_anterior=item.processo.status,
                status_novo=item.processo.status,
                descricao=(
                    f"Alerta {item.nivel.value.lower()} enviado após "
                    f"{item.dias_parado} dia(s) sem atualização."
                ),
                usuario_id="BOT",
                usuario_nome="Bot Discord",
                data_hora=momento,
            )
        )
        self.session.commit()

    def gerar_mensagem(self, item: ItemAlerta) -> str:
        emoji = "🔴" if item.nivel == NivelAlerta.CRITICO else "🟠"
        processo = item.processo
        return (
            f"{emoji} **{item.nivel.value} — PROCESSO PARADO**\n"
            f"Processo: **{processo.codigo_processo}**\n"
            f"RC: `{processo.numero_rc}`\n"
            f"Fornecedor: {processo.fornecedor}\n"
            f"Status: {processo.status.descricao}\n"
            f"Tempo parado: **{item.dias_parado} dia(s)**\n"
            f"Responsável pelo cadastro: {processo.criado_por_nome}"
        )

    def _limites(self, status: StatusProcesso) -> tuple[int, int] | None:
        return {
            StatusProcesso.AGUARDANDO_APROVACAO_RC: (
                self.settings.dias_alerta_aprovacao_rc,
                self.settings.dias_critico_aprovacao_rc,
            ),
            StatusProcesso.AGUARDANDO_GERACAO_PC: (
                self.settings.dias_alerta_geracao_pc,
                self.settings.dias_critico_geracao_pc,
            ),
            StatusProcesso.PC_REGISTRADA: (
                self.settings.dias_alerta_pc_registrada,
                self.settings.dias_critico_pc_registrada,
            ),
        }.get(status)

    @staticmethod
    def _ja_alertado_hoje(processo: Processo, momento: datetime) -> bool:
        if processo.ultimo_alerta_em is None:
            return False
        ultimo = processo.ultimo_alerta_em
        if ultimo.tzinfo is None:
            ultimo = ultimo.replace(tzinfo=UTC)
        return ultimo.astimezone(momento.tzinfo).date() == momento.date()
