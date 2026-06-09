# Lewis

**Lewis** — локальный персональный AI-ассистент (second brain) для Nelson: чат с Ollama, долгосрочная память, история диалогов, мессенджер, админ-панель и REST API. Всё работает на вашей машине; облако не требуется.

| | |
|---|---|
| Версия | **0.3.0** |
| Python | **3.12+** (совместимо с 3.11) |
| Backend | FastAPI, SQLAlchemy |
| AI | Ollama — `qwen3:4b`, `qwen3:8b` |
| БД | SQLite (dev) / PostgreSQL (prod) |

---

## Содержание

1. [Миссия и принципы](#миссия-и-принципы)
2. [Возможности v0.3](#возможности-v03)
3. [Архитектура](#архитектура)
4. [Быстрый старт](#быстрый-старт)
5. [Конфигурация](#конфигурация)
6. [Модели и auto-routing](#модели-и-auto-routing)
7. [Память Lewis](#память-lewis)
8. [API](#api)
9. [Миграции БД](#миграции-бд)
10. [Docker и PostgreSQL](#docker-и-postgresql)
11. [CLI и Make](#cli-и-make)
12. [Тесты](#тесты)
13. [Структура проекта](#структура-проекта)
14. [Дорожная карта](#дорожная-карта)
15. [Troubleshooting](#troubleshooting)

---

## Миссия и принципы

Lewis объединяет идеи ChatGPT, Obsidian, PKM, задач и AI-агента в **одной локальной системе**.

| Принцип | Реализация |
|---------|------------|
| **Local First** | Ollama на хосте, данные в вашей БД |
| **Data Ownership** | Нет телеметрии и внешней аналитики |
| **Clean Architecture** | Routers → Services → Repositories → DB |
| **Масштабируемость** | Alembic, PostgreSQL, разделение доменов |

**Личность Lewis:** ассистент Nelson, всегда называет себя Lewis, не «Qwen».

---

## Возможности v0.3

| Модуль | Описание |
|--------|----------|
| **AI Lewis** | Чат, `model=auto`, SSE-стриминг, история, извлечение фактов из диалога |
| **Память** | Категории (`fact`, `preference`, `goal`, `project`), привязка к `user_id` |
| **Пользовательский API памяти** | `GET/POST/PATCH/DELETE /api/ai/memories` |
| **Мессенджер** | Личные чаты, WebSocket |
| **Админ** | Пользователи, логи AI, память с `user_id`, API-ключи |
| **Безопасность** | JWT, API-ключи `lew_…`, legacy `/chat` отключён (410) |

---

## Архитектура

```
┌─────────────────────────────────────────────────────────────┐
│  templates/ + static/  (HTML, CSS, JS)                      │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│  app/routers/   auth · messenger · ai · admin · pages       │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│  app/services/                                              │
│    LewisChatService   — промпт, история, вызов LLM          │
│    ModelRouter        — qwen3:4b vs qwen3:8b                │
│    MemoryService      — CRUD памяти                         │
│    MemoryExtractor    — фоновое извлечение фактов (4b)      │
│    ollama_client      — обёртка Ollama                      │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│  database/repositories/  +  SQLAlchemy models               │
└───────────────────────────┬─────────────────────────────────┘
                            │
                    SQLite / PostgreSQL
                            │
                      Ollama (local)
```

**Слои памяти (концепция):**

| Тип | Хранение сейчас | Планы |
|-----|-----------------|-------|
| Conversation | `conversations` | Суммаризация длинных тредов |
| Long-term | `memories` + category | Embeddings, pgvector |
| Knowledge | — | Phase 2: notes, graph |

---

## Быстрый старт

### Требования

- Python 3.12+ (или 3.11)
- [Ollama](https://ollama.com/download)

```bash
ollama serve
ollama pull qwen3:4b
ollama pull qwen3:8b   # для тяжёлых запросов и auto-routing
```

### Установка

```bash
git clone <repo-url> ai-assistant
cd ai-assistant

chmod +x scripts/*.sh
./scripts/setup.sh
```

Или:

```bash
make install
cp .env .env
make init
make migrate    # Alembic (рекомендуется)
make dev
```

Откройте: **http://localhost:8000**

| Поле | По умолчанию |
|------|----------------|
| Логин | `admin` |
| Пароль | `admin123` |

> Перед продакшеном смените `SECRET_KEY`, `ADMIN_PASSWORD` и пароль admin.

### Страницы

| URL | Описание |
|-----|----------|
| `/` | Главная |
| `/login` | Вход / регистрация |
| `/ai` | AI Lewis (auto-модель, SSE) |
| `/messenger` | Мессенджер |
| `/admin` | Админ (роль `admin`) |
| `/api/docs` | Swagger |

---

## Конфигурация

Файл `.env` (шаблон: `.env.example`):

```env
APP_NAME=Lewis
SECRET_KEY=<длинный-случайный-ключ>

# SQLite (разработка)
DATABASE_URL=sqlite:///./lewis.db

# PostgreSQL (продакшен)
# DATABASE_URL=postgresql+psycopg://lewis:lewis@localhost:5432/lewis

DEFAULT_MODEL=qwen3:4b
HEAVY_MODEL=qwen3:8b

CHAT_HISTORY_LIMIT=10
MEMORY_LIMIT=30
MEMORY_EXTRACT_ENABLED=true

HEAVY_KEYWORDS=architecture,analyze,code,debug,refactor,design,security
HEAVY_MIN_MESSAGE_LENGTH=800

LEGACY_CHAT_ENABLED=false
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123
```

---

## Модели и auto-routing

| Модель | Когда |
|--------|--------|
| `qwen3:4b` | Короткие диалоги, извлечение памяти, скорость |
| `qwen3:8b` | Код, архитектура, длинные сообщения, ключевые слова |
| `auto` | **По умолчанию в UI** — `ModelRouter` выбирает 4b или 8b |

Правила router (`app/services/model_router.py`):

- Явный `model` в запросе (кроме `auto`) — используется как есть
- Длина сообщения ≥ `HEAVY_MIN_MESSAGE_LENGTH`
- Блок кода ` ``` `
- Подстрока из `HEAVY_KEYWORDS`

Пример API:

```bash
curl -X POST http://localhost:8000/api/ai/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message":"Объясни SOLID","model":"auto"}'
```

**SSE-стриминг:** `POST /api/ai/chat/stream` (включите чекбокс в UI).

---

## Память Lewis

### Категории

- `fact` — факты
- `preference` — предпочтения
- `goal` — цели
- `project` — проекты
- `other`

### Источники (`source`)

`manual`, `admin`, `chat` (автоизвлечение), `api`

### Автоизвлечение

После каждого ответа (фоново, модель 4b) Lewis пытается сохранить устойчивые факты. Отключение: `MEMORY_EXTRACT_ENABLED=false`.

### API пользователя

```bash
# Список
curl http://localhost:8000/api/ai/memories -H "Authorization: Bearer $TOKEN"

# Добавить
curl -X POST http://localhost:8000/api/ai/memories \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"memory":"Работает над проектом Lewis","category":"project"}'

# Обновить / удалить
curl -X PATCH http://localhost:8000/api/ai/memories/1 \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"memory":"Lead architect of Lewis"}'

curl -X DELETE http://localhost:8000/api/ai/memories/1 \
  -H "Authorization: Bearer $TOKEN"
```

Админ добавляет память **только с `user_id`**:

```bash
curl -X POST http://localhost:8000/api/admin/memories \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"memory":"Имя: Nelson","user_id":1,"category":"fact"}'
```

---

## API

### Авторизация

```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

Заголовок: `Authorization: Bearer <access_token>`

### AI

| Метод | Путь | Описание |
|-------|------|----------|
| POST | `/api/ai/chat` | Синхронный чат |
| POST | `/api/ai/chat/stream` | SSE |
| GET | `/api/ai/history` | История |
| GET/POST/PATCH/DELETE | `/api/ai/memories` | Память пользователя |
| POST | `/api/ai/external/chat` | Чат по API-ключу `lew_…` |

### Внешний доступ (API key)

```bash
curl -X POST http://localhost:8000/api/ai/external/chat \
  -H "Authorization: Bearer lew_xxxxx" \
  -H "Content-Type: application/json" \
  -d '{"message":"Hello Lewis","model":"auto"}'
```

### Мессенджер WebSocket

```
ws://localhost:8000/api/messenger/ws?token=<JWT>
```

### Legacy

`POST /chat` без авторизации → **410 Gone** (если `LEGACY_CHAT_ENABLED=false`).

---

## Миграции БД

```bash
lewis migrate
# или
make migrate
```

Alembic revision `001` создаёт таблицы или добавляет колонки `category`, `source`, `updated_at` в `memories` для существующих БД.

При первом запуске также выполняется `create_all` в lifespan (совместимость).

---

## Docker и PostgreSQL

```bash
docker compose up -d postgres
```

В `.env`:

```env
DATABASE_URL=postgresql+psycopg://lewis:lewis@localhost:5432/lewis
```

```bash
make init && make migrate && make dev
```

---

## CLI и Make

```bash
lewis init      # таблицы + admin
lewis migrate   # alembic upgrade head
lewis serve     # uvicorn
lewis serve --port 9000 --no-reload
```

| Make | Действие |
|------|----------|
| `make install` | venv + зависимости |
| `make init` | БД + admin |
| `make migrate` | Alembic |
| `make dev` | hot-reload |
| `make test` | pytest |
| `make clean` | кэш + lewis.db |

---

## Тесты

```bash
make test
```

Покрытие: health, auth, admin, messenger, legacy 410, CRUD памяти, `ModelRouter`.

AI-чат в тестах не вызывает Ollama (не нужен running ollama для CI).

---

## Структура проекта

```
ai-assistant/
├── app/
│   ├── core/           # config, security
│   ├── domain/         # enums (MemoryCategory, …)
│   ├── prompts/        # системные промпты Lewis
│   ├── routers/        # HTTP + WS
│   ├── schemas/        # Pydantic
│   ├── services/       # chat, memory, model router, ollama
│   └── ws/
├── alembic/            # миграции
├── database/
│   ├── models.py
│   └── repositories/
├── static/
├── templates/
├── tests/
├── main.py
├── lewis_cli.py
├── docker-compose.yml
├── Makefile
└── README.md
```

---

## Дорожная карта

| Фаза | Статус | Содержание |
|------|--------|------------|
| **1 Core** | ✅ v0.3 | Чат, память, auth, admin, API keys, routing |
| **2 Second Brain** | 🔜 | Notes, tags, search, graph |
| **3 Productivity** | 🔜 | Tasks, calendar, goals |
| **4 Agents** | 🔜 | Tools, workflows, plans |
| **5 Voice** | 🔜 | STT, TTS, wake word |

---

## Troubleshooting

**Ollama 503**  
`ollama serve` и `ollama pull qwen3:4b`.

**Нет колонок в memories**  
`make migrate`.

**Конфликт импорта `app`**  
Запуск из корня: `PYTHONPATH=.` или `make dev`.

**Слабые ответы на сложные задачи**  
Используйте `model: "qwen3:8b"` или `auto` с настроенными `HEAVY_KEYWORDS`.

**Память «не учится»**  
Проверьте `MEMORY_EXTRACT_ENABLED=true` и логи; извлечение идёт в фоне после ответа.

---

## Лицензия

MIT

**Lewis** — создан Nelson. Локальный second brain, который растёт вместе с вами.
