"""Raiz de composição do servidor MCP e do seu transporte HTTP local."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Mount, Route

from mcp_hub.config import Settings
from mcp_hub.observability import Observabilidade
from mcp_hub.resources.greeting import register_greeting_resource
from mcp_hub.tools.invoices.application import ConsultarFaturaUseCase
from mcp_hub.tools.invoices.infrastructure import RepositorioFaturasEmMemoria
from mcp_hub.tools.invoices.mcp_adapter import criar_consultar_fatura_por_id_tool


def create_mcp_server(
    settings: Settings,
    observabilidade: Observabilidade | None = None,
) -> MCPServer:
    """Construir o servidor MCP e registrar suas capacidades públicas."""
    observabilidade_compartilhada = observabilidade or Observabilidade()
    mcp = MCPServer(
        name="General_Tools_MCP",
        version="1.0.0",
        description=(
            "MCP Server stateless HTTP para registro de tools que são usadas "
            "frequentemente em meus agentes. LangChain"
        ),
        log_level=settings.log_level,
        tools=[
            criar_consultar_fatura_por_id_tool(
                ConsultarFaturaUseCase(RepositorioFaturasEmMemoria()),
                observabilidade_compartilhada,
            )
        ],
    )

    @mcp.custom_route("/health", methods=["GET"], include_in_schema=False)
    async def health_check(request: Request) -> Response:
        return JSONResponse({"status": "ok"})

    register_greeting_resource(mcp)
    return mcp


def create_asgi_app(settings: Settings) -> Starlette:
    """Cria o host ASGI responsável pelo ciclo de vida do gerenciador de sessões MCP."""
    observabilidade = Observabilidade()
    mcp = create_mcp_server(settings, observabilidade)

    @asynccontextmanager
    async def lifespan(_: Starlette) -> AsyncIterator[None]:
        async with mcp.session_manager.run():
            yield

    mcp_app = mcp.streamable_http_app(
        transport_security=_transport_security(settings),
    )
    rotas = [Mount("/", app=mcp_app)]
    if settings.environment != "production":
        rotas.insert(0, Route("/observability/metrics", _metricas, methods=["GET"]))
    app = Starlette(routes=rotas, lifespan=lifespan)
    app.state.mcp = mcp
    app.state.observabilidade = observabilidade
    return app


async def _metricas(request: Request) -> Response:
    """Expõe métricas em memória somente para demonstrar a camada do template."""
    observabilidade: Observabilidade = request.app.state.observabilidade
    return JSONResponse(observabilidade.metricas.snapshot())


def _transport_security(settings: Settings) -> TransportSecuritySettings:
    """Habilita as verificações de DNS-rebinding apenas no deploy de produção."""
    is_production = settings.environment == "production"
    return TransportSecuritySettings(
        enable_dns_rebinding_protection=is_production,
        allowed_hosts=settings.allowed_hosts,
        allowed_origins=settings.allowed_origins,
    )
