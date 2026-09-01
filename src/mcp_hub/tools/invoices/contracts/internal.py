"""Contratos internos do exemplo de consulta de faturas."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class ConsultarFatura:
    """Representa a intenção interna de consultar uma fatura pública."""

    fatura_id_publico: str


@dataclass(frozen=True)
class FaturaInterna:
    """Representa os dados completos disponíveis somente no domínio interno."""

    id_interno: str
    fatura_id_publico: str
    status: str
    valor: Decimal
    moeda: str
    vencimento: date
    resumo: str
    token_pagamento: str
    notas_privadas: str
    dados_auditoria: str
