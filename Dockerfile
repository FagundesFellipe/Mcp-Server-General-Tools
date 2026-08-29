FROM ghcr.io/astral-sh/uv:latest AS uv

FROM python:3.13.1-slim AS builder

WORKDIR /app-server

COPY --from=uv /uv /usr/local/bin/

COPY pyproject.toml uv.lock ./

RUN uv export --frozen --no-dev --no-emit-project -o requirements.txt \
    && uv pip install --system -r requirements.txt

COPY src ./src

RUN uv pip install --system --no-deps .

FROM python:3.13.1-slim AS runtime

RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*

COPY --from=builder /usr/local/lib/python3.13/site-packages /usr/local/lib/python3.13/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

EXPOSE 8055

CMD ["mcp-hub"]
