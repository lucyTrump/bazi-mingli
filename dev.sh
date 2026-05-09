#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FRONTEND_DIR="$ROOT_DIR/frontend"
ENV_FILE="$ROOT_DIR/.env"
BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-5173}"

# 自动加载项目根目录 .env（供后端读取，如 DEEPSEEK_API_KEY 等）
if [ -f "$ENV_FILE" ]; then
  set -a
  # shellcheck disable=SC1090
  . "$ENV_FILE"
  set +a
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 未安装"
  exit 1
fi

if ! python3 -c "import uvicorn" >/dev/null 2>&1; then
  echo "Error: 当前 python3 环境未安装 uvicorn，请先执行 pip install -r requirements.txt"
  exit 1
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "Error: npm 未安装"
  exit 1
fi

if [ ! -f "$FRONTEND_DIR/package.json" ]; then
  echo "Error: 未找到 frontend/package.json"
  exit 1
fi

cleanup() {
  echo ""
  echo "正在停止开发服务..."
  if [ -n "${BACKEND_PID:-}" ] && kill -0 "$BACKEND_PID" >/dev/null 2>&1; then
    kill "$BACKEND_PID" >/dev/null 2>&1 || true
  fi
  if [ -n "${FRONTEND_PID:-}" ] && kill -0 "$FRONTEND_PID" >/dev/null 2>&1; then
    kill "$FRONTEND_PID" >/dev/null 2>&1 || true
  fi
  wait >/dev/null 2>&1 || true
}

trap cleanup EXIT INT TERM

echo "启动后端: http://localhost:${BACKEND_PORT}"
python3 -m uvicorn backend.main:app --reload --port "$BACKEND_PORT" &
BACKEND_PID=$!

echo "启动前端: http://localhost:${FRONTEND_PORT}"
(
  cd "$FRONTEND_DIR"
  npm run dev -- --port "$FRONTEND_PORT"
) &
FRONTEND_PID=$!

echo "服务已启动，按 Ctrl+C 停止。"
wait
