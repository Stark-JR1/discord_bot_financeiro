from __future__ import annotations

from enum import StrEnum


class StatusProcesso(StrEnum):
    AGUARDANDO_APROVACAO_RC = "AGUARDANDO_APROVACAO_RC"
    AGUARDANDO_GERACAO_PC = "AGUARDANDO_GERACAO_PC"
    PC_REGISTRADA = "PC_REGISTRADA"
    CONCLUIDO = "CONCLUIDO"
    CANCELADO = "CANCELADO"

    @property
    def descricao(self) -> str:
        return {
            self.AGUARDANDO_APROVACAO_RC: "Aguardando aprovação da RC",
            self.AGUARDANDO_GERACAO_PC: "Aguardando geração da PC",
            self.PC_REGISTRADA: "PC registrada",
            self.CONCLUIDO: "Concluído",
            self.CANCELADO: "Cancelado",
        }[self]


class TipoServico(StrEnum):
    HOTEL = "HOTEL"
    RESTAURANTE = "RESTAURANTE"
    GRAFICA = "GRAFICA"
    ALOJAMENTO = "ALOJAMENTO"
    LOCACAO = "LOCACAO"
    SERVICO = "SERVICO"
    OUTROS = "OUTROS"

    @property
    def descricao(self) -> str:
        return self.value.replace("_", " ").title()


class AcaoHistorico(StrEnum):
    PROCESSO_CRIADO = "PROCESSO_CRIADO"
    PROCESSO_EDITADO = "PROCESSO_EDITADO"
    RC_APROVADA = "RC_APROVADA"
    PC_REGISTRADA = "PC_REGISTRADA"
    PROCESSO_CONCLUIDO = "PROCESSO_CONCLUIDO"
    PROCESSO_CANCELADO = "PROCESSO_CANCELADO"
    ALERTA_ENVIADO = "ALERTA_ENVIADO"
