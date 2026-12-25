---
name: backend-review
description: "Use when reviewing a backend diff or PR: evidence-gated findings, severity, security/privacy check, PR loop."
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

## Глубина

- `references/process.md` — фазы, гейты, полнота, severity, фидбэк.
- `references/mechanical-checks.md` — secrets/SAST/OSV/линтеры до ручного чтения.
- `references/verification.md` — anti-confabulation, верификация по типам issue, калибровка.
- `references/security-review.md` — 30 категорий, trust boundaries, 7 suppression-правил.
- `references/pr-loop.md` — треды + CI → фиксы → push → ответ в каждом треде.
- `references/code-slop.md` — вкусовой аудит AI-кода: narration-комментарии, generic-имена, оверинжиниринг, defensive overdose, test slop, стилевые отпечатки (CLEAN/SUSPICIOUS/INFLATED/CRITICAL).
- `references/technical-debt.md` — аудит долга по 10 категориям + ranked ledger (effort × impact, P0–P3).
- `references/test-slop.md` — прореживание раздутого тест-сьюта: evidence ladder, mutation-gate, ledger KEEP/MERGE/STRENGTHEN/DELETE.
- `references/lean-review.md` — ревью изменения с порядком correct→safe→load→tested→fast→lean, проверка вызывающих/тестов, группы Must/Should/Nice.
- `references/repo-audit.md` — аудит всего репозитория: карта, 6 категорий, ≤20 находок с file:line и fix, Verdict/Lean/Not checked.
- `references/shortcut-debt.md` — ledger `shortcut:`/`ponytail:` комментариев (grep, ceiling/upgrade, тег no-trigger).
- `references/security-diff-pass.md` — security-проход по диффу: 3 прохода (YAGNI-код, новые зависимости, ≤3 находки), слои Layer 4→0, kill-chain Stage 1–4, kind, break-risk + validation caveat.
- `references/audit-checklists.md` — чеклисты аудитов (khasky): архитектура, БД, зависимости, перф, приватность, test-gap, a11y, SEO/landing, leaks, claims, slop, code-standards, error/logging, doc-style, root-cause, regression-sweep, plan-simplify, git.
- `references/security-tooling.md` — Semgrep (правила/создание/CI), CodeQL, SARIF, variant-analysis, supply-chain-risk-auditor, threat-model, insecure-defaults, sharp-edges, vuln-report, differential-review, fp-check.
- `references/security-audit-catalog.md` — аудиторские чеклисты по областям: API/бизнес-логика/OWASP, CI-CD/supply-chain/secrets, cloud/container/IAM, код (native-review, variant-analysis, fuzzing), приватность/PCI/HIPAA/CSF, threat-model, triage/incident, recon/pentest.
- `references/llm-security.md` — LLM/RAG/MCP-безопасность: indirect prompt injection, guardrails, poisoning, vector/embedding-слабости, MCP tool poisoning/rug-pull, model extraction, rate limiting.
- `references/review-playbooks.md` — плейбуки ревью: роли/панели, multi-pass, чеклисты по категориям, тон комментариев, PR-кит, follow-up.
- `references/security-audit.md` — полный аудит безопасности проекта + триаж находок (доказать/опровергнуть/переоценить, self-contained отчёт).

Бэкенд-правила кода — скилл `backend`; фронтенд — `frontend-review`.

## impulse-ревью (`references/impulse/review/`)

- `SKILL.md` — ревью диффа по правилам impulse: доменный auto-detect, теги, вердикт, два доп. прохода.
- `references/ai-bug-patterns-be.md`, `ai-bug-patterns-fe.md` — AI-типичные баги.
- `references/api-misuse-resistance.md` — устойчивость API к неправильному использованию.
- `references/intent-reconstruction.md` — восстановление намерения автора.
- `references/review-process.md`, `references/tags.md`.
