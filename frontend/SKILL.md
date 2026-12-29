---
name: frontend
description: "Use when building or changing frontend UI — component, page, form, dashboard, landing, layout from mockup, theme, animation — or a mobile screen (SwiftUI, Compose, React Native, Flutter): existing UI kit and Figma contract first, anti-AI-UI checks, full state baseline. Even if the user only says «сделай красиво». Not for reviewing a diff (frontend-review)."
license: MIT
metadata:
  hermes:
    category: format
    tags: [format, frontend]
  compatibility:
    hermes: true
    claude_code: true
    opencode: true
    gemini_cli: true
    antigravity: true
---

# frontend

## TL;DR — если прочитано только начало

- Сначала существующий UI-kit / компоненты проекта, Figma — контракт.
- Каждая фича: loading, empty, error, success; клавиатура, a11y, reduced
  motion; проверка рендером, а не только кодом.
- Без запроса дизайна — никаких дефолтных «AI-красивых» приёмов; запрет — с
  заменой.


Фронтенд-скилл с уклоном в unslop: интерфейс из существующей системы и
контракта дизайна, а не набор дефолтных «AI-красивых» приёмов.

## Стратегия UI: YAGNI-лестница интерфейса

Основной путь — существующий UI-kit или компоненты проекта. Не писать
компоненты с нуля ради отличия: агенты получают несогласованные состояния,
проблемы accessibility и рассыпанные токены.

Разрешённые пути по убыванию: существующий UI-kit → framework-kit →
composable accessible primitives → импорт из Figma, если Figma — контракт →
новый компонент только если в проекте нет подходящего.

Перед новым Button/Card/Dialog/Input/Table: найти существующий → проверить
его states и API → расширить или скомпоновать → создать новый только при
доказанном отличии поведения.

## Figma как контракт

Если пользователь просит перенос макета: сохранять authored layout, tokens и
states, не «улучшать» дизайн по вкусу агента, отмечать отклонения. Hard floors
(a11y, security, responsive, reduced motion) остаются; при конфликте —
спросить или записать deviation. Результат проверять рендером, а не только
кодом.

## Anti-AI-UI: чего не делать без требования дизайна

Форма: запрет + чем заменить. Вместо перечисленного — компоненты и токены
кита, структура из контента, иконки системы, семантика. Список запретов без
замены модель исполняет хуже.

- фиолетово-синие градиенты, glow, blobs, particles, декоративные фоны;
- случайные radius/shadow/color, не совпадающие с токенами системы;
- Inter + фиолетовый акцент + центрированный hero как дефолт;
- три одинаковые карточки с иконками-эмодзи вместо структуры по контенту;
- «декоративные» бейджи, статус-точки, eyebrow-заголовки и нумерация без смысла;
- контент, невидимый до запуска JS/анимации;
- анимация без reduced-motion fallback;
- icon-only controls без accessible name;
- кликабельный `div` вместо семантического элемента;
- native confirm/select там, где kit требует Dialog/Select;
- hydration-sensitive дата/случайность без стабильного значения.

Не объявлять AI-tell только по вкусу: брендовый или Figma-дизайн может
намеренно быть плотным, градиентным, нестандартным — тогда проверяются
fidelity, a11y, performance, correctness.

## Validation loop

После **каждой** правки: прогон gates (lint/typecheck/тесты; для UI — рендер) →
читай фактический вывод → если упало, чини причину и повторяй → стоп, когда
зелёное. Не ослаблять проверку и не заявлять `works` без вывода.

## Baseline каждой UI-фичи

- loading, empty, error, success;
- клавиатурная навигация и accessible names;
- reduced motion;
- узкая ширина и длинный текст;
- SSR/hydration, если framework его использует;
- существующие токены и component API;
- результат увиден рендером (скриншот/дамп), а не только код.

## Gotchas

- Перед новым компонентом — grep по UI-kit: дубли часто уже есть под другим
  именем (`Sheet` vs `Drawer`).
- Стек проекта решает: не приносить Tailwind в проект на CSS-модулях, не
  приносить shadcn туда, где свой kit.
- Импорт из Figma — это контракт, а не повод для «редизайна».
- После правки проверять рендером; зелёный typecheck не доказывает вёрстку.

## Когда что читать

База: `references/frontend-rules.md`, `references/accessibility.md`,
`references/ux-laws.md`.

- React/TS → `typescript-react.md`, `react-vite.md`, `state-management.md`,
  `tailwind.md`, `frontend-testing.md`, `ts-api-ecosystem.md`, `ts-stack.md`.
- Vue/Nuxt → `vue-nuxt.md`, `tailwind.md`.
- Дизайн, вкус, UI-система → `design-taste.md`, `design-ops.md`,
  `design-principles-extra.md`, `ui-artifacts.md`, `spellbook-ui.md`,
  `unslop-extras.md`, `seo.md`.
- Дизайн-скиллы для слабых моделей → `references/design/impeccable.md`
  (команды, PRODUCT/DESIGN.md, детектор 62 правил), `hallmark.md` (50 тем, гейты
  Floor/Reflex/Finish, browser lint), `emil.md` (движение и микровзаимодействия),
  `design-sense.md` (направление от субъекта, makeover), `design-engineer.md`
  (ремесло/метрики), `design-skills-mini.md` (8 мелких репо: anti-slop, reverse-engineer,
  ai-friendly, premium).
- Мобильное → `references/mobile/`: `ios-swiftui.md`, `ios-audits.md`,
  `ios-product.md`, `kotlin-compose.md`, `react-native.md`, `mobile-ui.md`.
- Flutter/Dart — отдельный скилл `flutter` (архитектура, состояние, сеть,
  навигация, адаптив, анимации, тесты, Dart, ревью).
- impulse-справочники → `references/impulse/frontend/` (`components`,
  `composables`, `pinia`, `design-contract`, `registers`, `preflight`, `tokens`,
  `typography*`, `content`, `forms`, `motion*`, `gsap-*`, `images*`,
  `redesign`, `reference-critique`, `reference-mining`, `visual-forensics`,
  `brand-extraction`, `brand-systems-catalog`, `interface-audit`,
  `rendering-pwa`, `rtl-i18n-ui`, `seo-i18n`, `vocabulary`, `template-catalog`,
  `ai-tells*`, `ai-code-smells`, `design-systems/`), `references/impulse/mobile/`,
  `references/impulse/clone/`, `references/impulse/artifact/`.

Ревью фронтенд-диффа — отдельный скилл `frontend-review`.
