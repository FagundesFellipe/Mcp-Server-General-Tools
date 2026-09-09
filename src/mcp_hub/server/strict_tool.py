"""Compatibilidade concentrada para tools MCP com schema de entrada estrito."""

from collections.abc import Callable
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.mcpserver.tools import Tool
from mcp.server.mcpserver.utilities.func_metadata import ArgModelBase, FuncMetadata
from mcp_types import ToolAnnotations
from pydantic import BaseModel, PrivateAttr

from mcp_hub.errors import CategoriaResultado, classificar_erro, mensagem_publica
from mcp_hub.observability import Observabilidade

TipoToolMCP = Tool


class ToolObservada(Tool):
    """Encapsula a execução do SDK para observar inclusive falhas de validação."""

    _observabilidade: Observabilidade = PrivateAttr()

    def definir_observabilidade(self, observabilidade: Observabilidade) -> None:
        """Associa a instância compartilhada de observabilidade à tool criada."""
        self._observabilidade = observabilidade

    async def run(self, *args: Any, **kwargs: Any) -> Any:
        """Executa o comportamento do SDK e publica uma categoria segura ao final."""
        with self._observabilidade.observar_tool(self.name) as chamada:
            try:
                resultado = await super().run(*args, **kwargs)
            except Exception as error:
                categoria = classificar_erro(error)
                chamada.concluir(categoria)
                raise ToolError(mensagem_publica(categoria)) from error
            chamada.concluir(CategoriaResultado.SUCESSO)
            return resultado


def criar_tool_estrita(
    funcao: Callable[..., Any],
    *,
    nome: str,
    descricao: str,
    anotacoes: ToolAnnotations,
    modelo_entrada: type[ArgModelBase],
    modelo_saida: type[BaseModel],
    observabilidade: Observabilidade | None = None,
) -> Tool:
    """Cria uma tool com validação de campos extras antes de executar a função."""
    tool = ToolObservada.from_function(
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
    tool.definir_observabilidade(observabilidade or Observabilidade())
    return tool
