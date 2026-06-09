.PHONY: help install init run dev test clean

help:
	@echo "Lewis — команды:"
	@echo "  make install   — venv + зависимости"
	@echo "  make init      — инициализация БД"
	@echo "  make migrate   — миграции Alembic"
	@echo "  make run       — запуск сервера"
	@echo "  make dev       — сервер с hot-reload"
	@echo "  make test      — pytest"
	@echo "  make clean     — удалить кэш и БД"

install:
	python3 -m venv .venv
	.venv/bin/pip install -U pip
	.venv/bin/pip install -e ".[dev]"

init:
	PYTHONPATH=. .venv/bin/python -m database.init_db

migrate:
	PYTHONPATH=. .venv/bin/lewis migrate

run:
	PYTHONPATH=. .venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000

dev:
	PYTHONPATH=. .venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000 --reload

test:
	PYTHONPATH=. .venv/bin/pytest tests/ -v

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	rm -f lewis.db
