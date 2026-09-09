"""Configuração de logs JSON locais, sem conteúdo sensível de chamadas MCP."""

import logging
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import structlog

_CAMPOS_PERMITIDOS = {
    "component_name",
    "component_status",
    "duration_ms",
    "event",
    "level",
    "log_file",
    "request_id",
    "result_category",
    "timestamp",
    "tool_name",
    "transport",
}


def configurar_logs_json(diretorio: Path, nivel: str) -> Path:
    """Configura um arquivo JSONL por processo e retorna seu caminho para inspeção."""
    diretorio.mkdir(parents=True, exist_ok=True)
    caminho = diretorio / _nome_do_arquivo()
    arquivo = caminho.open("x", encoding="utf-8")
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _manter_apenas_campos_permitidos,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.getLevelName(nivel.upper())
        ),
        logger_factory=structlog.WriteLoggerFactory(file=arquivo),
        cache_logger_on_first_use=False,
    )
    return caminho


def _nome_do_arquivo() -> str:
    """Gera um nome ordenável com data e hora UTC do início do processo."""
    instante = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    sufixo = f"{os.getpid()}-{uuid4().hex[:8]}"
    return f"mcp-{instante}-{sufixo}.jsonl"


def _manter_apenas_campos_permitidos(
    _: Any,
    __: str,
    event_dict: dict[str, Any],
) -> dict[str, Any]:
    """Descarta qualquer campo fora do contrato seguro dos logs operacionais."""
    return {
        chave: valor
        for chave, valor in event_dict.items()
        if chave in _CAMPOS_PERMITIDOS
    }
