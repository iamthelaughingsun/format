---
name: frontend-review
description: "Use when reviewing a frontend diff or PR: UI states, accessibility, AI-tell UI checks, layout, hydration and security risks, with file:line findings. Even if the user only says «посмотри дифф» or pastes code without a question. Not for writing the fix (frontend)."
metadata:
  hermes:
    category: format
    tags: [format, review, frontend]
  compatibility:
    hermes: true
    claude_code: true
    opencode: true
    gemini_cli: true
    antigravity: true
---

# frontend-review

## TL;DR — если прочитано только начало

- Только дифф и связанный код; каждый finding — `file:line` + сценарий + фикс,
  с позитивной заменой для AI-tell.
- Severity: BLOCK / WARN / INFO. Статусы: все четыре состояния UI.
- Claim без вывода не принимается; фиделити к контракту, если макет — контракт.


Ревью фронтенд-диффа/PR: корректность, состояния, доступность, качество
дизайна и AI-tell UI. Цель — что сломается у пользователя и что можно не
писать.

## Гейты

1. **Scope.** Изменённые файлы из `git diff --name-only base..HEAD`.
2. **Linters раньше ручного стиля.** eslint/typecheck/stylelint по конфигу
   проекта; конфиг авторитетен.
3. **Окружение прочитано.** framework и версия (React/Vue/Nuxt), UI-kit,
   дизайн-система, SSR/CSR — до версионно-специфичных правил.
4. **Expanded read.** Перед Major/Critical прочитать весь компонент и его
   потребителей.
5. **Evidence per finding.** `file:line`; «unused» → поиск ссылок; «missing» →
   проверка родителя/фреймворка.
6. **Output contract.** Нумерованные находки, severity на каждой.

## Что проверять в UI

- состояния: loading, empty, error, success — все четыре, а не только happy path;
- клавиатура, focus, accessible names, семантика (не `div` с onClick);
- reduced motion, контент без JS-анимации;
- узкая ширина, длинный текст, переполнение;
- SSR/hydration: `window`/DOM без guard, дата/случайность в разметке;
- токены и component API проекта вместо случайных значений;
- reuse: дубль существующего компонента, отдельные Mobile/Desktop деревья;
- фиделити к Figma, если макет — контракт; отклонения — явно.

## AI-tell UI (флагать как WARN, если не требуются дизайном)

В каждом finding — позитивная замена: что использовать вместо (компонент кита,
токен, иконку системы, семантический тег).


- фиолетово-синие градиенты, glow, blobs, particles как дефолт;
- декоративные badge/пилюли/статус-точки и eyebrow-заголовки без смысла;
- три одинаковые иконко-карточки вместо структуры по контенту;
- эмодзи вместо иконок системы; icon-only без accessible name;
- произвольные radius/shadow/color вне шкалы;
- copy-пустышки: «Seamless», «Elevate», «Unlock the power»;
- анимации без reduced fallback и скрытый до JS контент.

Не объявлять AI-tell по вкусу: брендовый дизайн может быть намеренно плотным
и градиентным — тогда проверяются fidelity, a11y, performance.

## Severity и формат

- **BLOCK** — баг, нарушение контракта, дыра, недоступный контроль.
- **WARN** — риск, сломанное состояние, плохой edge case, оверинжиниринг.
- **INFO** — стиль, нейминг, мелочи.

```text
<tag> file:line — что наблюдается. Почему это проблема. Минимальный фикс.
```

## Правила дисциплины

- Single-pass; только дифф и связанный код; net-new = Informational.
- Re-review — только верификация старых findings.
- Claim без вывода (`works`, `passes`) не принимается.
- Security/privacy-категории (XSS, auth bypass, PII в логах) — из общего
  ревью-протокола, см. `references/security-review.md`.

## Gotchas

- Проверяй все четыре состояния (loading/empty/error/success), а не только
  показанный сценарий.
- `div` с onClick и icon-only без accessible name — это BLOCK, не стиль.
- Date/random в разметке и `window` без guard — hydration-риск, проверяй даже
  если выглядит ок.
- AI-tell по вкусу не объявляется: брендовый дизайн может быть намеренно
  плотным; тогда судишь по fidelity/a11y/perf.
- Re-review — только проверка прошлых findings.

## Когда что читать

База: `references/process.md`, `references/mechanical-checks.md`,
`references/verification.md`, `references/frontend-rules.md`.

- Мобильные экраны (HIG, a11y-чеклист) → в скилле `frontend`, файл `mobile/mobile-ui.md`.
- E2E/Playwright → `e2e-playwright.md`.
- Треды PR и CI-цикл → `pr-loop.md`.
- Безопасность → `security-review.md` (XSS, PII, auth).
- Аудит всего репо → `lean-review.md`, `repo-audit.md` (из backend-review).

Фронтенд-правила кода — скилл `frontend`; бэкенд — `backend-review`.
