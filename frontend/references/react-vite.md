# React + Vite: сборка, сплиттинг, ассеты

Источник: AsyrafHussin/agent-skills (react-vite-best-practices).

## Build

- Конфиг Vite 8 (`rolldownOptions`, `oxc`, `codeSplitting`, `tsconfigPaths`,
  React Compiler) — сверять с версией.
- Vendor-чанки группами (`codeSplitting`/manualChunks), минификация OXC по
  умолчанию (Terser — fallback).
- Target — современные браузеры (`baseline-widely-available`).
- Sourcemaps по окружениям; корректный tree shaking через ESM.
- gzip + Brotli; контентный хеш в именах ассетов; бюджет бандла ~200 KB gzip.

## Code splitting

- Route-level `React.lazy()` + осмысленные Suspense-границы.
- Динамический `import()` для тяжёлых компонентов; lazy для не-критичного.
- Prefetch чанков (hover/idle/viewport).

## Разработка

- `optimizeDeps` для быстрого старта; Fast Refresh соблюдать (компоненты и хуки
  в своих файлах); HMR-настройки.

## Ассеты

- Оптимизация изображений + lazy loading; SVG как компоненты (SVGR); шрифты —
  `font-display`/preload; `public/` vs импорт.

## Environment

- Только `VITE_`-префикс попадает в клиент; никаких секретов в клиентском env;
  режимы (`.env.production`, `.env.development`).

## Анализ

- Bundle analyzer, отчёт по размеру; проверять, что tree-shaking реально работает.

## Чеклист

- Route-level splitting, Suspense на месте, бюджет бандла соблюдён?
- Секретов в клиентском env нет; ассеты хешируются и сжимаются?
