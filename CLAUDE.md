# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A private MCP (Model Context Protocol) hub — a Python 3.13 server that registers reusable tools/resources for use by the user's agents (e.g. LangChain agents). Built on the `mcp[cli]` SDK, `pydantic-settings`, and `structlog`. Source and docstrings are largely in Portuguese; keep that convention when editing existing files.

## Commands

- `make setup` — create `.venv` and install the editable package with `uv` (`uv venv && uv pip install -e ".[dev]"`).
- `make dev` — run the MCP Inspector/dev server against `src/mcp_hub/app/main.py` (`uv run mcp dev src/mcp_hub/app/main.py`).
- `uv run mcp-hub` — start the packaged entry point using `.env` settings (the production-style run path).
- `docker compose up --build` — build and run the service on port `8055`; `GET /health` should return `{"status":"ok"}`.
- `uv run python client/client-streamable-http.py` — manual smoke test: connects over Streamable HTTP, lists tools, and calls `sum_two_integers`. Run this after any change to transport/tool-registration code, with the server running.
- `uv run ruff check .` and `uv run ruff format --check .` — lint/format check before submitting (line length 88, double quotes, rules `E`, `F`, `I`, `UP`).
- `uv run pytest` — no test suite exists yet; add pytest tests under `tests/`, named `test_<behavior>.py`, alongside new behavior (settings validation, server capability registration, tool input/output contracts).

Note: the `makefile` declares more `.PHONY` targets (`lint`, `format`, `check`, `ci`, `test`, etc.) than are currently implemented — only `help`, `setup`, and `dev` exist. Use the `uv run ...` commands above directly for anything not yet wired into the makefile.

## Architecture

- **Entry point**: `src/mcp_hub/app/main.py` loads validated `Settings` via `get_settings()`, builds the server via `create_mcp_server(settings)`, then runs it. `run_server()` dispatches on `settings.transport_type`: `streamable-http` binds host/port, anything else falls back to `stdio`.
- **Composition root**: `src/mcp_hub/server/factory.py` — `create_mcp_server()` is the single place that constructs the `MCPServer`, wires the `/health` route, and calls each domain's `register_*` function. New tools/resources get registered here, not scattered elsewhere.
- **Config**: `src/mcp_hub/config/settings.py` — a `pydantic-settings` `Settings` model loading from `.env` (see `.env.example`), with alias choices for legacy env var names (e.g. `MCP_PORT` or `MCP_SERVER_PORT`). `get_settings()` is `lru_cache`d — it's a singleton per process. Add new runtime config here, not as ad hoc `os.environ` reads.
- **Tools**: registered under `src/mcp_hub/tools/<domain>/`, each domain exposing a `register_*` function re-exported from its `__init__.py` and called from `factory.py`. Convention: `register_sum_two_values_tool` registers the MCP tool named `sum_two_integers` — keep the registration function name and the public MCP tool name distinct but discoverable from each other.
- **Resources**: `src/mcp_hub/resources/` follows the same registration-function pattern (see `greeting.py`).
- **Invoices domain (scaffolded, not yet implemented)**: `src/mcp_hub/tools/invoices/` defines the target layering for future domains — `application/` (use cases), `contracts/` (public/internal contracts), `infrastructure/` (adapters), `mcp_adapter/` (MCP anti-corruption layer). Follow this boundary when building out invoice tools or any comparably complex domain.
- **Cross-cutting packages, currently stubs**: `src/mcp_hub/errors/` (error handling), `src/mcp_hub/observability/` (logging/metrics/tracing), `src/mcp_hub/security/` (authn/authz) — each has only a docstring `__init__.py` today; implement into these rather than creating new top-level packages.
- **Client**: `client/client-streamable-http.py` is a standalone manual smoke-test script for the Streamable HTTP transport, not part of the package.

## Coding Style

Four-space indent, type annotations, concise module docstrings, double quotes. `snake_case` for modules/functions/variables, `PascalCase` for classes. Prefer explicit registration function names (`register_sum_two_values_tool`) and keep the public MCP name explicit in the decorator (`name="sum_two_integers"`).

All docstrings must be written in pt-BR (Brazilian Portuguese), including module, class, and function/method docstrings.

## Security & Configuration

Copy `.env.example` to `.env`; never commit `.env` or secrets. Keep transport/host/port/log-level config centralized in `Settings`, and preserve the `/health` endpoint since Docker's healthcheck depends on it.
