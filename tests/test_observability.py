"""Testes da trilha observável e segura do template MCP."""

import asyncio
import json
from pathlib import Path

import structlog
from mcp.client import Client
from mcp.server import MCPServer
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from mcp_hub.config import Settings
from mcp_hub.errors import CategoriaResultado
from mcp_hub.observability import Observabilidade, configurar_logs_json
from mcp_hub.server import create_asgi_app, create_mcp_server
from mcp_hub.tools.invoices.mcp_adapter import criar_consultar_fatura_por_id_tool


def test_tool_registra_logs_metricas_e_categorias_sem_vazar_dados(
    tmp_path: Path,
) -> None:
    """O template deixa visível o diagnóstico de sucesso e falha sem a entrada."""
    caminho_log = configurar_logs_json(tmp_path, "INFO")
    observabilidade = Observabilidade()
    structlog.get_logger("teste").info(
        "evento_nao_planejado",
        context={"authorization": "Bearer leaked"},
        detail="token=leaked",
        payload={"fatura_id": "FAT-2026-0001"},
    )

    class CasoDeUsoComFalhaInterna:
        """Simula uma falha desconhecida sem depender de uma integração real."""

        def executar(self, _: object) -> object:
            """Falha com detalhe que nunca deve chegar ao log ou ao cliente."""
            raise RuntimeError("token_pagamento=pay_secret_001")

    async def executar_cenarios() -> list[str]:
        resultado: list[str] = []
        server = create_mcp_server(Settings(), observabilidade)
        async with Client(server, mode="legacy") as client:
            sucesso = await client.call_tool(
                "consultar_fatura_por_id", {"fatura_id": "FAT-2026-0001"}
            )
            nao_encontrada = await client.call_tool(
                "consultar_fatura_por_id", {"fatura_id": "FAT-2026-9999"}
            )
            entrada_invalida = await client.call_tool(
                "consultar_fatura_por_id",
                {"fatura_id": "FAT-2026-0001", "token_pagamento": "pay_secret_001"},
            )
            assert sucesso.is_error is False
            assert nao_encontrada.is_error is True
            assert entrada_invalida.is_error is True
            resultado.extend(
                [
                    nao_encontrada.content[0].text,
                    entrada_invalida.content[0].text,
                ]
            )

        server_com_falha = MCPServer(
            tools=[
                criar_consultar_fatura_por_id_tool(
                    CasoDeUsoComFalhaInterna(),  # type: ignore[arg-type]
                    observabilidade,
                )
            ]
        )
        async with Client(server_com_falha, mode="legacy") as client:
            falha_interna = await client.call_tool(
                "consultar_fatura_por_id", {"fatura_id": "FAT-2026-0001"}
            )
            assert falha_interna.is_error is True
            resultado.append(falha_interna.content[0].text)
        return resultado

    respostas = asyncio.run(executar_cenarios())
    metricas = observabilidade.metricas.snapshot()
    registros = [json.loads(linha) for linha in caminho_log.read_text().splitlines()]
    registros_finais = [
        registro for registro in registros if registro["event"] == "tool_call_finished"
    ]

    assert "FATURA_NAO_ENCONTRADA" in respostas[0]
    assert "ENTRADA_INVALIDA" in respostas[1]
    assert respostas[2] == "ERRO_INTERNO: a tool não pôde concluir a operação agora."
    assert metricas["tools"]["consultar_fatura_por_id"]["chamadas"]["quantidade"] == 4
    assert metricas["tools"]["consultar_fatura_por_id"]["resultados"] == {
        "sucesso": 1,
        "nao_encontrado": 1,
        "validacao": 1,
        "interno": 1,
    }
    assert metricas["dependencias"]["repositorio_faturas_em_memoria"]["quantidade"] == 2
    assert {registro["result_category"] for registro in registros_finais} == {
        "sucesso",
        "nao_encontrado",
        "validacao",
        "interno",
    }
    assert all(len(registro["request_id"]) == 32 for registro in registros_finais)
    request_id_sucesso = next(
        registro["request_id"]
        for registro in registros_finais
        if registro["result_category"] == "sucesso"
    )
    componentes_sucesso = [
        registro
        for registro in registros
        if registro["event"] == "component_finished"
        and registro["request_id"] == request_id_sucesso
    ]
    assert {registro["component_name"] for registro in componentes_sucesso} == {
        "caso_de_uso.consultar_fatura",
        "repositorio.faturas_em_memoria",
    }
    assert {registro["component_status"] for registro in componentes_sucesso} == {
        "sucesso"
    }
    conteudo_log = caminho_log.read_text()
    assert "FAT-2026" not in conteudo_log
    assert "token_pagamento" not in conteudo_log
    assert "pay_secret_001" not in conteudo_log
    assert "authorization" not in conteudo_log
    assert "Bearer leaked" not in conteudo_log


def test_sdk_cria_span_automatico_e_recebe_atributos_seguros() -> None:
    """O span automático mantém correlação e não recebe conteúdo da tool."""
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    trace.set_tracer_provider(provider)

    async def chamar_tool() -> None:
        async with Client(create_mcp_server(Settings()), mode="legacy") as client:
            await client.call_tool(
                "consultar_fatura_por_id", {"fatura_id": "FAT-2026-0001"}
            )

    asyncio.run(chamar_tool())
    spans = exporter.get_finished_spans()
    span_da_tool = next(span for span in spans if span.name.startswith("tools/call"))
    atributos = dict(span_da_tool.attributes)

    assert atributos["gen_ai.tool.name"] == "consultar_fatura_por_id"
    assert atributos["mcp.template.tool_name"] == "consultar_fatura_por_id"
    assert atributos["mcp.template.result_category"] == CategoriaResultado.SUCESSO
    assert len(atributos["mcp.template.request_id"]) == 32
    assert "FAT-2026-0001" not in str(atributos)
    spans_componentes = {
        span.name: dict(span.attributes)
        for span in spans
        if span.name.startswith("mcp.template.")
    }
    assert (
        spans_componentes["mcp.template.caso_de_uso.consultar_fatura"][
            "mcp.template.request_id"
        ]
        == atributos["mcp.template.request_id"]
    )
    assert (
        spans_componentes["mcp.template.repositorio.faturas_em_memoria"][
            "mcp.template.request_id"
        ]
        == atributos["mcp.template.request_id"]
    )


def test_metricas_demonstrativas_nao_expoem_rota_em_producao() -> None:
    """A visualização didática fica local, sem ampliar a superfície de produção."""
    app_local = create_asgi_app(Settings())
    app_producao = create_asgi_app(
        Settings(
            ENVIRONMENT="production",
            MCP_ALLOWED_HOSTS="mcp.example.com",
        )
    )

    caminhos_locais = {rota.path for rota in app_local.routes}
    caminhos_producao = {rota.path for rota in app_producao.routes}

    assert "/observability/metrics" in caminhos_locais
    assert "/observability/metrics" not in caminhos_producao
