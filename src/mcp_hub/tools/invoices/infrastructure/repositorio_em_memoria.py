"""Fonte determinística em memória usada apenas pelo exemplo de faturas."""

from datetime import date
from decimal import Decimal

from mcp_hub.observability import medir_dependencia, observar_componente
from mcp_hub.tools.invoices.application.ports import FalhaTecnicaRepositorioFaturas
from mcp_hub.tools.invoices.contracts.internal import FaturaInterna


class RepositorioFaturasEmMemoria:
    """Fornece faturas previsíveis sem conectar a uma fonte externa."""

    def __init__(self, falhar_ao_consultar: bool = False) -> None:
        """Permite simular indisponibilidade técnica nos testes de contrato."""
        self._falhar_ao_consultar = falhar_ao_consultar
        self._faturas = {
            "FAT-2026-0001": FaturaInterna(
                id_interno="invoice_internal_001",
                fatura_id_publico="FAT-2026-0001",
                status="ABERTA",
                valor=Decimal("1250.00"),
                moeda="BRL",
                vencimento=date(2026, 9, 30),
                resumo="Mensalidade do plano empresarial.",
                token_pagamento="pay_secret_001",
                notas_privadas="Cliente solicitou contato por telefone.",
                dados_auditoria="criada_por=sistema; evento=seed",
            ),
            "FAT-2026-0002": FaturaInterna(
                id_interno="invoice_internal_002",
                fatura_id_publico="FAT-2026-0002",
                status="PAGA",
                valor=Decimal("99.90"),
                moeda="BRL",
                vencimento=date(2026, 8, 10),
                resumo="Assinatura mensal.",
                token_pagamento="pay_secret_002",
                notas_privadas="Pagamento conciliado manualmente.",
                dados_auditoria="criada_por=sistema; evento=seed",
            ),
        }

    def buscar_por_id_publico(self, fatura_id_publico: str) -> FaturaInterna | None:
        """Retorna a fatura previsível ou simula uma falha da infraestrutura."""
        with observar_componente("repositorio.faturas_em_memoria"):
            with medir_dependencia("repositorio_faturas_em_memoria"):
                if self._falhar_ao_consultar:
                    raise FalhaTecnicaRepositorioFaturas
                return self._faturas.get(fatura_id_publico)
