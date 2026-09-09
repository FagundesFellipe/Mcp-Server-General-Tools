"""Taxonomia estável de falhas públicas das ferramentas MCP."""

from enum import StrEnum

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import ValidationError


class CategoriaResultado(StrEnum):
    """Classifica resultados para respostas, logs, métricas e tracing seguros."""

    SUCESSO = "sucesso"
    VALIDACAO = "validacao"
    NAO_AUTORIZADO = "nao_autorizado"
    NAO_ENCONTRADO = "nao_encontrado"
    CONFLITO = "conflito"
    INDISPONIVEL = "indisponivel"
    INTERNO = "interno"


_MENSAGENS_PUBLICAS = {
    CategoriaResultado.VALIDACAO: (
        "ENTRADA_INVALIDA: corrija os argumentos da tool e tente novamente."
    ),
    CategoriaResultado.NAO_AUTORIZADO: (
        "NAO_AUTORIZADO: a credencial atual não pode executar esta tool."
    ),
    CategoriaResultado.NAO_ENCONTRADO: (
        "FATURA_NAO_ENCONTRADA: verifique o fatura_id informado."
    ),
    CategoriaResultado.CONFLITO: (
        "CONFLITO: o estado atual impede a execução desta tool."
    ),
    CategoriaResultado.INDISPONIVEL: (
        "CONSULTA_INDISPONIVEL: tente novamente mais tarde."
    ),
    CategoriaResultado.INTERNO: (
        "ERRO_INTERNO: a tool não pôde concluir a operação agora."
    ),
}


class ErroPublicoDeTool(ToolError):
    """Carrega uma categoria pública sem expor detalhes técnicos ao cliente MCP."""

    def __init__(self, categoria: CategoriaResultado) -> None:
        """Cria a resposta pública correspondente à categoria informada."""
        self.categoria = categoria
        super().__init__(mensagem_publica(categoria))


def mensagem_publica(categoria: CategoriaResultado) -> str:
    """Retorna uma mensagem acionável que não inclui exceções ou dados de entrada."""
    return _MENSAGENS_PUBLICAS[categoria]


def classificar_erro(error: BaseException) -> CategoriaResultado:
    """Encontra uma categoria conhecida na cadeia de causas de uma exceção."""
    for causa in _cadeia_de_causas(error):
        if isinstance(causa, ErroPublicoDeTool):
            return causa.categoria
        if isinstance(causa, ValidationError):
            return CategoriaResultado.VALIDACAO
    return CategoriaResultado.INTERNO


def _cadeia_de_causas(error: BaseException) -> list[BaseException]:
    """Percorre causas encadeadas com limite para evitar ciclos acidentais."""
    causas: list[BaseException] = []
    atual: BaseException | None = error
    while atual is not None and len(causas) < 10:
        causas.append(atual)
        atual = atual.__cause__
    return causas
