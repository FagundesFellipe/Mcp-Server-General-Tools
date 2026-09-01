"""Portas de aplicação para consultar faturas."""

from typing import Protocol

from mcp_hub.tools.invoices.contracts.internal import FaturaInterna


class FalhaTecnicaRepositorioFaturas(Exception):
    """Indica uma indisponibilidade técnica na fonte de faturas."""


class RepositorioFaturas(Protocol):
    """Define a dependência de leitura de faturas para o caso de uso."""

    def buscar_por_id_publico(self, fatura_id_publico: str) -> FaturaInterna | None:
        """Obtém uma fatura ou informa que o identificador não existe."""
