"""Correlação ponta a ponta de chamadas de tool, métricas e logs seguros."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from time import perf_counter
from uuid import uuid4

import structlog
from opentelemetry import trace

from mcp_hub.errors import CategoriaResultado
from mcp_hub.observability.metrics import MetricasOperacionais
from mcp_hub.observability.tracing import (
    registrar_atributos_da_chamada,
    registrar_atributos_do_componente,
)

_chamada_atual: ContextVar["ChamadaEmCurso | None"] = ContextVar(
    "chamada_atual",
    default=None,
)


@dataclass
class ChamadaObservada:
    """Representa o estado mínimo de uma única execução de tool."""

    request_id: str
    nome_tool: str
    categoria: CategoriaResultado = CategoriaResultado.INTERNO

    def concluir(self, categoria: CategoriaResultado) -> None:
        """Define o resultado que será publicado ao fim da chamada."""
        self.categoria = categoria


@dataclass(frozen=True)
class ChamadaEmCurso:
    """Une a correlação da tool às métricas compartilhadas dos componentes internos."""

    observabilidade: "Observabilidade"
    chamada: ChamadaObservada


class Observabilidade:
    """Coordena logs, métricas e trace sem conhecer regras das ferramentas."""

    def __init__(self, metricas: MetricasOperacionais | None = None) -> None:
        """Recebe métricas injetáveis para tornar contratos simples de testar."""
        self.metricas = metricas or MetricasOperacionais()
        self._logger = structlog.get_logger("mcp_hub.observability")

    @contextmanager
    def observar_tool(self, nome_tool: str) -> Iterator[ChamadaObservada]:
        """Cria uma correlação e registra o resultado final de uma chamada MCP."""
        chamada = ChamadaObservada(request_id=uuid4().hex, nome_tool=nome_tool)
        inicio = perf_counter()
        token = _chamada_atual.set(ChamadaEmCurso(self, chamada))
        self._registrar_inicio(chamada)
        try:
            yield chamada
        finally:
            self._registrar_fim(chamada, inicio)
            _chamada_atual.reset(token)

    def _registrar_inicio(self, chamada: ChamadaObservada) -> None:
        """Emite o evento inicial e adiciona a correlação ao span ativo."""
        registrar_atributos_da_chamada(
            request_id=chamada.request_id,
            nome_tool=chamada.nome_tool,
            categoria=chamada.categoria,
        )
        self._logger.info(
            "tool_call_started",
            request_id=chamada.request_id,
            tool_name=chamada.nome_tool,
        )

    def _registrar_fim(self, chamada: ChamadaObservada, inicio: float) -> None:
        """Registra duração e categoria sem incluir entrada, saída ou exceção."""
        duracao_ms = (perf_counter() - inicio) * 1000
        self.metricas.registrar_tool(chamada.nome_tool, chamada.categoria, duracao_ms)
        registrar_atributos_da_chamada(
            request_id=chamada.request_id,
            nome_tool=chamada.nome_tool,
            categoria=chamada.categoria,
        )
        self._logger.info(
            "tool_call_finished",
            request_id=chamada.request_id,
            tool_name=chamada.nome_tool,
            result_category=chamada.categoria.value,
            duration_ms=round(duracao_ms, 3),
        )


@contextmanager
def medir_dependencia(nome: str) -> Iterator[None]:
    """Mede uma dependência da chamada em curso, se houver observabilidade ativa."""
    inicio = perf_counter()
    try:
        yield
    finally:
        chamada_em_curso = _chamada_atual.get()
        if chamada_em_curso is not None:
            chamada_em_curso.observabilidade.metricas.registrar_dependencia(
                nome,
                (perf_counter() - inicio) * 1000,
            )


@contextmanager
def observar_componente(nome: str) -> Iterator[None]:
    """Registra um componente interno usando o request_id ativo da tool."""
    chamada_em_curso = _chamada_atual.get()
    if chamada_em_curso is None:
        yield
        return

    chamada = chamada_em_curso.chamada
    observabilidade = chamada_em_curso.observabilidade
    inicio = perf_counter()
    tracer = trace.get_tracer("mcp_hub.observability")
    with tracer.start_as_current_span(f"mcp.template.{nome}"):
        _registrar_inicio_do_componente(observabilidade, chamada, nome)
        try:
            yield
        except Exception:
            _registrar_fim_do_componente(
                observabilidade,
                chamada,
                nome,
                inicio,
                "erro",
            )
            raise
        _registrar_fim_do_componente(
            observabilidade,
            chamada,
            nome,
            inicio,
            "sucesso",
        )


def _registrar_inicio_do_componente(
    observabilidade: Observabilidade,
    chamada: ChamadaObservada,
    nome: str,
) -> None:
    """Associa o início do componente à chamada e ao span em curso."""
    registrar_atributos_do_componente(
        request_id=chamada.request_id,
        nome_tool=chamada.nome_tool,
        nome_componente=nome,
        status="iniciado",
    )
    observabilidade._logger.info(
        "component_started",
        request_id=chamada.request_id,
        tool_name=chamada.nome_tool,
        component_name=nome,
    )


def _registrar_fim_do_componente(
    observabilidade: Observabilidade,
    chamada: ChamadaObservada,
    nome: str,
    inicio: float,
    status: str,
) -> None:
    """Emite o resultado seguro e a duração de um componente da chamada."""
    duracao_ms = (perf_counter() - inicio) * 1000
    registrar_atributos_do_componente(
        request_id=chamada.request_id,
        nome_tool=chamada.nome_tool,
        nome_componente=nome,
        status=status,
    )
    observabilidade._logger.info(
        "component_finished",
        request_id=chamada.request_id,
        tool_name=chamada.nome_tool,
        component_name=nome,
        component_status=status,
        duration_ms=round(duracao_ms, 3),
    )
