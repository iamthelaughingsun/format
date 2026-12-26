---
name: documentation
description: "Use when writing or updating docs — README, setup guide, architecture note, API/CLI docs, docstring, comment, changelog, PR description: accurate, runnable, plain language, no invented features. Even if the change only touches code but alters endpoints, options, env or setup steps."
metadata:
  hermes:
    category: format
    tags: [format, docs]
  compatibility:
    hermes: true
    claude_code: true
    opencode: true
    gemini_cli: true
    antigravity: true
---

# documentation

## TL;DR — если прочитано только начало

- Документировать только построенное; каждую команду/флаг/путь/env сверять с
  исходником.
- Меняет эндпоинты, опции, env, шаги установки — обновить доки и `.env.example`
  в той же задаче.
- Без маркетинговых слов, воды и выдуманных фич; закончить, когда факты кончились.


Скилл для документации: README, setup-гайды, архитектурные заметки, API/CLI
доки, docstring’и, комментарии, changelog, описание PR. Цель — точный,
запускаемый и понятный текст; не маркетинг и не выдумка.

## Когда включать

Любая правка документации или прозы вокруг кода. Правка кода, которая меняет
эндпоинты/опции/env/setup — та же задача включает обновление доков.

## Точность

- Документировать только то, что построено. Читать реальные entry points,
  роуты, CLI-парсеры и конфиг; запланированное помечать как planned.
- Каждую команду, флаг, путь, порт и переменную окружения сверять с исходником;
  запускать команды, когда это безопасно, и говорить, какие не запускались.
- Меняет эндпоинты, опции, env, шаги установки → в той же задаче обновить
  подходящие доки и `.env.example` (плейсхолдеры, не реальные значения).
- Существующие заметки, которые ещё верны, не трогать — менять только
  устаревшее или запрошенное.

## Простой язык

- Сказать, что проект делает, что ему нужно, входы/выходы и известные пределы.
- Прямые глаголы (`is`, `has`, `returns`) вместо `serves as`, `stands as`,
  `boasts`, `features`.
- Убрать воду: «In order to» → «To», «Due to the fact that» → «Because»,
  «It is important to note that» — удалить.
- Без надутых слов (`delve`, `pivotal`, `testament`, `tapestry`, `seamless`,
  `robust`, `vibrant`, `groundbreaking`, `underscore`, `evolving landscape`,
  `enterprise-grade`); оставлять, если это точный термин («robust regression»).
- Осторожно с em-dash, жирным и искусственными тройками. Без эмодзи и
  декоративных разделителей, если не просили.
- Без чат-фраз («Great question!», «Certainly!», «I hope this helps!») и
  позитивной концовки («The future looks bright»); закончить, когда факты кончились.
- Разная длина предложений; тон и формат — как у существующих доков проекта.
- Для русской прозы — скилл `humanize-text` (слои лексики/ритма/голоса,
  факт-замок, блэклисты).

## Чеклист

- Каждое утверждение подтверждено исходником или запуском?
- Команды/флаги/пути/порты/env совпадают с кодом?
- Обновлены сопутствующие доки и `.env.example`?
- Нет маркетинговых слов, воды, чат-фраз и выдуманных фич?
- Формат и тон соответствуют докам проекта?

## Gotchas

- Команда, флаг или env, которых нет в исходнике, — не документация, а
  выдумка; проверяй и не запускал — скажи «не запускалось».
- placeholders в `.env.example` — без реальных значений.
- Не переписывай верные существующие заметки — только устаревшее или
  запрошенное.
- Эндпоинт/опция/env поменялись — доки и `.env.example` в том же PR/задаче.

## Когда что читать

База: `references/docs.md`, `references/project-docs.md`.

- Релизы и changelog → `releases.md`, `git-workflow.md`.
- Требования и спецификации → `prd.md`.
- Процессы разработки → `dev-workflows.md` (план→исполнение, TDD, debugging,
  review-циклы, session-handoff).
- Инструменты и диаграммы → `docs-toolkit.md` (README, C4, mermaid, openapi→TS,
  naming), `anthropic-tooling.md` (skill-creator, mcp-builder, webapp-testing).
- Проектная память (Obsidian) → `references/impulse/project-management/`,
  `references/impulse/wiki/`, `references/impulse/md-generator/`.
