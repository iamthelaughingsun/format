---
name: frontend-review
description: "Use when reviewing a frontend diff or PR: UI states, a11y, AI-tell UI checks, layout and hydration risks."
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

## Глубина

- `references/process.md` — фазы, гейты, severity, формат finding'а.
- `references/mechanical-checks.md` — механический слой до ручного чтения.
- `references/verification.md` — anti-confabulation, верификация по типам issue.
- `references/frontend-rules.md` — UI strategy, Figma contract, AI-tell checks, baseline.
- `references/security-review.md` — security/privacy-категории (XSS, PII, auth).
- `references/e2e-playwright.md` — локаторы по роли, storage state, web-first ассерты, формы, флаки.
- `references/lean-review.md`, `references/repo-audit.md` — те же протоколы, что в backend-review (порядок correct→safe→load→tested→fast→lean).

Фронтенд-правила кода — скилл `frontend`; бэкенд — `backend-review`.
