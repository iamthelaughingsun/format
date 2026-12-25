# Backend: Python

Python-профиль для backend: FastAPI, SQLAlchemy 2.0, Alembic, pytest и ревью-гейты.

## Gates (до находок)

1. **Diff scope:** `git diff --name-only $(git merge-base HEAD main)..HEAD | grep -E '\.py$'`. Пустой список → сказать явно и не выдумывать находки.
2. **Линтеры раньше ручного стиля:** если у проекта есть конфиг `ruff`/`mypy`, прогнать по изменённым файлам и зафиксировать pass/fail. Не флагать вручную то, что уже проверяет настроенный линтер: конфиг авторитетен.
3. **Технологии определены:** FastAPI (`from fastapi`, `APIRouter`), SQLAlchemy (`Session`, `mapped_column`), Postgres-specific (`psycopg`, `asyncpg`, JSONB/GIN), тестовые файлы (`test_*.py`, `conftest.py`).
4. **Протокол и доменные скиллы загружены** до содержательного ревью.
5. **Evidence на каждый issue:** `file:line` из текущего дерева. Для «unused» — поискать ссылки, для «missing» — проверить, не обрабатывает ли это фреймворк.
6. **Output contract:** нумерованные находки, каждая с `FILE:LINE`; Critical/Major блокируют, Minor/Informational — нет.

## Общие Python-правила

Valid patterns (не флагать): `dict.get(key, [])`; `T | None`; аннотация на переменной; `isinstance`-narrowing; `typing.cast()` после runtime-проверки; `Any` для непокрытых типизацией библиотек; пустой `__init__.py`; `# noqa` / `# type: ignore[code]`.

Context-sensitive:
- missing type annotations — только для публичного API (без `_`), если типы неочевидны, это не тест и в кодовой базе есть typing-конвенция;
- bare/generic `except` — только если это не top-level boundary, исключение проглочено (не залогировано и не поднято), известны конкретные типы и это не cleanup/teardown;
- missing `try`/`except` — только если нет middleware/exception handler выше, ошибка уронит процесс и вызывающему нужна своя обработка;
- unused variable — только без `_`-префикса и не используется в f-strings, логах или unpacking.

## FastAPI

- `APIRouter` с prefix и tags; на каждом роуте `response_model=` или типизированный return (`-> UserResponse`); корректные HTTP-методы и коды (201, 204, ...).
- Зависимости через `Annotated[T, Depends(...)]`, а не ручной вызов; yield-зависимости чистят ресурсы в `finally` или `async with`.
- Pydantic v2: `ConfigDict`, `@field_validator`, `@model_validator`; `HTTPException` со status code и `detail`.
- `BackgroundTasks` для fire-and-forget после ответа; `lifespan` вместо устаревшего `on_event`.
- Middleware: чистый ASGI (`__call__(scope, receive, send)`), когда важны contextvars, стриминг или WebSocket, а не `BaseHTTPMiddleware`.

Анти-паттерны async:
- блокирующие HTTP-вызовы в async-хендлере;
- блокирующие DB-вызовы в async;
- `time.sleep` вместо `asyncio.sleep`;
- sync file I/O в async;
- медленные side effects без `BackgroundTasks`;
- последовательные `await` вместо конкурентных (`asyncio.gather`) для независимых операций;
- блокирующий код в `async def` вместо `def` (threadpool) или `asyncio.to_thread`;
- не awaited корутины.

Анти-паттерны валидации:
- ручная валидация вместо Pydantic;
- нет field-валидаторов там, где инвариант важнее типа;
- generic `HTTPException` без detail;
- Pydantic v1 `Config` вместо `ConfigDict`;
- `dict` вместо response-модели;
- нет валидации query-параметров.

Valid patterns (не флагать): Pydantic сам валидирует body; sync `def` для sync I/O; `async def` без `await` для простых вычислений; `Depends()` для сессий и сервисов; response-модель ≠ DB-модель; `BackgroundTasks`; `request.state`; `Query`/`Path`/`Body` в `Annotated`; возврат dict/ORM-объекта при `response_model`.

Context-sensitive: missing validation — только если поле не Pydantic-модель и не ограничено `Query`/`Path`/`Body`; missing auth — только если нет auth-dependency ни на хендлере, ни на router/app; missing error handling — только если нет `HTTPException` или exception handler; blocking-in-async — только для реально блокирующих вызовов внутри `async def`, не для `def`-хендлеров.

## SQLAlchemy 2.0 + Alembic

- Сессии из `sessionmaker`/`async_sessionmaker`, всегда через context manager (`with`/`async with`); никакой общей сессии между запросами или потоками.
- Async: `async_sessionmaker(expire_on_commit=False)`, без удалённого в 1.x `autocommit`.
- Модели: `Mapped[T] = mapped_column(...)`; `relationship()` с явной стратегией (`lazy="raise"` или осознанные `selectinload`/`joinedload`); никакого lazy loading в цикле (N+1).
- Запросы: 2.0 `select()`, не legacy `query()`; bulk DML через Core `insert()`/`update()`, не ORM-циклы add/update.
- Alembic: обратимая `downgrade()`; data-migration через `op.execute(sa.text(...))` или Core `table()`/`column()`, не ORM-модели; параллельные индексы через `op.get_context().autocommit_block()`; порядок зависимостей миграций корректен.

Анти-паттерны сессий:
- сессия не закрыта;
- сессия шарится между запросами;
- commit без обработки rollback;
- sync `Session` в async-коде;
- доступ к expired атрибутам после close;
- атомарная операция разбита на несколько commit;
- неверная конфигурация session factory;
- stale identity map после долгой внешней операции.

Анти-паттерны relationships:
- N+1;
- неверная lazy-стратегия;
- нет `back_populates`;
- не настроен cascade;
- `joinedload` с несколькими коллекциями;
- `contains_eager` для отфильтрованных join;
- циклический eager loading;
- нет association object для богатого M2M;
- не используется `raiseload`, чтобы ловить скрытые lazy loads.

## pytest

- Async-режим совпадает с `asyncio_mode`: `strict` требует маркер и `pytest_asyncio.fixture`, `auto` сам находит `async def`; `asyncio_default_fixture_loop_scope` задан явно.
- `AsyncMock` для async-зависимостей (не `Mock`), все корутины awaited; фоновые задачи и async-ресурсы чистятся в `finally`.
- Scope фикстур: `function` для mutable state; `module`/`session` только для immutable дорогого setup. Yield-фикстуры оборачивают cleanup в `try`/`finally` и используют `tmp_path`, а не `/tmp`.
- `parametrize` с `pytest.param(..., id=...)` и `indirect=`; `patch()` целится туда, где символ используется, а не где определён; моки с `spec`/`spec_set`, аргументы вызовов проверяются.
- Изоляция: нет module-level моков и общего mutable state между тестами.

Анти-паттерны фикстур:
- хардкод `/tmp` или нет teardown;
- неверный scope;
- почти одинаковые фикстуры вместо фабрик;
- злоупотребление `autouse=True`;
- дубли фикстур между файлами.

Анти-паттерны моков:
- patch по месту определения, а не использования;
- не проверяются аргументы вызовов;
- over-mocking внутренней реализации;
- `Mock` вместо `AsyncMock`;
- общие module-level моки;
- нет `side_effect` для retry и исключений;
- нет `spec`/`spec_set`;
- ручной `patch.start()` без `stop()`;
- мок конкретной реализации вместо `Protocol`.

Valid patterns (не флагать): `assert` без сообщения (pytest переписывает assert и показывает diff); фикстура без явного scope (function по умолчанию); `monkeypatch` вместо `unittest.mock`; `async def test_*` без маркера при `asyncio_mode = "auto"`.

## Глубже: анти-паттерны по reference-файлам

Роуты: нет response-модели или return-аннотации; нет prefix/tags у `APIRouter`; неверные HTTP-методы; нет status code; необработанные доменные исключения → 500; несколько несогласованных response-моделей; нет валидации path-параметра; `@app.on_event` вместо `lifespan`.

Зависимости: ручной вызов зависимости; нет cleanup в yield-зависимости; shared mutable state и кэш-ловушки; вложенные `Depends` не используются; side effects в зависимостях вместо ASGI-middleware; пересоздание дорогих клиентов вместо `request.app.state`; security-зависимости не на уровне роутера.

Запросы SQLAlchemy: legacy `query()`; полные ORM-объекты, когда нужны только колонки; `.all()` там, где ожидается одна строка; нет Core `insert()`/`update()` для bulk; нет `exists()` для проверки существования; нет пагинации/стриминга на больших выборках; нет `with_for_update()` для read-modify-write; raw SQL без параметров вместо type-safe фильтров; несколько round-trip вместо join/subquery; нет `union_all` для объединённых лент.

Миграции Alembic: необратимые; non-nullable колонка без `server_default` или двухшагового backfill; импорт ORM-моделей приложения; конфликт голов; нетранзакционный DDL без страховки; миграции не тестируются; `alter_column` на SQLite; небатчевый backfill или OFFSET/f-string-циклы; блокирующее создание индекса вместо `autocommit_block()`; недокументированные рискованные миграции; нет DB-level CHECK/enum.

Async-тесты: `Mock` вместо `AsyncMock`; несовпадение strict/auto; не awaited моки и корутины; блокирующие вызовы в async-тесте; нет cleanup фоновых задач; конкурентный код тестируется последовательно; не тестируются async exception paths.

Parametrize: дубли тестовых функций вместо вариаций; криптические ID и немаркированные known failures; ручные декартовы произведения вместо стека декораторов; дорогой setup внутри каждого кейса; несвязанные concern'ы в одном параметризованном тесте.
