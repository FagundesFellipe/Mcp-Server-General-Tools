"""Testes de contrato das ACLs da tool de consulta de faturas."""

import asyncio
from dataclasses import replace

import pytest
from mcp.client import Client
from mcp.server import MCPServer
from pydantic import ValidationError

from mcp_hub.config import Settings
from mcp_hub.server import create_mcp_server
from mcp_hub.tools.invoices.application import ConsultarFaturaUseCase
from mcp_hub.tools.invoices.application.consultar_fatura import (
    FalhaConsultaFatura,
    FaturaNaoEncontrada,
)
from mcp_hub.tools.invoices.infrastructure import RepositorioFaturasEmMemoria
from mcp_hub.tools.invoices.mcp_adapter.acl_entrada import EntradaConsultarFaturaPorId
from mcp_hub.tools.invoices.mcp_adapter.consultar_fatura_tool import (
    DESCRICAO_TOOL_CONSULTAR_FATURA,
    NOME_TOOL_CONSULTAR_FATURA,
    converter_para_saida_publica,
    criar_consultar_fatura_por_id_tool,
)


def test_acl_de_entrada_normaliza_e_cria_comando_interno() -> None:
    """A ACL aceita apenas o formato público e converte-o para o comando correto."""
    entrada = EntradaConsultarFaturaPorId.model_validate(
        {"fatura_id": "  fat-2026-0001  "}
    )

    assert entrada.para_comando().fatura_id_publico == "FAT-2026-0001"


@pytest.mark.parametrize(
    "entrada",
    [
        {},
        {"fatura_id": ""},
        {"fatura_id": "FAT-2026-00001"},
        {"fatura_id": "FAT-2026-00A1"},
        {"fatura_id": "ＦＡＴ－２０２６－０００１"},
        {"fatura_id": 20260001},
        {"fatura_id": "FAT-2026-0001", "status": "PAGA"},
        {"fatura_id": "FAT-2026-0001" + (" " * 65)},
    ],
)
def test_acl_de_entrada_bloqueia_dados_invalidos(entrada: dict[str, object]) -> None:
    """A ACL recusa ausência, tipos errados, excesso e campos não previstos."""
    with pytest.raises(ValidationError):
        EntradaConsultarFaturaPorId.model_validate(entrada)


def test_caso_de_uso_distingue_fatura_ausente_de_falha_tecnica() -> None:
    """A aplicação não confunde ausência de dado com indisponibilidade da fonte."""
    comando = EntradaConsultarFaturaPorId.model_validate(
        {"fatura_id": "FAT-2026-9999"}
    ).para_comando()

    with pytest.raises(FaturaNaoEncontrada):
        ConsultarFaturaUseCase(RepositorioFaturasEmMemoria()).executar(comando)

    with pytest.raises(FalhaConsultaFatura):
        ConsultarFaturaUseCase(
            RepositorioFaturasEmMemoria(falhar_ao_consultar=True)
        ).executar(comando)


def test_acl_de_saida_expoe_somente_a_allowlist_publica() -> None:
    """A ACL remove todos os campos sensíveis presentes na entidade interna."""
    fatura = RepositorioFaturasEmMemoria().buscar_por_id_publico("FAT-2026-0001")
    assert fatura is not None

    saida = converter_para_saida_publica(fatura).model_dump(mode="json")

    assert saida == {
        "fatura_id": "FAT-2026-0001",
        "status": "ABERTA",
        "valor": "1250.00",
        "moeda": "BRL",
        "vencimento": "2026-09-30",
        "resumo": "Mensalidade do plano empresarial.",
    }
    campos_privados = {
        "id_interno",
        "token_pagamento",
        "notas_privadas",
        "dados_auditoria",
    }
    assert not campos_privados & saida.keys()


def test_acl_de_saida_bloqueia_entidade_interna_incompativel() -> None:
    """A saída não devolve uma fatura cujo estado não pertence ao contrato público."""
    fatura = RepositorioFaturasEmMemoria().buscar_por_id_publico("FAT-2026-0001")
    assert fatura is not None

    with pytest.raises(ValidationError):
        converter_para_saida_publica(replace(fatura, status="EM_REVISAO"))


def test_catalogo_publica_schema_estrito_e_metadados_de_leitura() -> None:
    """O catálogo MCP descreve uma única entrada e uma saída pública estável."""
    tool = asyncio.run(create_mcp_server(Settings()).list_tools())[0]

    assert tool.name == NOME_TOOL_CONSULTAR_FATURA
    assert tool.description == DESCRICAO_TOOL_CONSULTAR_FATURA
    assert tool.annotations is not None
    assert tool.annotations.read_only_hint is True
    assert tool.annotations.idempotent_hint is True
    assert tool.input_schema["additionalProperties"] is False
    assert set(tool.input_schema["properties"]) == {"fatura_id"}
    assert set(tool.output_schema["properties"]) == {
        "fatura_id",
        "status",
        "valor",
        "moeda",
        "vencimento",
        "resumo",
    }


def test_protocolo_mcp_aplica_acl_e_retorna_saida_estruturada() -> None:
    """O cliente MCP recebe a resposta validada e falhas públicas acionáveis."""

    async def exercitar_protocolo() -> tuple[dict[str, object], str, str]:
        async with Client(create_mcp_server(Settings()), mode="legacy") as client:
            sucesso = await client.call_tool(
                NOME_TOOL_CONSULTAR_FATURA,
                {"fatura_id": "fat-2026-0001"},
            )
            nao_encontrada = await client.call_tool(
                NOME_TOOL_CONSULTAR_FATURA,
                {"fatura_id": "FAT-2026-9999"},
            )
            campo_extra = await client.call_tool(
                NOME_TOOL_CONSULTAR_FATURA,
                {"fatura_id": "FAT-2026-0001", "token_pagamento": "tentativa"},
            )
            assert sucesso.structured_content is not None
            assert nao_encontrada.is_error is True
            assert campo_extra.is_error is True
            return (
                sucesso.structured_content,
                nao_encontrada.content[0].text,
                campo_extra.content[0].text,
            )

    sucesso, erro_nao_encontrada, erro_campo_extra = asyncio.run(exercitar_protocolo())

    assert sucesso["fatura_id"] == "FAT-2026-0001"
    assert set(sucesso) == {
        "fatura_id",
        "status",
        "valor",
        "moeda",
        "vencimento",
        "resumo",
    }
    assert "FATURA_NAO_ENCONTRADA" in erro_nao_encontrada
    assert "ENTRADA_INVALIDA" in erro_campo_extra


def test_protocolo_mcp_converte_falha_tecnica_em_erro_publico() -> None:
    """A tool não expõe a falha da infraestrutura pela fronteira MCP."""

    async def consultar_com_falha_tecnica() -> str:
        caso_de_uso = ConsultarFaturaUseCase(
            RepositorioFaturasEmMemoria(falhar_ao_consultar=True)
        )
        server = MCPServer(tools=[criar_consultar_fatura_por_id_tool(caso_de_uso)])
        async with Client(server, mode="legacy") as client:
            resultado = await client.call_tool(
                NOME_TOOL_CONSULTAR_FATURA,
                {"fatura_id": "FAT-2026-0001"},
            )
            assert resultado.is_error is True
            return resultado.content[0].text

    assert "CONSULTA_INDISPONIVEL" in asyncio.run(consultar_com_falha_tecnica())
