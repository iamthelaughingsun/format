# Python-паттерны: FastAPI, Pydantic, SQLAlchemy, pytest, Celery, Redis

Источник: manikosto/claude-code-python-stack. Дополняет `backend-python.md`.

## Python-идиомы

- Читаемость: явное лучше неявного, никаких скрытых side effect’ов при импорте.
- EAFP: `try/except KeyError` вместо `if key in dict`.
- Типы: встроенные generic’и (3.9+), `Protocol` для duck typing, `TypeAlias` для
  сложных типов.
- Исключения: ловить конкретные, цепочка `raise ... from e`, своя иерархия
  (`AppError` → `ValidationError`, `NotFoundError`); без bare `except` и
  молчаливого `return None`.
- Контекст-менеджеры для ресурсов; свои — через `__enter__/__exit__` или
  `contextlib`.
- Comprehension — для простых преобразований; сложное — в генераторную функцию.
  Генераторы для больших данных вместо списков.
- `dataclass` для данных; `__slots__` для экономии памяти; строки в цикле —
  `join`/`StringIO`, не `+=`.
- Конкурентность: потоки — I/O, процессы — CPU, async — конкурентный I/O.
- Слои: `api/` (роуты), `services/` (бизнес-логика), `repositories/` (БД),
  `models/`, `schemas/`, `core/` (config, security).
- Инструменты: `ruff`, `mypy`, `black`/`isort`, `bandit`, `pytest --cov`.

## FastAPI

- App factory (`create_app()`), роутеры по домену, `Depends` для DI (сессия БД,
  текущий пользователь, настройки).
- Настройки — `pydantic-settings` (`BaseSettings`, `env_prefix`, `SecretStr`).
- Схемы запроса/ответа отдельно от ORM; `response_model` для фильтрации полей.
- Ошибки: иерархия `AppException(status_code, detail, error_code)` +
  `@app.exception_handler` → `JSONResponse` с `error`/`detail`. Не отдавать
  stack trace.
- Middleware: CORS, request-id, логирование, таймаут.
- BackgroundTasks — только для лёгких задач; долгое — в очередь (Celery).
- Тесты: `TestClient`/`httpx.AsyncClient` с `ASGITransport`, override
  `get_db`.
- Безопасность: OAuth2PasswordBearer, JWT с `exp`, bcrypt/argon2 для паролей
  (см. `backend-security.md`).

## Pydantic

- `field_validator`/`model_validator` (before/after), `computed_field`,
  discriminated unions (`Field(discriminator=...)`), `model_dump(exclude=...)`,
  вложенные модели.
- `BaseSettings`: обязательные поля без дефолтов, `SecretStr` для секретов,
  `env_file`, вложенные настройки.
- Generic-модели ответов (`Page[T]`, `ErrorResponse`).
- `from_attributes=True` для ORM-объектов; `model_validate` вместо ручного
  маппинга.

## SQLAlchemy 2.0 (async)

- `create_async_engine`, `async_sessionmaker(expire_on_commit=False)`,
  `async with session.begin()`.
- Базовый миксин с общими полями (`id`, `created_at`, `updated_at`).
- Связи: `relationship` + `back_populates`; enum и JSON — через типы SQLAlchemy.
- Запросы — 2.0 стиль: `select(Model).where(...)`, `session.execute(stmt)`,
  `result.scalars().all()`, `scalar_one_or_none()`.
- N+1: `selectinload` для коллекций, `joinedload` для одиночных связей.
- Агрегации `func`, `case`; подзапросы и CTE.
- Repository-слой поверх сессии; сессия на запрос через `Depends`.
- Alembic: async `env.py`, `target_metadata`, миграции не редактировать после
  применения.
- Пул: `pool_size`, `max_overflow`; batch-вставки `add_all()` / `insert().values()`.

## pytest

- TDD: RED → GREEN → REFACTOR; тест на одно поведение; имя описывает сценарий.
- Фикстуры: scope `function/session/module`, `conftest.py` для общих, yield
  для teardown, `autouse` осознанно.
- Параметризация с `ids`; моки только внешних границ (`monkeypatch`, `mocker`).
- Async: `pytest-asyncio` (`asyncio_mode=auto`), `AsyncClient`.
- Маркеры: `smoke`, `regression`, `critical`, `negative`, `slow`, `flaky` —
  запускать `-m "critical and regression"`, `-m "not flaky"`.
- Не тестировать реализацию и сторонний код; не шарить состояние между тестами;
  покрытие — ориентир (80%+, критические пути — 100%), не цель сама по себе.
- ООП-стиль для больших сьютов (по правилам команды): тесты в классах,
  `BaseTest` с API-сервисом и генератором данных, общие фикстуры — по иерархии.

## API-тесты

- `httpx` (рекомендуется) с обёрткой: base_url, таймауты, заголовки, логирование.
- Валидация ответа Pydantic-моделью; фабрики тестовых данных.
- Ожидание — `Waiter` с polling до дедлайна вместо `time.sleep()`.
- `retry`-декоратор — только для флакающих внешних операций, не для маскировки
  реальных ошибок.
- Контрактные/схемные тесты; `SoftAssertions` — собрать все несовпадения и
  упасть одним списком.

## Celery

- Конфиг: брокер/бэкенд, `task_serializer=json`, `timezone`, `acks_late`,
  `prefetch_multiplier=1`, лимиты.
- Ретраи: `autoretry_for=(ConnectionError, TimeoutError)`, `max_retries=3`,
  `retry_backoff=True`, `retry_backoff_max`, `retry_jitter=True`; `4xx` не
  ретраить; в задаче `raise self.retry(exc=..., countdown=...)`.
- `soft_time_limit`/`time_limit`; при `SoftTimeLimitExceeded` — сохранить
  прогресс/убрать за собой.
- Идемпотентность задач обязательна (см. `backend-data-integrity.md`).
- Chains/groups/chords — для потоков; beat — периодические; routing — по
  очередям; глобальный обработчик ошибок с логированием и алертом.
- Тесты: `CELERY_TASK_ALWAYS_EAGER`, `task_always_eager`.

## Redis

- Sync `redis.Redis` / async `redis.asyncio` с `decode_responses=True`,
  пул соединений, таймауты.
- Кэш: cache-aside (`get` → при промахе загрузить и `setex`), инвалидация по
  ключу/версии, TTL обязателен.
- Rate limit: sliding window (zset `zremrangebyscore/zadd/zcard/expire` в
  pipeline) или token bucket (hash `tokens/last_refill`).
- Distributed lock: `SET key token NX EX timeout`, освобождение — Lua-скрипт,
  сверяющий токен (не `DEL` вслепую).
- Pub/Sub — только для эфемерных уведомлений, не для гарантированной доставки.

## Async HTTP

- Один `httpx.AsyncClient` с лимитами пула на всё приложение; таймауты по
  умолчанию; `raise_for_status()`.
- Retry: 5xx/timeout/connect → backoff `base * 2**attempt`; 4xx не ретраить.
- Streaming для больших ответов (`client.stream`, `aiter_bytes`).
- Конкурентность: `asyncio.gather(..., return_exceptions=True)`; ограничитель —
  `asyncio.Semaphore` (rate-limited client).
- Тесты: `respx` для мока httpx.

## Миграции (Python-стек)

- Каждое изменение схемы — миграция; прод-БД руками не менять.
- В проде forward-only; откат — новой миграцией.
- DDL и DML раздельно; применённая миграция неизменяема.
- Чеклист: UP и DOWN (или явно irreversible), нет долгих локов, новые колонки
  nullable/с дефолтом, индексы concurrent, backfill отдельно, проверка на
  прод-объёме, план отката.
- Expand → migrate → contract (3 фазы).
- Батч-обновление: `UPDATE ... WHERE id IN (SELECT id ... LIMIT 10000 FOR UPDATE
  SKIP LOCKED)`, `GET DIAGNOSTICS`, цикл до нуля строк.

## Async Python (дополнение, OrchestKit)

- **Structured concurrency**: `asyncio.TaskGroup` вместо `gather()` для нового
  кода; `asyncio.timeout()` как composable-таймаут; `asyncio.Semaphore` для
  лимита конкурентности; `except*` с `ExceptionGroup`; `asyncio.to_thread()`
  для моста sync→async.
- **Всегда пробрасывать `CancelledError`** — иначе TaskGroup и timeout ломаются.
- Не блокировать event loop (`time.sleep`, `requests.get`, sync-драйвер).
- FastAPI: `lifespan` (`asynccontextmanager`) для старта/остановки ресурсов,
  не `on_event`; DI-сервисы классами через `Depends`; middleware stack:
  CORS → RequestID → Timing → Logging; ошибки — через exception handlers в
  RFC 9457 Problem Details; `response_model`/тип возврата (ORJSONResponse
  deprecated); health-check проверяет критические зависимости.
- SQLAlchemy async: одна `AsyncSession` на запрос, `expire_on_commit=False`,
  `lazy="raise"` на связях (ловит N+1), `selectinload` для коллекций,
  `pool_pre_ping=True`, bulk-вставки чанками 1000–10000; engine/пул создаётся
  один раз в lifespan и закрывается при остановке; сессию нельзя шарить между
  задачами.
- Размер пула: `pool_size = (concurrent_requests / avg_queries_per_request) * 1.5`
  на процесс; сверху ограничивать `max_connections` сервера; мониторить
  checkout/checkin метриками.
- Anti-patterns: `gather()` для нового кода, проглоченный `CancelledError`,
  sync I/O в async, глобальные мьютабельные сессии, `AsyncSession` между
  задачами, sync `Session` в async-коде, engine/пул на запрос, незакрытые пулы.

## Postgres cheat sheet (коротко)

- Индексы: `=`/`>` → B-tree; composite (равенство первым, диапазон вторым);
  `jsonb @>` / `tsv @@` → GIN; time-series → BRIN.
- Типы: id → `bigint`; строки → `text`; время → `timestamptz`; деньги →
  `numeric(10,2)`; флаги → `boolean`.
- Паттерны: `ON CONFLICT ... DO UPDATE`; курсорная пагинация `WHERE id > $last
  ORDER BY id LIMIT 20`; очередь `FOR UPDATE SKIP LOCKED`.
- Антипаттерны: неиндексированные FK, `varchar(255)` по привычке, `timestamp`
  без зоны, `OFFSET` на больших таблицах.

## Чеклист

- EAFP, конкретные исключения с `from e`, своя иерархия ошибок?
- FastAPI: DI, схемы отдельно от ORM, exception handler, JWT с exp?
- SQLAlchemy 2.0 `select()`, eager loading, `expire_on_commit=False`?
- Тесты: TDD, фикстуры, маркеры, без `time.sleep`, без шаринга состояния?
- Celery: ретраи только временных, идемпотентность, лимиты времени?
- Redis: TTL, pipeline, Lua-релиз лока?
- HTTP: общий клиент, таймауты, backoff, semaphore?
- Миграции: DDL/DML раздельно, concurrent index, batch backfill, план отката?
