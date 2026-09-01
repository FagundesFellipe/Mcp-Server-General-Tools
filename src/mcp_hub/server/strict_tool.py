"""Compatibilidade concentrada para tools MCP com schema de entrada estrito."""

from collections.abc import Callable
from typing import Any

from mcp.server.mcpserver.tools import Tool
from mcp.server.mcpserver.utilities.func_metadata import ArgModelBase, FuncMetadata
from mcp_types import ToolAnnotations
from pydantic import BaseModel

TipoToolMCP = Tool


def criar_tool_estrita(
    funcao: Callable[..., Any],
    *,
    nome: str,
    descricao: str,
    anotacoes: ToolAnnotations,
    modelo_entrada: type[ArgModelBase],
    modelo_saida: type[BaseModel],
) -> Tool:
    """Cria uma tool com validação de campos extras antes de executar a função."""
    tool = Tool.from_function(
        funcao,
        name=nome,
        description=descricao,
        annotations=anotacoes,
        structured_output=True,
    )
    tool.fn_metadata = FuncMetadata(
        arg_model=modelo_entrada,
        output_model=modelo_saida,
    )
    tool.parameters = modelo_entrada.model_json_schema()
    return tool
