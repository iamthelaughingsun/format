---
name: documentation
description: "Use when writing or updating docs, README, API/CLI docs, docstrings, changelog, PR descriptions: accurate, runnable, plain language."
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

## Глубина

- `references/docs.md` — полные правила точности, стиля и примеры (источник:
  Ganesh-Dark ai-coding-agent-skills, proper-code-and-docs).
- `references/releases.md` — semver, манифесты/листинги, changelog, проверки
  перед релизом (источник: microsoft/postgres-skills, update-plugin-release).
- `references/dev-workflows.md` — brainstorming→план→исполнение, subagent-driven dev, TDD, systematic-debugging, verification-before-completion, приём/запрос ревью, worktrees, parallel agents, writing-skills, session-handoff, requirements-clarity.
- `references/docs-toolkit.md` — README, C4-диаграммы, mermaid/drawio/excalidraw, openapi→TS, schema-designer, naming-analyzer, web→markdown, marp, obsidian-правила.
- `references/anthropic-tooling.md` — doc-coauthoring, skill-creator (структура скилла), mcp-builder, webapp-testing (Playwright), claude-api.
- `references/git-workflow.md` — Conventional Commits, атомарные коммиты, ветки, PR, история.
- `references/prd.md` — PRD: 6-шаговый workflow, 12 секций, измеримые критерии, out-of-scope.
- `references/project-docs.md` — структура docs/, имена, essential files, гигиена/AI-slop, ledger чистки, lifecycle/ADR.

## impulse-справочники (`references/impulse/`)

- `references/impulse/project-management/` — spec-driven (спек вместо спринтов), `adr`, `playbooks`, `templates`, `review`, `conventions`, `self-reference`.
- `references/impulse/wiki/` — Obsidian-vault как проектная вики: structure, MOC, vault-health, bases, canvas, capture-and-atomize, cli + scripts/.
- `references/impulse/md-generator/` — Obsidian Flavored Markdown: properties, syntax, callouts, embeds, doc-types, style.
