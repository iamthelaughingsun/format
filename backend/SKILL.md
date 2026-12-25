---
name: backend
description: "Use when writing or changing backend code: smallest correct diff first (ponytail ladder), then Go/Python/Rust profile gates."
metadata:
  hermes:
    category: format
    tags: [format, backend]
  compatibility:
    hermes: true
    claude_code: true
    opencode: true
    gemini_cli: true
    antigravity: true
---

# backend

Бэкенд-скилл с уклоном в ponytail: меньше кода, короткий дифф, никакой
спекулятивной архитектуры. Профили языков — в `references/`.

## Когда включать

Любая правка серверного кода: сервис, endpoint, воркер, консьюмер, миграция,
запрос к БД, фоновая задача, конфиг деплоя. Профиль языка читается до первого
правки в нём: `references/backend-go.md`, `references/backend-python.md`,
`references/backend-rust.md`.

## Лестница лени (ponytail)

Остановиться на первой ступени, которая решает задачу:

1. не добавлять — YAGNI;
2. переиспользовать существующее в проекте;
3. стандартная библиотека;
4. платформенная примитива;
5. одна проверенная зависимость;
6. минимальная функция;
7. абстракция — только после второй реальной реализации или измерения.

Не добавлять заранее: интерфейс с одной реализацией, фабрику для одного типа,
service/repository/use-case слой без причин разделения, конфиг-параметр без
потребителя, event bus/очередь/кэш/DI/микросервис без требования, общий
`utils`/`helpers`, обёртку над одной функцией библиотеки.

## Что нельзя упрощать

YAGNI не действует на: валидацию на trust boundary, обработку ошибок против
потери данных, безопасность и авторизацию, таймауты/отмену/закрытие ресурсов,
явные требования задачи, тесты для исправленного дефекта или критического
контракта.

## Ceiling marker

Сознательно упростил с известным пределом — оставить рядом:

```text
// format: <текущее ограничение>, <условие перехода>
```

## Порядок работы

1. Прочитать модуль и окружение (go.mod / pyproject.toml / Cargo.toml), а не
   только точку правки; найти уже существующий код под задачу.
2. Минимальный дифф: правка в существующем месте лучше нового слоя.
3. Прогнать gates языка из профиля: format/lint, type-check, тесты.
4. Проверить edge cases: пустое, ноль, отрицательное, boundary, гонка.
5. Отчёт: что изменено, чем подтверждено, что осталось.

## AI-code smells

Проверять конкретику, а не «похоже на AI»: слой без нового поведения,
интерфейс с одним использованием, дубль существующего компонента, мёртвые
параметры и флаги, общий helper с одним вызовом, комментарии-пересказ,
defensive-код без сценария отказа, swallowed errors, retry без timeout и
backoff, sync I/O в async, глобальное состояние вместо request-scope,
магические числа вместо токена/конфига, «production-ready» без теста.

Каждый finding — файл/строка, наблюдаемое поведение, минимальный фикс.
«Можно улучшить архитектуру» без failure scenario — не finding.

## Проверка перед done

- реализовано общее правило задачи, а не только пример;
- новые API подтверждены кодом, документацией или тестом;
- пустые, нулевые, отрицательные и boundary-входы обработаны или scope записан;
- claims `works`/`passes` подкреплены фактическим выводом;
- изменены только файлы в scope.

## Глубина

- `references/engineering-rules.md` — лестница, smells, проверка завершения (всегда).
- `references/backend-api.md` — доступ/IDOR, валидация входа, лимиты попыток, allowlist полей, webhook-подпись.
- `references/ponytail.md` — ядро дисциплины «наименьшее полное изменение»: scope, лестница 6 ступеней, правила, уровни lite/full/ultra, что нельзя резать.
- `references/container-hardening.md` — бинарные чеки Dockerfile (NON_ROOT, MULTI_STAGE, LEAN_FINAL, PIN_BASE, REPRO_DEPS) и k8s securityContext (SC_*).
- `references/rest-api-conventions.md` — REST-конвенции: существительные/методы/вложенность, конверт ошибки, пагинация/сортировка, версии + Deprecation/Sunset-заголовки.
- `references/solid-principles.md` — SOLID, DRY/KISS/YAGNI, composition, Law of Demeter, организация кода.
- `references/backend-data-integrity.md` — гонки read-then-write, UNIQUE, порядок локов, внешние вызовы вне транзакции, idempotency key, параллельный тест.
- `references/backend-migrations.md` — expand→contract, concurrent index, lock_timeout, batched backfill, CHECK/UNIQUE, append-only триггер, round-trip up/down/up.
- `references/backend-security.md` — JWT (подпись/exp/iss/aud), авторизация/404, лимиты и боты, CORS/CSP/HSTS, ответы и логи, версии API.
- `references/backend-external-calls.md` — таймауты, лимиты провайдера, bounded parallelism, safe retry, Session/async client, прогресс батча.
- `references/fail-loud.md` — без фейковых данных и ложного успеха, конкретные исключения, конфиг на старте, видимый фолбэк.
- `references/debugging.md` — воспроизведение, трассировка до root cause, поиск той же ошибки по репо, стоп после 2 попыток.
- `references/testing.md` — падающий тест до фикса, без ослабления assertion, реальная тестовая БД, отчёт команда+counts.
- `references/backend-postgres.md` — Postgres gotchas: индексы, пул/PgBouncer, EXPLAIN/work_mem, JSONB, партиционирование, RLS, FTS, репликация, расширения, pgvector/RAG.
- `references/backend-postgres-graph.md` — Apache AGE/openCypher (обёртка cypher(), agtype, search_path), онтология→граф→GraphRAG, миграция с Neo4j.
- `references/backend-migrate-oracle.md` — оценка и конвертация Oracle→PostgreSQL: режимы, non-negotiable, scope-детектор, Docker-тесты.
- `references/system-design-core.md` — цикл рассуждения, требования, оценки, масштаб, консистентность, хранилища, кэш, счётчики, ID, планировщик.
- `references/system-design-ops.md` — API, очереди/стримы, отказоустойчивость, наблюдаемость, логи, поиск, балансировка, DNS, CDN, blob, декомпозиция, диаграммы.
- `references/refactoring-smells.md` — каталог запахов + техники, чеклист поверх всего (Refactoring.Guru).
- `references/refactoring.md` — рефакторинг как поведение-сохраняющие малые шаги (Fowler).
- `references/design-complexity.md` — deep modules, сложность, information hiding (APoSD).
- `references/production-readiness.md` — таймауты, retry, circuit breaker, bulkhead, backpressure (Release It!).
- `references/legacy-code.md` — characterization, seam, sprout/wrap (Working Effectively with Legacy Code).
- `references/data-distributed.md` — source of truth vs derived, идемпотентность, репликация, партиционирование (DDIA).
- `references/pragmatic.md` — один владелец знания, ортогональность, tracer bullets, broken windows.
- `references/construction.md` — конструирование: типы, контроль потока, границы доверия, чемпионат по перфу (Code Complete).
- `references/backend-go.md` — Go: профили, архитектура, данные, Prometheus, тесты.
- `references/go-policy.md` — Go-политика: go.mod, package main, глобалы/init, стиль и идиомы, context, ошибки/%w/errors.Join, исходящий HTTP, bounded fan-out, Resolvable Config Struct, naming, internal/, deps/CI, codegen, graceful shutdown, observability floor, ADR, modern-go по версиям, библиотеки (README vs doc.go, semver).
- `references/go-architecture.md` — Go-архитектура: bounded-context hexagonal, layout'ы, port/adapter, обязательный wire.go, shared leaf packages, modular monolith, wiring-and-runtime, project layouts (service/CLI/library/script), тесты по слоям.
- `references/go-production-testing.md` — Go production-readiness (timeouts/retries/idempotency, error contract, health vs readiness, observability, config, secrets, миграции/транзакции/outbox, runbook), тесты (naming, testdata/golden, fuzz, gomock), code review (Critical/Important/Suggestion/Positive), repo-and-ci (required files, go tool pinning, golangci-lint, Actions, version stamping).
- `references/spellbook-backend.md` — архитектура, API, auth, БД/миграции контрактов, devops-excellence, observability/SRE, capacity, release, codebase-audit, secrets, supply-chain, SLO-runbook, метрики.
- `references/borghei-engineering.md` — deep-module-design, domain-modeling, interface-refinement, data-quality, bug-diagnosis, devops-workflow, docker-development, helm, release-manager, git-guardrails, doc-drift, pr-description, code-tour, prompt-engineer-toolkit, llm-cost, playwright-pro, batch-api.
- `references/engineering-patterns.md` — API/ошибки/auth, async-python/FastAPI-шаблоны, uv/пакеты, nodejs-backend, TS-типы, Postgres/миграции/SQL, e2e, git-advanced, CI/CD (GH Actions, GitLab CI, gitops), k8s/helm/terraform, observability (Prometheus/Grafana/tracing/SLO), secrets, SAST, monorepo, microservices, Temporal, Stripe, LLM (prompt/RAG/eval/LangChain).
- `references/rust-community.md` — Rust: ошибки/Result/panic, lifetimes, API-дизайн, review-чеклист, портирование, async, крейты, tooling.
- `references/python-pydantic-ai.md` — Python: Pydantic, Pydantic AI (агенты/тулы/тесты), Logfire, миграции с других SDK.
- `references/go-community.md` — Go из community-скиллов (samber, cxuu, hstack): точечные правила стиля/ошибок/context/конкурентности/перфа/данных/API/тестов/линта, библиотеки lo/mo/do/ro/slog/oops/hot, cobra/viper, dig/fx/wire, grpc/graphql/swagger.
- `references/go-mcp-agents.md` — Go MCP-серверы (go-sdk, typed tool handlers, two-channel errors, pagination, middleware, hardening) и AI-агенты (type-aligned composition, ReAct loop, топологии, state externalism, interrupt/resume).
- `references/backend-python.md` — Python: FastAPI, SQLAlchemy 2.0/Alembic, pytest, gates.
- `references/backend-python-patterns.md` — Python-идиомы, FastAPI, Pydantic, SQLAlchemy, pytest/API-тесты, Celery, Redis, async HTTP, миграции, Postgres cheat sheet.
- `references/backend-rust.md` — Rust: editions/gates, ownership, unsafe, tokio, axum, sqlx.

Ревью бэкенд-диффа — отдельный скилл `backend-review`.

## impulse-справочники (`references/impulse/`)

Влито из impulse (оригинальные SKILL.md + references; внутренние ссылки на `impulse-*` соответствуют этим папкам).

- `references/impulse/backend/` — SKILL.md + 40 файлов: `stores-{postgres,redis,clickhouse,minio,mongodb,neo4j,postgis}`, `events`, `jobs`, `realtime`, `search`, `scraping`, `caching`, `telegram`, `payments`, `payments-ru`, `temporal`, `grpc`, `notifications`, `observability`, `otel-collector`, `capacity-estimation`, `performance-triage`, `hardening-{go,node,python,rust}`, `layout`, `ladder`, `baseline`, `pre-code-gate`, `ai-tells-extended`, `deps`, `docs`, `git`, `testing`, `security-checklist`, `boundaries`, `platform-native`.
- `references/impulse/ai/` — `rag`, `qdrant`, `pgvector`, `llm-gateway`, `prompts`, `speech`, `mcp-server`, `mcp-security`, `subagents`.
- `references/impulse/security/` — `auth`, `authz`, `edge`, `privacy`, `rate-limit`, `secrets`.
- `references/impulse/devops/` — `compose`, `dockerfile`, `k3s`, `ci`, `gitlab-ci`, `deploy`, `cert-tls`, `backup`, `incident`, `loadtest`, `decay`.
- `references/impulse/legacy/` — `characterization`, `blast-radius`, `strangler-fig`, `agent-protocol`.
- `references/impulse/dependency-audit/` — vet-before-add + `supply-chain` (typosquatting, protestware, hijacked maintainer).
- `references/impulse/systematic-debug/`, `references/impulse/brainstorm/` — дисциплины процесса.
