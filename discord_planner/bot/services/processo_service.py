from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from bot.models.historico import HistoricoProcesso
from bot.models.processo import Processo
from bot.repositories.historico_repository import HistoricoRepository
from bot.repositories.processo_repository import ProcessoRepository
from bot.utils.enums import AcaoHistorico, StatusProcesso, TipoServico


class RegraNegocioError(ValueError):
    """Erro de validação ou regra de negócio que pode ser exibido ao usuário."""


@dataclass(frozen=True, slots=True)
class UsuarioOperacao:
    id: str
    nome: str


def _normalize_identifier(value: str, field_name: str) -> str:
    normalized = re.sub(r"\s+", "", value.strip().upper())
    if not normalized:
        raise RegraNegocioError(f"{field_name} é obrigatório.")
    if len(normalized) > 50:
        raise RegraNegocioError(f"{field_name} deve ter no máximo 50 caracteres.")
    if not re.fullmatch(r"[A-Z0-9._/-]+", normalized):
        raise RegraNegocioError(
            f"{field_name} contém caracteres inválidos. Use letras, números, ponto, barra, hífen ou sublinhado."
        )
    return normalized


def parse_valor(value: str | int | float | Decimal) -> Decimal:
    if isinstance(value, Decimal):
        amount = value
    elif isinstance(value, (int, float)):
        amount = Decimal(str(value))
    else:
        raw = str(value).strip().replace("R$", "").replace(" ", "")
        if not raw:
            raise RegraNegocioError("Valor é obrigatório.")

        if "," in raw:
            raw = raw.replace(".", "").replace(",", ".")
        else:
            if raw.count(".") > 1:
                raw = raw.replace(".", "")
            elif raw.count(".") == 1:
                left, right = raw.split(".")
                if len(right) == 3 and left.isdigit() and right.isdigit():
                    raw = left + right

        try:
            amount = Decimal(raw)
        except InvalidOperation as exc:
            raise RegraNegocioError("Valor inválido.") from exc

    amount = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if amount <= 0:
        raise RegraNegocioError("Valor deve ser maior que zero.")
    return amount


class ProcessoService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.processos = ProcessoRepository(session)
        self.historicos = HistoricoRepository(session)

    def criar(
        self,
        *,
        numero_rc: str,
        fornecedor: str,
        valor: str | int | float | Decimal,
        tipo_servico: TipoServico,
        usuario: UsuarioOperacao,
        observacao: str | None = None,
        agora: datetime | None = None,
    ) -> Processo:
        rc = _normalize_identifier(numero_rc, "RC")
        fornecedor_limpo = fornecedor.strip()
        if not fornecedor_limpo:
            raise RegraNegocioError("Fornecedor é obrigatório.")
        if len(fornecedor_limpo) > 200:
            raise RegraNegocioError("Fornecedor deve ter no máximo 200 caracteres.")
        if self.processos.rc_exists(rc):
            raise RegraNegocioError(f"A RC {rc} já está cadastrada.")

        momento = agora or datetime.now(UTC)
        codigo = self._gerar_codigo(momento.year)
        processo = Processo(
            codigo_processo=codigo,
            numero_rc=rc,
            fornecedor=fornecedor_limpo,
            tipo_servico=tipo_servico,
            valor=parse_valor(valor),
            observacao=observacao.strip() if observacao and observacao.strip() else None,
            status=StatusProcesso.AGUARDANDO_APROVACAO_RC,
            data_cadastro=momento,
            status_atualizado_em=momento,
            criado_por_id=usuario.id,
            criado_por_nome=usuario.nome,
            atualizado_por_id=usuario.id,
            atualizado_por_nome=usuario.nome,
            created_at=momento,
            updated_at=momento,
        )

        try:
            self.processos.add(processo)
            self._registrar_historico(
                processo=processo,
                acao=AcaoHistorico.PROCESSO_CRIADO,
                descricao=f"Processo criado para a RC {rc}.",
                usuario=usuario,
                status_anterior=None,
                status_novo=processo.status,
                agora=momento,
            )
            self.session.commit()
            return processo
        except IntegrityError as exc:
            self.session.rollback()
            raise RegraNegocioError(
                "Não foi possível cadastrar. Verifique se a RC já existe."
            ) from exc
        except Exception:
            self.session.rollback()
            raise

    def obter(self, referencia: str) -> Processo:
        value = referencia.strip().upper()
        processo = (
            self.processos.get_by_codigo(value)
            or self.processos.get_by_rc(value)
            or self.processos.get_by_pc(value)
        )
        if not processo:
            raise RegraNegocioError(f"Nenhum processo encontrado para '{referencia}'.")
        return processo

    def listar(
        self,
        *,
        status: StatusProcesso | None = None,
        fornecedor: str | None = None,
        tipo_servico: TipoServico | None = None,
        limit: int = 50,
    ):
        safe_limit = max(1, min(limit, 100))
        return self.processos.list(
            status=status,
            fornecedor=fornecedor,
            tipo_servico=tipo_servico,
            limit=safe_limit,
        )

    def editar(
        self,
        *,
        referencia: str,
        usuario: UsuarioOperacao,
        fornecedor: str | None = None,
        valor: str | int | float | Decimal | None = None,
        tipo_servico: TipoServico | None = None,
        observacao: str | None = None,
        agora: datetime | None = None,
    ) -> Processo:
        processo = self.obter(referencia)
        self._garantir_editavel(processo)
        mudancas: list[str] = []

        if fornecedor is not None:
            fornecedor_limpo = fornecedor.strip()
            if not fornecedor_limpo:
                raise RegraNegocioError("Fornecedor não pode ficar vazio.")
            if fornecedor_limpo != processo.fornecedor:
                mudancas.append("fornecedor")
                processo.fornecedor = fornecedor_limpo

        if valor is not None:
            novo_valor = parse_valor(valor)
            if novo_valor != processo.valor:
                mudancas.append("valor")
                processo.valor = novo_valor

        if tipo_servico is not None and tipo_servico != processo.tipo_servico:
            mudancas.append("tipo de serviço")
            processo.tipo_servico = tipo_servico

        if observacao is not None:
            nova_observacao = observacao.strip() or None
            if nova_observacao != processo.observacao:
                mudancas.append("observação")
                processo.observacao = nova_observacao

        if not mudancas:
            raise RegraNegocioError("Nenhuma alteração foi informada.")

        momento = agora or datetime.now(UTC)
        processo.atualizado_por_id = usuario.id
        processo.atualizado_por_nome = usuario.nome
        processo.updated_at = momento

        try:
            self.processos.save(processo)
            self._registrar_historico(
                processo=processo,
                acao=AcaoHistorico.PROCESSO_EDITADO,
                descricao="Campos alterados: " + ", ".join(mudancas) + ".",
                usuario=usuario,
                status_anterior=processo.status,
                status_novo=processo.status,
                agora=momento,
            )
            self.session.commit()
            return processo
        except Exception:
            self.session.rollback()
            raise

    def aprovar_rc(
        self,
        *,
        referencia: str,
        usuario: UsuarioOperacao,
        agora: datetime | None = None,
    ) -> Processo:
        processo = self.obter(referencia)
        if processo.status != StatusProcesso.AGUARDANDO_APROVACAO_RC:
            raise RegraNegocioError("Esta RC não está aguardando aprovação.")
        momento = agora or datetime.now(UTC)
        anterior = processo.status
        processo.status = StatusProcesso.AGUARDANDO_GERACAO_PC
        processo.data_aprovacao_rc = momento
        self._finalizar_transicao(
            processo,
            usuario,
            anterior,
            AcaoHistorico.RC_APROVADA,
            "RC aprovada.",
            momento,
        )
        return processo

    def registrar_pc(
        self,
        *,
        referencia: str,
        numero_pc: str,
        usuario: UsuarioOperacao,
        observacao: str | None = None,
        agora: datetime | None = None,
    ) -> Processo:
        processo = self.obter(referencia)
        if processo.status != StatusProcesso.AGUARDANDO_GERACAO_PC:
            raise RegraNegocioError("A RC precisa estar aprovada antes do registro da PC.")
        pc = _normalize_identifier(numero_pc, "PC")
        if self.processos.pc_exists(pc, exclude_id=processo.id):
            raise RegraNegocioError(f"A PC {pc} já está cadastrada.")
        momento = agora or datetime.now(UTC)
        anterior = processo.status
        processo.numero_pc = pc
        processo.status = StatusProcesso.PC_REGISTRADA
        processo.data_registro_pc = momento
        self._finalizar_transicao(
            processo,
            usuario,
            anterior,
            AcaoHistorico.PC_REGISTRADA,
            f"PC {pc} registrada."
            + (f" Observação: {observacao.strip()}" if observacao and observacao.strip() else ""),
            momento,
        )
        return processo

    def concluir(
        self,
        *,
        referencia: str,
        usuario: UsuarioOperacao,
        agora: datetime | None = None,
    ) -> Processo:
        processo = self.obter(referencia)
        if processo.status != StatusProcesso.PC_REGISTRADA or not processo.numero_pc:
            raise RegraNegocioError("O processo somente pode ser concluído após registrar a PC.")
        momento = agora or datetime.now(UTC)
        anterior = processo.status
        processo.status = StatusProcesso.CONCLUIDO
        processo.data_conclusao = momento
        self._finalizar_transicao(
            processo,
            usuario,
            anterior,
            AcaoHistorico.PROCESSO_CONCLUIDO,
            "Processo concluído.",
            momento,
        )
        return processo

    def cancelar(
        self,
        *,
        referencia: str,
        motivo: str,
        usuario: UsuarioOperacao,
        agora: datetime | None = None,
    ) -> Processo:
        processo = self.obter(referencia)
        if processo.status in {StatusProcesso.CONCLUIDO, StatusProcesso.CANCELADO}:
            raise RegraNegocioError("Processos concluídos ou cancelados não podem ser cancelados.")
        motivo_limpo = motivo.strip()
        if not motivo_limpo:
            raise RegraNegocioError("O motivo do cancelamento é obrigatório.")
        momento = agora or datetime.now(UTC)
        anterior = processo.status
        processo.status = StatusProcesso.CANCELADO
        processo.data_cancelamento = momento
        processo.motivo_cancelamento = motivo_limpo
        self._finalizar_transicao(
            processo,
            usuario,
            anterior,
            AcaoHistorico.PROCESSO_CANCELADO,
            f"Processo cancelado. Motivo: {motivo_limpo}",
            momento,
        )
        return processo

    def historico(self, referencia: str):
        processo = self.obter(referencia)
        return processo, self.historicos.list_by_processo(processo.id)

    def _gerar_codigo(self, year: int) -> str:
        prefix = f"PROC-{year}-"
        next_number = self.processos.count_codes_by_prefix(prefix) + 1
        while True:
            codigo = f"{prefix}{next_number:04d}"
            if not self.processos.get_by_codigo(codigo):
                return codigo
            next_number += 1

    def _garantir_editavel(self, processo: Processo) -> None:
        if processo.status in {StatusProcesso.CONCLUIDO, StatusProcesso.CANCELADO}:
            raise RegraNegocioError("Processos concluídos ou cancelados não podem ser editados.")

    def _registrar_historico(
        self,
        *,
        processo: Processo,
        acao: AcaoHistorico,
        descricao: str,
        usuario: UsuarioOperacao,
        status_anterior: StatusProcesso | None,
        status_novo: StatusProcesso | None,
        agora: datetime,
    ) -> None:
        self.historicos.add(
            HistoricoProcesso(
                processo_id=processo.id,
                acao=acao,
                status_anterior=status_anterior,
                status_novo=status_novo,
                descricao=descricao,
                usuario_id=usuario.id,
                usuario_nome=usuario.nome,
                data_hora=agora,
            )
        )

    def _finalizar_transicao(
        self,
        processo: Processo,
        usuario: UsuarioOperacao,
        anterior: StatusProcesso,
        acao: AcaoHistorico,
        descricao: str,
        momento: datetime,
    ) -> None:
        processo.atualizado_por_id = usuario.id
        processo.atualizado_por_nome = usuario.nome
        processo.updated_at = momento
        processo.status_atualizado_em = momento
        try:
            self.processos.save(processo)
            self._registrar_historico(
                processo=processo,
                acao=acao,
                descricao=descricao,
                usuario=usuario,
                status_anterior=anterior,
                status_novo=processo.status,
                agora=momento,
            )
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise RegraNegocioError("A operação gerou um dado duplicado.") from exc
        except Exception:
            self.session.rollback()
            raise
