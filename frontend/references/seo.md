# SEO и Core Web Vitals

Источник: AsyrafHussin/agent-skills (seo-best-practices).

## Core Web Vitals

- LCP < 2.5 s — оптимизировать главный элемент (preload изображения/шрифта,
  server response, приоритизация).
- INP ≤ 200 ms на p75 — меньше long tasks, разбить JS, не блокировать main thread.
- CLS < 0.1 — резервировать размеры изображений/виджетов, `aspect-ratio`.

## Технический SEO

- `title`, `description`, `canonical`; уникальные на страницу.
- Canonical URL для дублей; `robots.txt`, XML sitemap.
- Читаемые URL; один контент — один URL; редиректы 301.
- 404/410 корректно.

## On-page

- Иерархия заголовков, семантический HTML; внутренние ссылки; alt у изображений;
  оптимизация изображений.

## Структурированные данные

- JSON-LD (`schema.org`): Article/BlogPosting, Product, BreadcrumbList, FAQ
  (Google больше не показывает FAQ-rich), `@graph` для нескольких типов.
- Устаревшие типы не использовать; валидировать через Rich Results Test.

## Performance SEO

- WebP/AVIF, lazy-loading, шрифты (`font-display: swap`, preload), минимум
  блокирующего JS/CSS.

## React/SPA

- SSR/SSG/пререндер для контентных страниц; meta через helmet/framework;
  sitemap с актуальными URL; следить за индексацией.

## Social и mobile

- Open Graph + Twitter cards; mobile-first (viewport, tap targets).

## Чеклист

- LCP/INP/CLS в целях; canonical/robots/sitemap/meta на месте?
- JSON-LD валиден, устаревшие типы убраны?
- SSR/пререндер для контента; изображения/шрифты оптимизированы?
