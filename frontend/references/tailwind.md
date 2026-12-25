# Tailwind CSS v4 / v3: паттерны

Источник: AsyrafHussin/agent-skills (tailwind-best-practices).

## Responsive

- Mobile-first; брейкпоинты по возрастанию (`sm` → `md` → `lg`).
- Container queries (`@container`, `@min-*`/`@max-*`) для компонентов.
- Fluid-типографика — `clamp()` / `--text-*` из темы.
- `aspect-ratio`, grid-система.

## Dark mode

- v4: по умолчанию `prefers-color-scheme`; ручной тумблер — `@custom-variant dark`
  (v3: `darkMode: 'class'`).
- Семантические токены цветов для обеих тем (не `dark:` на каждый класс
  россыпью, где есть токены).
- Плавный переход темы; проверять контраст в обеих темах.

## Компоненты

- Условные классы — `clsx` + `tailwind-merge` (`cn`-хелпер), чтобы не конфликтовали.
- Варианты (button/card/form/modal/nav/table) — через варианты/классы, не копипаст.
- Размеры/состояния (hover, focus-visible, disabled, loading) заданы явно.

## Конфигурация

- v3 legacy: extend vs override, свои цвета/шрифты/спейсинг, плагины.
- v4: `@theme`, CSS-переменные, `@plugin`.

## Миграция v4

- Знать изменения v4 (утилиты, theme, конфиг в CSS), проверять сборку.

## Чеклист

- Mobile-first, брейкпоинты по возрастанию; container queries где уместно?
- Тёмная тема через токены/`prefers-color-scheme`, контраст проверен?
- `cn` (clsx+merge), варианты вместо копипаста; состояния заданы?
