"""Atributos seguros que complementam os spans automáticos do SDK MCP."""

from opentelemetry import trace

from mcp_hub.errors import CategoriaResultado


def registrar_atributos_da_chamada(
    *,
    request_id: str,
    nome_tool: str,
    categoria: CategoriaResultado,
) -> None:
    """Adiciona somente correlação e resultado ao span ativo, quando houver um."""
    span = trace.get_current_span()
    if not span.get_span_context().is_valid:
        return
    span.set_attribute("mcp.template.request_id", request_id)
    span.set_attribute("mcp.template.tool_name", nome_tool)
    span.set_attribute("mcp.template.result_category", categoria.value)


def registrar_atributos_do_componente(
    *,
    request_id: str,
    nome_tool: str,
    nome_componente: str,
    status: str,
) -> None:
    """Relaciona um componente interno à mesma chamada sem incluir dados de negócio."""
    span = trace.get_current_span()
    if not span.get_span_context().is_valid:
        return
    span.set_attribute("mcp.template.request_id", request_id)
    span.set_attribute("mcp.template.tool_name", nome_tool)
    span.set_attribute("mcp.template.component_name", nome_componente)
    span.set_attribute("mcp.template.component_status", status)
