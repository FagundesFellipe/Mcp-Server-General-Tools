"""Adaptador MCP e ACLs da consulta pública de faturas."""

from mcp_types import ToolAnnotations

from mcp_hub.errors import CategoriaResultado, ErroPublicoDeTool
from mcp_hub.observability import Observabilidade
from mcp_hub.server.strict_tool import TipoToolMCP, criar_tool_estrita
from mcp_hub.tools.invoices.application.consultar_fatura import (
    ConsultarFaturaUseCase,
    FalhaConsultaFatura,
    FaturaNaoEncontrada,
)
from mcp_hub.tools.invoices.contracts.internal import ConsultarFatura, FaturaInterna
from mcp_hub.tools.invoices.contracts.public import FaturaPublica
from mcp_hub.tools.invoices.mcp_adapter.acl_entrada import EntradaConsultarFaturaPorId

NOME_TOOL_CONSULTAR_FATURA = "consultar_fatura_por_id"
DESCRICAO_TOOL_CONSULTAR_FATURA = (
    "Consulta uma fatura fictícia pelo seu ID público; não altera dados. "
    "É somente leitura e idempotente. Aceita apenas fatura_id no formato "
    "FAT-AAAA-NNNN, com no máximo 13 caracteres após a normalização."
)


def criar_consultar_fatura_por_id_tool(
    caso_de_uso: ConsultarFaturaUseCase,
    observabilidade: Observabilidade | None = None,
) -> TipoToolMCP:
    """Cria a tool MCP com schemas estritos para sua fronteira pública."""

    def consultar_fatura_por_id(comando: ConsultarFatura) -> FaturaPublica:
        """Executa a consulta já convertida para o comando interno permitido."""
        try:
            fatura = caso_de_uso.executar(comando)
        except FaturaNaoEncontrada as error:
            raise ErroPublicoDeTool(CategoriaResultado.NAO_ENCONTRADO) from error
        except FalhaConsultaFatura as error:
            raise ErroPublicoDeTool(CategoriaResultado.INDISPONIVEL) from error
        return converter_para_saida_publica(fatura)

    return criar_tool_estrita(
        consultar_fatura_por_id,
        nome=NOME_TOOL_CONSULTAR_FATURA,
        descricao=DESCRICAO_TOOL_CONSULTAR_FATURA,
        anotacoes=ToolAnnotations(
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
        modelo_entrada=EntradaConsultarFaturaPorId,
        modelo_saida=FaturaPublica,
        observabilidade=observabilidade,
    )


def converter_para_saida_publica(fatura: FaturaInterna) -> FaturaPublica:
    """Aplica uma allowlist e valida a resposta antes de expô-la ao agente."""
    return FaturaPublica.model_validate(
        {
            "fatura_id": fatura.fatura_id_publico,
            "status": fatura.status,
            "valor": fatura.valor,
            "moeda": fatura.moeda,
            "vencimento": fatura.vencimento,
            "resumo": fatura.resumo,
        },
        strict=True,
    )
