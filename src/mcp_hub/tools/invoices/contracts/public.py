"""Contratos públicos estáveis da tool de consulta de faturas."""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictStr,
    StringConstraints,
)

FORMATO_FATURA_ID = r"^FAT-[0-9]{4}-[0-9]{4}$"


class FaturaPublica(BaseModel):
    """Representa a resposta pública mínima e estável da tool."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    fatura_id: Annotated[StrictStr, StringConstraints(pattern=FORMATO_FATURA_ID)]
    status: Literal["ABERTA", "PAGA", "VENCIDA"]
    valor: Annotated[Decimal, Field(max_digits=12, decimal_places=2)]
    moeda: Annotated[StrictStr, StringConstraints(pattern=r"^[A-Z]{3}$")]
    vencimento: date
    resumo: Annotated[StrictStr, StringConstraints(min_length=1, max_length=140)]
