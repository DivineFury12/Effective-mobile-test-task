FROM python:3.13-slim-bookworm AS builder
ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential gcc libpq-dev libffi-dev libssl-dev curl ca-certificates \
  && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml /app/

RUN curl -fsSL https://astral.sh/uv/install.sh -o /tmp/install_uv.sh \
  && chmod 755 /tmp/install_uv.sh \
  && /tmp/install_uv.sh \
  && rm /tmp/install_uv.sh

ENV PATH="/root/.local/bin:$PATH"

RUN python -m venv .venv \
  && . .venv/bin/activate \
  && pip install --upgrade pip setuptools wheel \
  && uv sync

FROM python:3.13-slim-bookworm AS prod
ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 libssl3 ca-certificates curl \
  && rm -rf /var/lib/apt/lists/*

RUN addgroup --system app && adduser --system --ingroup app app

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH"
ENV VIRTUAL_ENV="/app/.venv"

ENV ADMIN_EMAIL="admin@gmail.com"
ENV ADMIN_FULLNAME="admin"
ENV ADMIN_PASSWORD="admin"
ENV SECRET_KEY="mysupersecret_secretsecretsecretkey!123"
ENV DB_HOST="postgres"
ENV DB_PORT="5432"
ENV DB_NAME="fast_api"
ENV DB_USER="admin"
ENV DB_PASSWORD="admin"

USER app

EXPOSE 8000

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--log-level", "info", "--reload"]