"""ACL de entrada da tool MCP de consulta de faturas."""

from typing import Annotated

from mcp.server.mcpserver.utilities.func_metadata import ArgModelBase
from pydantic import ConfigDict, Field, StrictStr, StringConstraints, field_validator

from mcp_hub.tools.invoices.contracts.internal import ConsultarFatura
from mcp_hub.tools.invoices.contracts.public import FORMATO_FATURA_ID

TAMANHO_MAXIMO_ENTRADA_BRUTA = 64


class EntradaConsultarFaturaPorId(ArgModelBase):
    """Valida e converte a fronteira pública da consulta em comando interno."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    fatura_id: Annotated[
        StrictStr,
        StringConstraints(
            min_length=13,
            max_length=13,
            pattern=FORMATO_FATURA_ID,
        ),
        Field(
            description=(
                "ID público no formato FAT-AAAA-NNNN. Aceita espaços externos e "
                "letras minúsculas, que são normalizados. Exemplos: FAT-2026-0001, "
                "fat-2026-0002."
            ),
            examples=["FAT-2026-0001", "fat-2026-0002"],
        ),
    ]

    @field_validator("fatura_id", mode="before")
    @classmethod
    def normalizar_fatura_id(cls, value: object) -> object:
        """Padroniza somente espaços externos e caixa do identificador textual."""
        if not isinstance(value, str):
            return value
        if len(value) > TAMANHO_MAXIMO_ENTRADA_BRUTA:
            raise ValueError(
                "O identificador público excede o tamanho máximo permitido."
            )
        return value.strip().upper()

    def para_comando(self) -> ConsultarFatura:
        """Cria o comando interno sem expor a representação pública à aplicação."""
        return ConsultarFatura(fatura_id_publico=self.fatura_id)

    def model_dump_one_level(self) -> dict[str, ConsultarFatura]:
        """Entrega ao adaptador somente o comando interno já validado."""
        return {"comando": self.para_comando()}
