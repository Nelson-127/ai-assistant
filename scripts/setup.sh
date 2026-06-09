#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ ! -d ".venv" ]; then
  echo "→ Создаю виртуальное окружение..."
  python3 -m venv .venv
fi

echo "→ Устанавливаю зависимости..."
.venv/bin/pip install -U pip -q
.venv/bin/pip install -e ".[dev]" -q

if [ ! -f ".env" ]; then
  echo "→ Копирую .env.example → .env"
  cp .env .env
fi

echo "→ Инициализация базы данных..."
PYTHONPATH=. .venv/bin/python -m database.init_db

echo ""
echo "✓ Готово! Запуск: make dev  или  ./scripts/run.sh"
