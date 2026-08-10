#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

# Deploy otomatis untuk MCP (mcp.aipreneur.co.id)
# Gunakan env berikut (misalnya saat run:
# API_KEY_9ROUTER=... NINEROUTER_BASE_URL=... DB_PASSWORD=... ./deploy-mcp.sh)

: "${API_KEY_9ROUTER:?Set API_KEY_9ROUTER di environment shell atau .env}"
: "${DB_PASSWORD:?Set DB_PASSWORD di environment shell atau .env}"

# Default yang umum dipakai
: "${NINEROUTER_BASE_URL:=http://host.docker.internal:20128/v1}"
: "${DB_NAME:=crew_ai}"
: "${DB_USER:=crew}"
: "${DB_HOST:=db}"
: "${DB_PORT:=3306}"
: "${CONTENT_MODEL:=openai/ag/gemini-3.6-flash-high}"
: "${DB_ROOT_PASSWORD:=rootpass}"

cat > .env <<EOF_ENV
# LLM via 9router / OpenAI-compatible proxy
API_KEY_9ROUTER=${API_KEY_9ROUTER}
NINEROUTER_BASE_URL=${NINEROUTER_BASE_URL}
CONTENT_MODEL=${CONTENT_MODEL}

# MariaDB
DB_NAME=${DB_NAME}
DB_USER=${DB_USER}
DB_HOST=${DB_HOST}
DB_PORT=${DB_PORT}
DB_PASSWORD=${DB_PASSWORD}
DB_SOCKET=
DB_ROOT_PASSWORD=${DB_ROOT_PASSWORD}
EOF_ENV

echo "[deploy] rebuild & start containers"
docker compose up -d --build

echo "[deploy] containers status:"
docker compose ps
