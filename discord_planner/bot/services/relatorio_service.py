from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from bot.models.processo import Processo
from bot.repositories.processo_repository import ProcessoRepository
from bot.utils.enums import StatusProcesso
from bot.utils.moeda import formatar_brl
from bot.utils.presentation import status_com_emoji


STATUS_ABERTOS = {
    StatusProcesso.AGUARDANDO_APROVACAO_RC,
    StatusProcesso.AGUARDANDO_GERACAO_PC,
    StatusProcesso.PC_REGISTRADA,
}


@dataclass(frozen=True, slots=True)
class ResumoRelatorio:
    total_aberto: int
    valor_total_aberto: Decimal
    por_status: dict[StatusProcesso, int]
    processos: tuple[Processo, ...]


class RelatorioService:
    def __init__(self, session: Session) -> None:
        self.processos = ProcessoRepository(session)

    def gerar_resumo(self, *, limite: int = 500) -> ResumoRelatorio:
        todos = self.processos.list(somente_ativos=True, limit=limite)
        abertos = tuple(p for p in todos if p.status in STATUS_ABERTOS)
        contador = Counter(p.status for p in abertos)
        valor = sum((p.valor for p in abertos), start=Decimal("0.00"))
        ordenados = tuple(sorted(abertos, key=lambda p: p.updated_at))
        return ResumoRelatorio(
            total_aberto=len(ordenados),
            valor_total_aberto=valor,
            por_status=dict(contador),
            processos=ordenados,
        )

    @staticmethod
    def dias_parado(
        processo: Processo,
        *,
        agora: datetime | None = None,
    ) -> int:
        momento = agora or datetime.now(timezone.utc)
        referencia = processo.updated_at
        if referencia.tzinfo is None:
            referencia = referencia.replace(tzinfo=timezone.utc)
        return max(0, (momento - referencia).days)

    def gerar_blocos_texto(
        self,
        *,
        limite: int = 500,
        tamanho_maximo: int = 1900,
    ) -> list[str]:
        resumo = self.gerar_resumo(limite=limite)
        cabecalho = [
            "📊 **RELATÓRIO DE PROCESSOS RC/PC**",
            f"Total em aberto: **{resumo.total_aberto}**",
            f"Valor total: **{formatar_brl(resumo.valor_total_aberto)}**",
        ]
        for status in (
            StatusProcesso.AGUARDANDO_APROVACAO_RC,
            StatusProcesso.AGUARDANDO_GERACAO_PC,
            StatusProcesso.PC_REGISTRADA,
        ):
            cabecalho.append(
                f"{status_com_emoji(status)}: **{resumo.por_status.get(status, 0)}**"
            )

        linhas = ["\n".join(cabecalho)]
        if not resumo.processos:
            linhas.append("\n✅ Nenhum processo em aberto.")

        for processo in resumo.processos:
            linhas.append(
                (
                    f"\n**{processo.codigo_processo}** | RC `{processo.numero_rc}`"
                    f" | {processo.fornecedor}\n"
                    f"{status_com_emoji(processo.status)} | "
                    f"**{self.dias_parado(processo)} dia(s)** parado"
                )
            )

        blocos: list[str] = []
        atual = ""
        for linha in linhas:
            candidato = f"{atual}\n{linha}".strip()
            if len(candidato) > tamanho_maximo and atual:
                blocos.append(atual)
                atual = linha
            else:
                atual = candidato
        if atual:
            blocos.append(atual)
        return blocos
