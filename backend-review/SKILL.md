---
name: backend-review
description: "Use when reviewing a backend diff or PR, or auditing backend security and code quality: evidence-gated findings with file:line, BLOCK/WARN/INFO, security/privacy pass, PR comment loop. Even if the user only says «посмотри дифф» or pastes code without a question. Not for writing the fix (backend)."
metadata:
  hermes:
    category: format
    tags: [format, review, backend]
  compatibility:
    hermes: true
    claude_code: true
    opencode: true
    gemini_cli: true
    antigravity: true
---

# backend-review

## TL;DR — если прочитано только начало

- Только дифф и связанный код; каждый finding — `file:line` + failure-
  сценарий + минимальный фикс.
- Severity на каждом: BLOCK / WARN / INFO. Одна строка на finding.
- Claim без вывода не принимается; «unused» — гипотеза до grep’а.


Ревью бэкенд-диффа/PR. Цель — то, что сломается в проде, и то, что можно не
писать. Лучший исход ревью — diff стал короче.

## Когда это ревью

Наблюдаемая поломка → systematic debug, не ревью. Аудит всего репозитория →
shrink. Сторонние зависимости (CVE, supply chain) → dependency audit.

## Гейты

1. **Scope.** `git diff --name-only base..HEAD`. Пусто → сказать прямо.
2. **Linters раньше ручного стиля.** Прогнать конфиг проекта по изменённым
   файлам; конфиг авторитетен.
3. **Окружение прочитано.** go.mod / pyproject.toml / Cargo.toml до
   версионно-специфичных правил.
4. **Expanded read.** Перед Major/Critical прочитать весь enclosing-символ.
5. **Evidence per finding.** `file:line` из текущего дерева; «unused» →
   поиск ссылок; «missing» → проверка фреймворка.
6. **Output contract.** Нумерованные находки, severity на каждой.

## Четыре фазы

1. Контекст — задача, файлы, режим, контракт.
2. High-level — решена ли задача: слой без поведения, дубль, обобщено ли правило.
3. Построчно — границы входа, ошибки, состояния, гонки, ресурсы, пустое/ноль/отрицательное/boundary.
4. Итог — файл/строка, наблюдаемое поведение, минимальный фикс.

## Severity и формат

- **BLOCK** — баг, потеря данных, дыра, нарушение контракта.
- **WARN** — риск, оверинжиниринг, необработанный edge case, claim без доказательства.
- **INFO** — стиль, нейминг, мелочи.

```text
<tag> file:line — что наблюдается. Почему это проблема (failure scenario). Минимальный фикс.
```

Одна строка на finding. Claim без вывода (`works`, `passes`, `green`) не
принимается.

## Правила дисциплины

- Single-pass: все findings за один проход; «а что после фикса?» — включить сразу.
- Только дифф и напрямую связанный код; net-new код (модули, тесты, зависимости,
  протоколы) = Informational, не блокер.
- Re-review — только верификация старых findings, без новых.
- Отличать «неправильно» от «другой стиль»; при неуверенности — убрать finding.

## Security и privacy

Trust boundary: HTTP-поля, файлы, webhook payloads — untrusted; БД, кэш,
admin-конфиг — semi-trusted; только env и константы — trusted. 20
security-категорий (CWE) и 10 privacy (GDPR) с suppression-правилами и порогом
уверенности 0.8 — в `references/security-review.md`. Там же: SQL injection,
XSS, SSRF, auth bypass/IDOR, десериализация, crypto misuse, гонки, PII в
логах, retention, re-identification.

## Gotchas

- Не находишь строку — перечитай файл; `file:line` обязан существовать в
  текущем дереве.
- Перед «unused» — grep по тестам, фикстурам, конфигу, строкам.
- Net-new код (новые модули, тесты, зависимости) — INFO, не блокер; блокер —
  только сломанное/дырявое в изменённом.
- Re-review — только проверка прошлых findings, без нового списка.
- Формат без failure-сценария — удалить finding, а не ослаблять его.

## Когда что читать

База: `references/process.md`, `references/mechanical-checks.md`,
`references/verification.md`, `references/lean-review.md`.

- Безопасность → `security-review.md` (30 категорий, trust boundaries),
  `security-diff-pass.md` (3 прохода по диффу, kill-chain), `security-audit.md`
  (полный аудит + триаж), `security-audit-catalog.md` (чеклисты по областям),
  `llm-security.md` (LLM/RAG/MCP), `security-tooling.md` (Semgrep, CodeQL,
  SARIF, variant-analysis).
- AI-код и долг → `code-slop.md`, `technical-debt.md`, `test-slop.md`.
- Аудиты и чистка → `repo-audit.md` (весь репозиторий), `audit-checklists.md`
  (чеклисты по темам), `shortcut-debt.md` (ledger `shortcut:`).
- Процесс ревью и PR → `pr-loop.md`, `review-playbooks.md` (роли, multi-pass,
  тон комментариев), `references/impulse/review/` (ai-bug-patterns-be/fe,
  api-misuse-resistance, intent-reconstruction, review-process, tags).

Бэкенд-правила кода — скилл `backend`; фронтенд — `frontend-review`.
