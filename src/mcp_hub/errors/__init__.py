"""Tratamento de erros e tradução para categorias públicas."""

from mcp_hub.errors.public_errors import (
    CategoriaResultado,
    ErroPublicoDeTool,
    classificar_erro,
    mensagem_publica,
)

__all__ = [
    "CategoriaResultado",
    "ErroPublicoDeTool",
    "classificar_erro",
    "mensagem_publica",
]
