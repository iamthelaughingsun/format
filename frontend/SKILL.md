---
name: frontend
description: "Use when building or changing frontend UI: existing UI kit and Figma contract first, anti-AI-UI checks, full state baseline."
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

Фронтенд-скилл с уклоном в unslop: интерфейс из существующей системы и
контракта дизайна, а не набор дефолтных «AI-красивых» приёмов.

## Когда включать

Любая UI-работа: компонент, страница, форма, дашборд, лендинг, вёрстка по
макету, тема, анимация. Правила ниже — всегда; глубина в `references/`.

## Стратегия UI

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

## Baseline каждой UI-фичи

- loading, empty, error, success;
- клавиатурная навигация и accessible names;
- reduced motion;
- узкая ширина и длинный текст;
- SSR/hydration, если framework его использует;
- существующие токены и component API;
- результат увиден рендером (скриншот/дамп), а не только код.

## Глубина

- `references/frontend-rules.md` — UI strategy, Figma contract, reuse, AI-tell checks, baseline.
- `references/accessibility.md` — семантика, заголовки, фокус, клавиатура, контраст, WCAG 2.2, формы, reduced-motion, CLS.
- `references/typescript-react.md` — типизация компонентов/хуков/событий/рефов, discriminated unions, React 19.
- `references/react-vite.md` — Vite config, vendor-чанки, code splitting, ассеты, env, бюджет бандла.
- `references/state-management.md` — TanStack Query (keys, mutations, optimistic, pagination) + Zustand (selectors, persist без секретов).
- `references/tailwind.md` — mobile-first, container queries, dark mode токенами, cn (clsx+merge), v4.
- `references/seo.md` — Core Web Vitals, meta/canonical/sitemap, JSON-LD, SPA-рендеринг.
- `references/design-ops.md` — дизайн-системы: токены/дрейф/audit, компоненты (API-валидатор, deprecation, codemod, version-bump), governance, design-to-code-check, вкус/restraint/slop-audit, моушн-стек (framer-motion, gsap, threejs-r3f, webgl).
- `references/ui-artifacts.md` — визуальные артефакты: одностраничные HTML, canvas, темы, бренд-гайды, web-artifacts-builder, algorithmic-art, gif.
- `references/mobile/ios-swiftui.md` — Swift 6, SwiftUI-архитектура/лейаут/навигация/анимации, Liquid Glass, SwiftData/CoreData, CloudKit, networking, a11y, Swift Testing.
- `references/mobile/ios-audits.md` — процедуры аудита iOS (Axiom): concurrency, memory, energy, storage, layout/nav, a11y, iap, privacy, crash/perf/test-анализ.
- `references/mobile/ios-product.md` — App Store/ASO, монетизация, paywall/подписки, приватность и privacy manifests, аналитика, релиз/бета.
- `references/mobile/kotlin-compose.md` — Kotlin, Android-архитектура, Jetpack Compose, производительность, футганы, тесты.
- `references/mobile/react-native.md` — RN: архитектура, навигация, списки, анимации, perf, нативные модули, Expo/bare.
- `references/mobile/flutter.md` — Flutter: проект, состояние, роутинг, тесты, сборка/релиз.
- `references/mobile/mobile-ui.md` — Apple HIG-ревью и чеклисты мобильного UI/UX.
- `references/spellbook-ui.md` — app-ui-design, figma-to-code, form-motion, react-best-practices, hooks, css-debug, motion-stack, HUD.
- `references/unslop-extras.md` — awwwards/refactoring-ui/material-3, anti-slop чеклисты, prototype-to-figma, иконки, типографика/цвет, mobile/uni-app, UX-скиллы.
- `references/ts-api-ecosystem.md` — API-дизайн/надёжность (idempotency, pagination, versioning, rate-limit, contract-testing), OAuth/CSRF/XSS/headers, Bun, Nuxt 4/TanStack/shadcn/zod, vitest/playwright/mutation, perf/SEO/PWA.
- `references/design-principles-extra.md` — принципы, движения (модернизм, баухаус и др.), архетипы, brand-systems, premium-SaaS, rapid-prototyping.
- `references/vue-nuxt.md` — Vue 3.5+/Nuxt 4/Nitro/Nuxt UI/Content/i18n/SEO, Pinia, VueUse, Reka UI, Regle, UnoCSS, Vitest, Vite.
- `references/ts-stack.md` — NestJS, Next.js App Router, React patterns, Drizzle, better-auth, zod, shadcn-ui, tailwind-паттерны, turborepo/nx, AWS CDK/Lambda, TS-security-review.
- `references/design-taste.md` — ремесло вкуса: шкалы/типографика, цвет, анимация, 11 стилевых пресетов, image-direction, процесс brief→craft→polish.
- `references/ux-laws.md` — законы UX с числами: Fitts/Hick/Miller/Jakob/Тёслер/Peak-End/Zeigarnik/Doherty/serial-position, гештальт, сетки/шкалы, состояния, формы, навигация, онбординг, gesture/conversational UX.
- `references/frontend-testing.md` — Vitest/RTL/MSW: AAA, изоляция, ассерты, фабрики, моки границ.

Ревью фронтенд-диффа — отдельный скилл `frontend-review`.

## impulse-справочники (`references/impulse/`)

Влито из impulse (оригинальные SKILL.md + references). Стек-канон: Vue 3 / Nuxt 4 / Tailwind v4.

- `references/impulse/frontend/` — SKILL.md + `components`, `composables`, `pinia`, `design-contract`, `registers`, `preflight`, `tokens`, `typography`, `typography-cjk`, `content`, `forms`, `motion`, `motion-craft`, `gsap-api`, `gsap-plugins`, `images`, `image-pipeline`, `redesign`, `reference-critique`, `reference-mining`, `visual-forensics`, `brand-extraction`, `brand-systems-catalog`, `interface-audit`, `rendering-pwa`, `rtl-i18n-ui`, `seo-i18n`, `ux-laws`, `vocabulary`, `template-catalog`, `ai-tells`, `ai-tells-extended`, `ai-code-smells`, `design-systems/` (EN DESIGN.md + USAGE.md ~150 брендов, `_schema`).
- `references/impulse/mobile/` — Flutter, RN, native (Kotlin/Swift), KMP, app-store, apk-security-review, hardening-mobile, audits, flutter-games.
- `references/impulse/clone/` — клонирование сайтов: assessment, design-dna, effect-extraction, static-mirror, legal, self-reference + scripts/.
- `references/impulse/artifact/` — single-file HTML артефакты: genres, palette, dark-mode, animated-connectors, export-toolbar, gallery, handoff, pan-zoom.
