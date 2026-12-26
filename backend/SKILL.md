---
name: backend
description: "Use when writing, changing or fixing backend or server-side code — API/endpoint, service, worker, consumer, migration, DB query, background job, deploy config, CLI tool, script, one-off data processing (CSV/JSON/etc.), any Go/Python/Rust change. YAGNI ladder first (smallest complete diff), then language gates. Even if the user only describes the symptom. Not for reviewing a diff (backend-review), UI (frontend) or docs (documentation)."
license: MIT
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

## TL;DR — если прочитано только начало

- YAGNI-лестница: не добавлять → своё → stdlib → платформа → зависимость →
  одна функция → абстракция.
- Минимальный полный дифф: вызывающие, тесты, фикстуры. `grep` вызывающих
  перед сменой сигнатуры.
- После каждой правки: gates языка + фактический вывод. Без вывода — не `done`.


Бэкенд-скилл с уклоном в ponytail: YAGNI, меньше кода, короткий дифф, никакой
спекулятивной архитектуры.

## YAGNI-лестница

Остановиться на первой ступени, которая решает задачу:

1. не добавлять — YAGNI;
2. переиспользовать существующее в проекте;
3. стандартная библиотека;
4. примитива платформы;
5. одна установленная зависимость;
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
контракта, калибровку реального железа.

## Ceiling marker

Сознательно упростил с известным пределом — оставить рядом:

```text
// format: <текущее ограничение>, <условие перехода>
```

## Порядок работы

1. Прочитать модуль и окружение (go.mod / pyproject.toml / Cargo.toml), а не
   только точку правки; найти уже существующий код под задачу.
2. Минимальный полный дифф: правка в существующем месте лучше нового слоя;
   доделать ломающихся вызывающих, тесты и фикстуры, которые она задевает.
3. Прогнать gates языка из профиля: format/lint, type-check, тесты.
4. Проверить edge cases: пустое, ноль, отрицательное, boundary, гонка.
5. Отчёт: что изменено, чем подтверждено, что осталось.

## Gotchas

- Перед сменой сигнатуры/возврата/поведения — `grep` всех вызывающих: правка
  может ломать код, которого нет в диффе.
- Баг-фикс: чинить root cause один раз в общем коде, а не в одном вызывающем.
- «Unused»/«safe to remove» — гипотеза до grep’а по тестам, фикстурам, конфигу
  и строковым/dynamic-ссылкам.
- Профиль языка читать до первой правки: версионно-специфичные правила часто
  важнее общего вкуса.
- Тривиальный хелпер с одним вызовом, обёртка над одной функцией библиотеки —
  не нужны.

## AI-code smells

Проверять конкретику, а не «похоже на AI»: слой без нового поведения,
интерфейс с одним использованием, дубль существующего компонента, мёртвые
параметры и флаги, общий helper с одним вызовом, комментарии-пересказ,
defensive-код без сценария отказа, swallowed errors, retry без timeout и
backoff, sync I/O в async, глобальное состояние вместо request-scope,
магические числа вместо токена/конфига, «production-ready» без теста.

Каждый finding — файл/строка, наблюдаемое поведение, минимальный фикс.
«Можно улучшить архитектуру» без failure scenario — не finding.

## Validation loop

После **каждой** правки: прогон gates (lint/typecheck/тесты; для UI — рендер) →
читай фактический вывод → если упало, чини причину и повторяй → стоп, когда
зелёное. Не ослаблять проверку и не заявлять `works` без вывода.

## Проверка перед done

- реализовано общее правило задачи, а не только пример;
- новые API подтверждены кодом, документацией или тестом;
- пустые, нулевые, отрицательные и boundary-входы обработаны или scope записан;
- claims `works`/`passes` подкреплены фактическим выводом;
- изменены только файлы в scope.

## Когда что читать

База (всегда): `references/engineering-rules.md`, `references/ponytail.md`.

- Go → `references/backend-go.md`, `go-policy.md`, `go-architecture.md`,
  `go-community.md`, `go-production-testing.md`, `go-mcp-agents.md`.
- Python → `references/backend-python.md`, `backend-python-patterns.md`,
  `python-pydantic-ai.md`.
- Rust → `references/backend-rust.md`, `rust-community.md`.
- API и контракт → `rest-api-conventions.md`, `backend-api.md`,
  `solid-principles.md`.
- Безопасность и контейнеры → `backend-security.md`, `container-hardening.md`.
- Данные и БД → `backend-data.md`, `backend-data-integrity.md`,
  `backend-migrations.md`, `backend-postgres.md`, `backend-postgres-graph.md`,
  `backend-migrate-oracle.md`, `data-distributed.md`.
- Тесты, отладка, ошибки → `testing.md`, `backend-tests-debug.md`,
  `debugging.md`, `fail-loud.md`.
- Внешние вызовы и прод → `backend-external-calls.md`,
  `production-readiness.md`.
- Архитектура и книги → `design-complexity.md`, `refactoring.md`,
  `refactoring-smells.md`, `legacy-code.md`, `pragmatic.md`, `construction.md`,
  `system-design-core.md`, `system-design-ops.md`, `engineering-patterns.md`,
  `spellbook-backend.md`, `borghei-engineering.md`.
- Домены и хранилища (`references/impulse/backend/`) → `stores-*`, `events`,
  `jobs`, `realtime`, `search`, `scraping`, `caching`, `telegram`, `payments*`,
  `temporal`, `grpc`, `notifications`, `observability`, `otel-collector`,
  `capacity-estimation`, `performance-triage`, `hardening-*`, `layout`,
  `ladder`, `baseline`, `pre-code-gate`, `ai-tells-extended`, `deps`, `docs`,
  `git`, `testing`, `security-checklist`, `boundaries`, `platform-native`.
- AI/LLM → `references/impulse/ai/` (rag, qdrant, pgvector, llm-gateway,
  prompts, speech, mcp-server, mcp-security, subagents), `go-mcp-agents.md`.
- Секьюрити и devops → `references/impulse/security/` (auth, authz, edge,
  privacy, rate-limit, secrets), `references/impulse/devops/` (compose,
  dockerfile, k3s, ci, gitlab-ci, deploy, cert-tls, backup, incident, loadtest,
  decay).
- Процесс → `references/impulse/legacy/` (characterization, blast-radius,
  strangler-fig), `references/impulse/dependency-audit/`,
  `references/impulse/systematic-debug/`, `references/impulse/brainstorm/`.

Ревью бэкенд-диффа — отдельный скилл `backend-review`.
