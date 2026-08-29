# Repository Guidelines

## Project Structure & Module Organization

This is a Python 3.13 MCP hub packaged from `src/`. The executable entry point is `src/mcp_hub/app/main.py`; it loads validated environment settings and starts the server. Keep server composition in `src/mcp_hub/server/factory.py`. Register MCP tools in `src/mcp_hub/tools/<domain>/` and resources in `src/mcp_hub/resources/`. Future invoice code follows the existing boundary: `application/`, `contracts/`, `infrastructure/`, and `mcp_adapter/`. `client/client-streamable-http.py` is a manual HTTP client smoke test.

## Build, Test, and Development Commands

- `make setup` creates `.venv` and installs the editable development package with uv.
- `make dev` runs the MCP Inspector/development server for `src/mcp_hub/app/main.py`.
- `uv run mcp-hub` starts the packaged entry point using `.env` settings.
- `docker compose up --build` builds and runs the service on port `8055`; `GET /health` should return `{"status":"ok"}`.
- With the server running, use `uv run python client/client-streamable-http.py` to verify initialization, tool discovery, and `sum_two_integers`.

## Coding Style & Naming Conventions

Use four spaces, type annotations, concise module docstrings, and double quotes. All docstrings must be written in pt-BR (Brazilian Portuguese), including module, class, and function/method docstrings. Ruff is configured with an 88-character line length and the `E`, `F`, `I`, and `UP` rule sets; run `uv run ruff check .` and `uv run ruff format --check .` before submitting. Use `snake_case` for modules, functions, and variables; `PascalCase` for classes. Prefer registration functions such as `register_sum_two_values_tool` and keep the public MCP name explicit, e.g. `sum_two_integers`.

## Testing Guidelines

There is no automated test suite yet. Add pytest tests under `tests/`, named `test_<behavior>.py`, alongside each new behavior. Cover settings validation, server capability registration, and tool input/output contracts. Run new tests with `uv run pytest`; also perform the client smoke test for Streamable HTTP changes.

## Commit & Pull Request Guidelines

The repository has no commit history yet, so no established convention exists. Use short, imperative Conventional Commit-style subjects, such as `feat: add invoice lookup tool` or `fix: validate MCP port`. Keep commits focused. PRs should describe the behavior and public MCP contract changed, list validation commands and results, link the issue when applicable, and include client output or screenshots for observable HTTP/UI changes.

## Security & Configuration

Copy `.env.example` to `.env`; never commit `.env` or secrets. Keep transport, host, port, and log-level changes in `Settings`, and preserve the `/health` endpoint for container health checks.
