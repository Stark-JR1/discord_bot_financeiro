from __future__ import annotations


class PlannerError(Exception):
    """Erro base da aplicação."""


class ExternalServiceError(PlannerError):
    """Falha ao interagir com serviço externo, como Discord."""


class ResourceNotFoundError(PlannerError):
    """Recurso configurado não foi encontrado."""
