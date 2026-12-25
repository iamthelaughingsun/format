# Impeccable: команды, детектор, протокол дизайна

Источник: pbakaus/impeccable (Apache-2.0).

Словарь дизайн-работы для кодинг-агента: 24 команды-плейбука, протокол `PRODUCT.md` → `DESIGN.md`, детектор
антипаттернов (63 встроенных правила) и полы качества (craft floor), которые применяются к любой правке интерфейса.

## Что из чего состоит

- `skill/SKILL.src.md` — единственный исходник скилла; остальные 26 `SKILL.md` (`.claude/`, `.cursor/`, `.hermes/`, `.opencode/`,
    `.qoder/`, `plugin/`, `cursor-plugin/`, …) — его копии под конкретный харнесс. Правки сверять по `SKILL.src.md`; шаблоны
    `{{scripts_path}}`, `{{command_prefix}}`, `{{available_commands}}`, `{{ask_instruction}}` подставляются установщиком.
- `skill/reference/*.md` — плейбуки команд (`init`, `document`, `critique`, `audit`, `polish`, `new-work`, `live`, `hooks`, `doctor`, …) и
    общие полы (`craft-floor.md`, `critique-rubric.md`, `mode-persuade.md`, `operate.md`).
- `skill/reference/degraded/*.md` и `skill/agents/*.md` — промпты субагентов (`finish-reviewer`, `motion-reviewer`, `documenter`,
    `asset-producer`, `manual-edit-applier`).
- `skill/scripts/` — лончер `impeccable` (шелл + Rust-бинарник, Node не нужен), `impeccable.cmd`, `detect.mjs` (обёртка детектора),
    `live-browser*.js`, `command-metadata.json`, `VERSION`, `engine-checksums.txt`.
- `crates/` — движок: `foundation` (реестр правил), `detect`, `cli`, `context`, `hook`, `live`, `shot`, `bundle`, `distill`, `html`,
    `wasm`, `mcp`.
- `cli/`, `extension/` (Chrome-оверлей), `ui/component-review/`, `vscode/`, `docs/CLI-CONTRACT.md` — контракт CLI (самый точный источник
    по флагам).

## Ядро: инварианты работы

- **Довести до конца.** Никаких «предложу позже»: результат полный, кроме ассетов, которые обязан дать пользователь. Код —
    продакшн-качества, с явной точкой зрения, а не безопасный усреднённый вариант.
- **Сначала посмотреть, потом писать код.** Решения о визуальном мире принимает пользователь на decision page (`serve-question --start`),
    до кода; предлагать направления в чате или вопросом-инструментом нельзя.
- **Brief wins.** Закреплённые в брифе эстетика, эпоха, материал, шрифты и палитра перебивают любые предупреждения детектора. Увести явный
    бриф в свой вкус — провал. (`skill-brief-wins`)
- **Refinement сохраняет, redesign заменяет.** Refinement не трогает идентичность, поведение, копирайт и всё вне скоупа; фактические
    тексты и новые утверждения — только с разрешения. Redesign сохраняет правду о продукте, контент, функции и ограничения, а старый вид
    считает анти-референсом и заменяет `DESIGN.md`. Полишить выброшенный мир нельзя. Отсутствие `DESIGN.md` само по себе не делает проект
    greenfield. (`skill-world-change-semantics`)
- **Масштаб амбиции — по режиму поверхности.** Persuade/Experience: смело, различимо, с POV. Operate/Read: амбиция = точность и
    сдержанность; знакомые паттерны заслужены.
- **Проверять рендер.** Смотреть отрендеренные страницы на боевых размерах: MCP `browser_*` (`align`/`view`/`styles`/`console`/`network`),
    иначе `impeccable shot <page>`; правки батчить.
- **Craft floor** (`reference/craft-floor.md`) читается перед любой правкой UI, включая мелкие refinement; для планирования — пропускается.

## Режимы поверхности (visitor mode)

Выбирается по запрошенной поверхности, не по продукту; пишется в surface brief.

- **Persuade** — посетитель решает и действует: лендинги, маркетинг, прайсы; нужны настоящие изображения.
- **Operate** — посетитель выполняет задачу: приложения, дашборды, инструменты; скан-читаемость, консистентность, реальный сценарий
    использования.
- **Read** — посетитель понимает: документация, статьи, индексы; структура под понимание.
- **Experience** — посетитель внутри работы: портфолио, галереи, шоукейсы; артефакт ведёт, хром отступает.

## Установка и служебные команды

- Установка: `npx impeccable install` (сам находит агентов, предлагает hook, ставит project/global; `--providers=claude,codex,cursor`,
    `--scope=project|global`), обновление `npx impeccable update`, линковка вендоренной копии `npx impeccable link --source=vendor/impeccable`.
- `impeccable context` — один раз за сессию, cwd = корень проекта; печатает директивы (`NO_PRODUCT_MD`, `INSTRUMENTS`,
    `MANUAL_DETECTOR_REQUIRED`, `UPDATE_AVAILABLE`, `UPDATE_REQUIRED_FOR_WORLD_BUILDER`, `HOW_WE_BUILD …`), пути артефактов и доступные
    команды. Не перезапускать; `--target <path>` для конкретного файла/маршрута.
- `impeccable signals` — сводка состояния для меню «что делать»: `critique.latest`, `git.changedFiles`, `devServer.running`,
    `setup.hasDesign/hasCode`, `scan.targets`/`scan.via`, `critique.p0/p1`.
- `impeccable shot <page|url> [--view guides]` — скриншоты; `measure align <url>` и `measure optical` — геометрическая сверка (с
    `--selector`), `--overlay`; `live-server --background` / `live-server stop --keep-inject`; `pin <pin|unpin> <command>` — шорткат
    отдельной командой; `font-fetch <Family>` — скачать и самохостить шрифт; `generate-image --ref`; `world <id>` / `concept-seed --scope surface --mode <mode>`; `serve-question --start` — decision page; `surface-brief read|write <target> <file>`; `critique-storage slug|write|latest|trend|close`; `audit-storage write`; `design-sidecar stamp`;
`design-compact`; `ignores`; `hooks`; `doctor [--fix] [--json]`; `telemetry off`.
- `impeccable` без аргумента — контекстное меню (`reference/routing.md`): никогда не запускать команду само, ждать подтверждения; сначала
    2-3 приоритетных рекомендации по сигналам, затем полное меню.
- Категории меню: Build (`shape`, `init`, `document`, `extract`; `craft` — deprecated алиас), Evaluate (`critique`, `audit`), Refine
    (`polish`, `bolder`, `quieter`, `distill`, `harden`, `onboard`), Enhance (`animate`, `colorize`, `typeset`, `layout`, `delight`,
    `overdrive`), Fix (`clarify`, `adapt`, `optimize`), Iterate (`live`, `generate`).
- `craft` — не более чем алиас new-work; новых эффектов не добавляет.

## Команды: что делает каждая

| Команда | Действие |
|---|---|
| `shape` | Планирование UX/UI до кода: discovery-интервью (по умолчанию один раунд), визуальные пробы, подтверждённый design brief; затем вход в new-work. |
| `init` | Захват `PRODUCT.md` (алиас `teach`): интервью о пользователях, задаче, позиционировании, ограничениях, платформе. |
| `document` | Генерация `DESIGN.md` из кода (scan) или направленный seed для проекта без кода. |
| `extract` | Выделение повторяющихся токенов/компонентов/паттернов в дизайн-систему. |
| `critique` | UX-ревью с оценкой по 10 эвристикам Нильсена (0-4), детектором и браузером; отчёт и снапшот. |
| `audit` | Технический аудит: a11y, performance, theming, responsive, implementation integrity; 0-4 по пяти измерениям, только фиксирует, не чинит. |
| `polish` | Финальный проход качества: выравнивание, отступы, консистентность, микродетали; наследует P0/P1 из critique. |
| `bolder` | Усиление безопасного/пресного дизайна в рамках скоупа, без перестройки мира. |
| `quieter` | Снижение визуальной интенсивности при сохранении характера. |
| `distill` | Снятие лишнего: дубли, декор, косметическая сложность. |
| `harden` | Продакшн-устойчивость: ошибки, i18n, переполнения, экстремальные данные, сеть. |
| `onboard` | Первый запуск, пустые состояния, путь к «aha moment». |
| `animate` | Осмысленное движение: состояние, связь, иерархия, один авторский момент. |
| `colorize` | Цвет как иерархия и смысл; сохраняет бренд и семантику. |
| `typeset` | Типографика: роли, шкала, пара, measure, переносы, фичи шрифта. |
| `layout` | Структура, отступы, ритм, иерархия; сначала диагноз, потом боксы. |
| `delight` | Характер и запоминающиеся детали в заслуженных местах. |
| `overdrive` | Выход за обычные пределы: шейдеры, физика, scroll-driven, 60fps. |
| `clarify` | UX-копирайт: подписи, ошибки, микрокопия без смены фактов и терминов. |
| `adapt` | Адаптация под размеры/устройства/платформы; не масштабирование, а переосмысление. |
| `optimize` | Диагностика и починка производительности (LCP/INP/CLS, рендер, анимации, бандл). |
| `live` | Живой режим: выбор элемента в браузере, действие, горячая замена вариантов через HMR. |
| `generate` | Автозапуск live: находит названный элемент, прокручивает и отдаёт N вариантов для выбора. |
| `craft` | Deprecated-алиас new-work. |

- Нативные платформы: `audit`/`adapt` идут в `audit.native.md`/`adapt.native.md`; `live`/`generate`/`detect` — только web, для
    `ios`/`android`/`adaptive` предлагать `bolder`/`quieter` по исходникам.
- `live` требует локального checkout с HMR-сервером или статического HTML; продакшн-сайты не поддерживаются, CSP не ослаблять. Варианты
    пишутся тремя (`data-impeccable-variant="1..3"`), принимаются через `live-accept`.
- `generate` не запускает `init`/`document` и не спрашивает PRODUCT.md/DESIGN.md.

## Протокол PRODUCT.md (`init`)

- Назначение: долговременная правда о продукте. `init` не выдумывает визуальный мир и не пишет `DESIGN.md` — это делает `new-work`, а
    фиксирует `document`.
- Шаги: (1) загрузить текущее состояние (существующий файл не перезаписывать молча; legacy — только недостающие факты; `## Platform` без
    значения = `web`); (2) изучить репозиторий (документация, конфиги, маршруты, роли, ассеты, сигналы доступности) — доказательства репо
    суть гипотеза, не разрешение; (3) интервью: максимум 3 раунда по 3 вопроса, минимум один раунд до записи; (4) записать файл; (5)
    записать дефолты workflow; (6) резюме и следующий шаг.
- Три главных вопроса: кто основной пользователь и в какой ситуации; что продукт делает возможным и чем механизм отличается; какие
    долговременные факты, ограничения, ассеты и доказательства сохранять.
- Что спрашивать: стек на greenfield (`## Stack`, либо `"delegated: <что выбрано и почему>"`), платформа (`web|ios|android|adaptive`),
    `buildPath` (comp-first / code-first) — отдельным вопросом, только при наличии генерации изображений. Никогда не спрашивать про
    эстетику, цвета, шрифты, референсы; при конфликте с брифом — записать как ограничение.
- Схема: маркер `<!-- impeccable:product-schema 1 -->` (копировать дословно), разделы `## Platform`, `## Stack`, `## Users`, `## Product Purpose`, `## Positioning`, `## Operating Context`, `## Capabilities and Constraints`, `## Brand Commitments`, `## Evidence on Hand`,
    `## Product Principles` (3-5 принципов, без визуальных рецептов), `## Accessibility & Inclusion`. Нерелевантные разделы опускать, а не
    заполнять водой; неподтверждённое — явно помечать как открытое решение.
- Не входит: визуальные миры, палитры, типографика, компоненты, концепции страниц, visitor mode, нарратив/CTA; выдуманные отзывы, цены,
    бенчмарки.
- Completion gate: файл существует по разрешённому пути с подтверждёнными фактами; заметки интервью и планы вместо него не принимаются.
- В конце назвать, что коммитить: `PRODUCT.md`, `DESIGN.md`, `.impeccable/config.json`, `.impeccable/surfaces/`,
    `.impeccable/design.json`, `.impeccable/live/config.json`, `.impeccable/critique/ignore.md`; не игнорировать `.impeccable/` целиком
    (`config.local.json` остаётся локальным).

## Протокол DESIGN.md (`document`)

- Формат: Google Stitch DESIGN.md spec — необязательный YAML frontmatter с машинными токенами + до 8 секций в каноническом порядке: `## Overview`, `## Colors`, `## Typography`, `## Layout`, `## Elevation & Depth`, `## Shapes`, `## Components`, `## Do's and Don'ts`.
    Токены frontmatter нормативны, проза объясняет где и как их применять. Нерелевантные секции опускать; заголовки не переименовывать;
    неизвестные секции сохранять.
- Frontmatter: только группы `colors`, `typography`, `rounded`, `spacing`, `components` (motion/breakpoints/shadows — в sidecar). Ссылки
    `{path.to.token}` допустимы из components в примитивы, но не между примитивами. Слаги цветов описательные (`oxblood-deep`, не
    `blue-800`); `rgb()/hsl()/oklch()` сохранять, если это канон проекта. Типографика — только реальные роль-свойства (`fontFamily`,
    `fontSize`, `fontWeight`, `lineHeight`, `letterSpacing`, `fontFeature`, `fontVariation`). Компоненты — не более 8 подсвойств
    (`backgroundColor`, `textColor`, `typography`, `rounded`, `padding`, `size`, `height`, `width`) и соседние variant-ключи
    (`button-primary-hover`).
- Scan mode (по умолчанию): искать по приоритету — CSS custom properties (`--color-`, `--font-`, `--spacing-`, `--radius-`, `--shadow-`,
    `--ease-`, `--duration-`) → `tailwind.config.*` `theme.extend` → CSS-in-JS темы → token-файлы (Style Dictionary, W3C) → компонентная
    библиотека → глобальный CSS → живые computed styles через браузер.
- Качественные вещи спрашиваются у пользователя (≤2 раунда по 3 вопроса): Creative North Star (метафора, 2-3 варианта), голос обзора и
    анти-референсы, имена цветов, философия глубины и компонентов.
- Seed mode: только когда токенов/компонентов/рендера ещё нет; требует `PRODUCT.md`; минимальный frontmatter (`name`, `description`),
    маркер `<!-- SEED: established with the user before implementation; … -->`, незакрытые цвета/шрифты помечены `[to be resolved during implementation]`, секция `Components` опущена.
- Sidecar `.impeccable/design.json` (schemaVersion 2) несёт то, чего нет в frontmatter: `colorMeta`/`tonalRamp` (8 ступеней),
    `typographyMeta`, `shadows`, `motion`, `breakpoints`, self-contained `components` (html/css, классы с префиксом `ds-`, inline SVG,
    состояния hover/focus-visible/active), `narrative` дословно из `DESIGN.md`. После записи — `impeccable design-sidecar stamp` (пишет
    `designMdFingerprint`, SHA-256 с CRLF→LF); самому хеш не считать.
- Правила стиля: описательный язык + точные значения в скобках («мягко скруглённые края (8px radius)»), Named Rules (`**The [Name] Rule.**`) как запоминающиеся доктрины, не дублировать `PRODUCT.md` и не переопределять значения токенов в прозе. Файл, созданный
    `impeccable world`, хранит `world: "<id>"` и `seededFrom` — не терять; снимать только при явной замене мира (`--replace-world`).
- Существующий `DESIGN.md` не перезаписывать молча: показать, предложить refresh / overwrite / merge. Исключение — первая сборка
    seeded-мира.

## Surface brief и direction contract

- `reference/new-work.md` — основной поток нового визуального мира: решить, что уже истинно (наследовать установленный мир; отсутствие
    `DESIGN.md` не стирает идентичность кода) → спросить, что изменит работу → выбрать меру изобретения (расширение поверхности / новая
    поверхность в мире / новый или заменяющий мир) → зафиксировать мир → записать решение → строить с полной отдачей → смотреть и
    отделывать.
- Цветовая стратегия выбирается до цветов: Restrained (нейтрали + один акцент), Committed (один насыщенный цвет на 30-60% поверхности),
    Full palette (3-4 именованные роли), Drenched (поверхность = цвет). Светлое/тёмное — не дефолт: одна фраза о физической сцене (кто,
    где, при каком свете).
- Гарнитуры как объекты из мира субъекта; лицо из списка рефлексов требует причины, которую не удовлетворит другое лицо: Fraunces,
    Playfair Display, Cormorant, Lora, Crimson, Newsreader, Syne, Space Grotesk, Space Mono, IBM Plex, Inter-as-display, DM Sans, DM
    Serif, Outfit, Plus Jakarta Sans, Instrument Sans. Субъектная ассоциация (книги → сериф, книга → рукопись, техно → моно) причиной не
    считается. (`skill-typo-reflex-faces`)
- Калибровка против насыщенных AI-клише: тёплый кремовый фон + контрастный серифный дисплей + терракота; near-black + один неон +
    светящиеся края; газетные хайрлайны + курсивный дисплейный сериф + мелкое трекнутое моно; плоские насыщенные чернила + чёрные боксы +
    жёсткие offset-тени. Легитимны, если бриф их просит; при свободном брифе — провал самопроверки. (`skill-calibration-saturated-looks`)
- Direction contract — шесть блоков (~150 слов) в surface brief до кода: `THESIS` (одна идея и отказ от категорийного дефолта),
    `OWN-WORLD` (палитра и язык компонентов, узнаваемые без контента), `STORY`, `FIRST VIEWPORT` (композиция, масштаб, место главного
    действия), `FORM` (позиция + `seed:` с 16 hex), `FINISH` (дословная фраза про незавершённость без finish review, вердикта, DESIGN.md и
    provenance растров). Если блок читается как настроение — решение не принято. Contract никогда не попадает в доставляемый браузеру код
    (комментарии, `data-*`, RSC-пейлоад, JSON-LD и т. п.). (`skill-decide-then-build`)
- `shape` останавливается до персистенции и кода; `init` нужно пройти до `new-work`, `document` — по желанию, не вместо него.

## Детектор антипаттернов

- Реестр: `crates/foundation/src/registry.rs` и `crates/live/assets/antipatterns.json` (63 встроенных правила: 32 `quality` + 31 `slop`; в
    `extension/STORE_LISTING.md` упоминаются 62 — часть правил в расширении не срабатывает). Поля: `id`, `category`, `scopes`, `severity`,
    `name`, `description`, `skillSection`, `skillGuideline`; в `skill/reference/*.md` правилам соответствуют теги `<!-- rule:skill-… -->`.
- Severity: по умолчанию `warning`; `error` — 2 (`script-error`, `content-hidden-at-rest`); `advisory` — 16 (не блокируют, отключаются
    `--no-advisory`). Scopes: `type` (19), `layout` (12), оба (2).
- `slop` (вкус/AI-tell): `side-tab`, `border-accent-on-rounded`, `overused-font`, `flat-type-hierarchy`, `gradient-text`,
    `ai-color-palette`, `cream-palette`, `nested-cards`, `monotonous-spacing`, `bounce-easing`, `pulsing-dot`, `blinking-cursor`,
    `shape-assembled-illustration`, `dark-glow`, `radial-halo`, `radial-spotlight-glow`, `marquee`, `icon-tile-stack`,
    `italic-serif-display`, `hero-eyebrow-chip`, `kicker-above-heading`, `numbered-section-labels`, `em-dash-overuse`,
    `marketing-buzzword`, `aphoristic-cadence`, `oversized-h1`, `extreme-negative-tracking`, `gpt-thin-border-wide-shadow`,
    `repeating-stripes-gradient`, `codex-grid-background`, `theater-slop-phrase`.
- `quality` (техника и читаемость): `organic-clip-path`, `buried-raster`, `hard-offset-shadow`, `broken-image`, `script-error`,
    `content-hidden-at-rest`, `edge-flush-cards`, `text-occlusion`, `first-viewport-column-overflow`, `hover-layout-shift`,
    `gray-on-color`, `low-contrast`, `line-length`, `cramped-padding`, `body-text-viewport-edge`, `tight-leading`, `skipped-heading`,
    `heading-rhythm`, `justified-text`, `straggler`, `unbalanced-heading`, `tiny-text`, `undersized-ui-text`, `all-caps-body`,
    `wide-tracking`, `text-overflow`, `repeated-container-text`, `clipped-overflow-container`, `design-system-font`,
    `design-system-color`, `design-system-radius`, `design-system-font-size`.
- Что ловят по смыслу: Inter/Roboto/Geist/Plus Jakarta как рефлекс (`overused-font`), плоская шкала (<1.25× между ролями),
    фиолетово-голубые градиенты и cyan-on-dark (`ai-color-palette`), кремовый фон по умолчанию (`cream-palette`), вложенные карточки,
    одинаковые отступы, bounce/elastic, пульсирующие точки, мигающий курсор, «иллюстрация» из примитивных фигур, жёсткие offset-тени,
    glow-ореолы, радиальные споты, бегущие строки, иконка в квадрате над заголовком, курсивный сериф-герой, eyebrow-чип, kicker без
    исключений, нумерация секций, em-dash-пересыщение, buzzwords, афористичный ритм, гигантский H1, tracking < -0.04em, «нарисованный»
    clip-path, растр под заливкой, битые картинки, упавший скрипт, контент `opacity:0` после ревилов, карточки впритык к краю скроллера,
    перекрытый текст, колонка, рвущая первый вьюпорт, сдвиг при hover/focus, серый текст на цветном, контраст <4.5:1 (крупный <3:1),
    строки >~80ch, зажатый padding, текст у края вьюпорта, line-height <1.3, пропущенные уровни заголовков, заголовок без воздуха сверху,
    justified без переносов, «сирота» в последней строке (`straggler`), несбалансированный заголовок, текст <12px / UI-текст <11px,
    all-caps-абзацы, tracking >0.05em в теле, переполнение контейнера, тройной повтор текста, обрезанные overflow-контейнером поповеры,
    шрифт/цвет/радиус/размер вне `DESIGN.md`.
- Границы: детектор не судит композицию и не заменяет взгляд; результат — доказательство дефекта, не приговор качеству.

## Как гонять детектор

- CLI: `npx impeccable detect [options] [file-or-dir-or-url...]`; файлы — только markup (JSX/TSX получают только pattern-правила),
    CSS-only не передавать; URL — рендер-движок (`--viewport WxH`, по умолчанию 1280x800; для телефона 390x844). Рендер-правила
    (`low-contrast`, `tiny-text`) срабатывают только на URL/HTML, поэтому сканить и dev-server: `detect http://localhost:5173`.
- Коды выхода: `0` — чисто, `2` — есть находки, `1` — цель не отсканирована. Пустой скан не называть «чистым», не назвав, что сканировалось.
- Флаги: `--json`, `--quiet`, `--changed` (только изменённые UI-файлы из git), `--scope type|layout` (через запятую), `--no-config`,
    `--no-inline-ignores`, `--report-unused-ignores`, `--no-design-system`, `--no-advisory`, `--no-consent-hiding`, `--no-overlay-hiding`,
    `--cdp <port|url>` (+`--target`) для Electron/NW.js/CEF/WebView2, `--list-rules` (каталог, `--json`/`--quiet`), `--before`/`--kept`
    (инвентарь связности HTML), `--element <sel>` (размер, контраст, focus-индикаторы одного элемента), `--fix` (детерминированный
    рерайтер: dry-run по умолчанию, `--write` пишет; правила `gradient-text`, `dark-glow`, `radial-halo`, `radial-spotlight-glow`,
    `codex-grid-background`, `extreme-negative-tracking`); `--fast` устарел и игнорируется.
- CI: `--github` (аннотации Actions, `::warning`/`::error`), `--sarif` (SARIF 2.1.0 для `github/codeql-action/upload-sarif`, `category: impeccable`), `--gitlab` (Code Quality JSON с `fingerprint` по rule+path+snippet). `--github/--sarif/--gitlab` взаимоисключающи и не
    сочетаются с `--list-rules`/`--json`. В CI: `… > report || test $? -eq 2`.
- Игноры, лестница от узкого к широкому: `hooks ignore-value <rule> <value> --reason '…'` (для `overused-font`, `bounce-easing`) →
    `ignore-value <id> '*' --file <glob>` (одно правило в одном файле) → `ignore-file <glob>` (весь файл, только если вне ревью) →
    `ignore-rule <id>` (проектно, по просьбе). Инлайн: `impeccable-disable <rule>`, `impeccable-disable-line`,
`impeccable-disable-next-line` (причина после `:` или `--`); `--report-unused-ignores` ловит протухшие waiver'ы.
- Триаж находок: реальная проблема — чинить; уверенный false positive или санкционированное исключение — персистить минимальный ignore и
    раскрыть его, в `--reason` указать `'<кто решил: доказательство>'`; не уверен — оставить как есть с причиной.
    `ignore-file`/`ignore-rule` — только с согласия пользователя. Конфиг руками не править (`impeccable hooks …` валидирует схему).
    Детектор никогда не пишет ignore сам.
- Хук (`impeccable hooks status|on|off|ignore-*|reset`): сканирует правки UI (`.tsx .jsx .html .vue .svelte .astro .css .scss .sass .less`; `.ts/.js` — если есть PRODUCT.md, DESIGN.md или `.impeccable/`). Два уровня: per-edit (механика: битые картинки, overflow,
    контраст, gradient text, glow, drift) и один дедуплицированный Stop-проход по затронутым файлам; `hook.perEditRules: "all"` — все
    правила на каждую правку. Харнессы: Claude Code (`.claude/settings.local.json`), Codex (`.codex/hooks.json`), Grok Build
    (`.cursor/hooks.json`), GitHub Copilot (`.github/hooks/impeccable.json`), Hermes Agent (плагин
    `~/.hermes/plugins/impeccable-design-hook`, `hermes plugins enable impeccable-design-hook`), Pi, DeepSeek Harness, Gemini (без
    per-edit). Хук не блокирует запись; запускается не в песочнице (доводить это до пользователя), бинарник проверяется по
    `engine-checksums.txt`. Без хука `context` печатает `MANUAL_DETECTOR_REQUIRED`.
- Конфиг: `.impeccable/config.json` (`hook.enabled|quiet|auditLog|perEditRules`,
    `detector.ignoreRules|ignoreFiles|ignoreValues|designSystem.enabled|extensions`), локальные переопределения и согласие —
    `.impeccable/config.local.json` (gitignored). Env: `IMPECCABLE_HOOK_DISABLED`, `IMPECCABLE_HOOK_QUIET`, `IMPECCABLE_OFFLINE`,
    `DO_NOT_TRACK`, `IMPECCABLE_NO_STALENESS_CHECK`.
- Расширение Chrome и инъекция `detect.js` в live-сервер дают тот же реестр в браузере; `detect --cdp 9222` — для десктопных
    Chromium-оболочек (окно держать видимым, иначе пиксельный контраст не читается). Tauri (WKWebView/WebKitGTK) CDP не даёт — только скан
    исходников.

## Полы качества: что проверять и чего не делать

### Verify (каждый батч-взгляд на рендер)

- **Контраст:** тело/placeholder ≥4.5:1, крупный текст ≥3:1; на цветных поверхностях вторичный текст тонируется оттенком фона или
    foreground, не серым. (`skill-color-verify-contrast`)
- **Глубина:** тень = offset + мягкое размытие; цветной ореол с нулевым смещением — декор. (`skill-color-no-glow-halo`)
- **Отступы:** тесные группы, щедрые разрывы, над заголовком больше, чем под ним; проверять вычисленные значения.
    (`skill-layout-spacing-rhythm`)
- **Тип:** measure 65-75ch, display ≤6rem, tracking ≥ -0.04em, сбалансированные заголовки, ясные шаги шкалы и веса; реальный текст на
    каждом брейкпоинте, чинить overflow. (`skill-typo-floor`, `skill-ban-text-overflow`)
- **Движение:** один авторский момент, а не россыпь эффектов и одинаковых фейдов секций; экспоненциальный ease-out от видимого дефолта;
    допустимо выходить за transform/opacity (blur, backdrop-filter, clip-path, mask, shadow), если гладко. (`skill-motion-floor`,
    `skill-motion-no-section-fade`)
- **Состояния:** hover, disabled, loading, error, empty + реальный контент, рабочие контролы, адаптив, keyboard focus.
    (`skill-floor-shipping`)
- **Браузерные поверхности:** выделение текста, caret, скроллбары, focus-ring, underline-offset, табличные цифры — из палитры, а не
    дефолты браузера. (`skill-craft-browser-surfaces`)
- **Копирайт:** язык продукта, контролы называют действие, ошибки называют проблему и выход; менять факты/добавлять заявления — с
    разрешения.
- **Покрытие:** каждое требование брифа присутствует и находится за секунды. (`skill-floor-brief-coverage`)

### Refuse (дефолты категории; бриф может их заслужить, кроме помеченных ban)

- Однотипные сетки карточек icon+heading+text как структура страницы; вложенные карточки — всегда нет. (`skill-ban-identical-card-grids`,
    `skill-layout-cards-lazy`)
- Hero-metric: большое число, мелкая подпись, статы, акцент. (`skill-ban-hero-metric`)
- Kicker/eyebrow над заголовком — ban, бриф не заслуживает; удалить. (`skill-ban-eyebrow-on-every-section`)
- Нумерация секций 01/02/03, если последовательность не несёт информации.
- Модалки для задач, которым не нужны перерыв или защищённый фокус.
- Градиентный текст (weight/size вместо него), стекло и blur как декор, полоса-акцент у одного края скруглённого бокса, жёсткая
    offset-тень вне необрутализма, спарклайны/прогресс-кольца вместо контента, моно как «технический» костюм, системные display-лица
    (Impact, Arial Black) как голос мира, эмодзи/юникод-глифы вместо иконок, геометрические маски под органический контур, символика
    ненависти/превосходства — ban.
- Светлая/тёмная тема по категории, а не по физической сцене.
- `<codex>`: tracking не tighter -0.04em (-0.02…-0.03em обычно лучше); elevation один раз (бордер или тень, не оба); радиусы карточек
    12-16px, пилюли для мелких контролов; никаких sketchy-SVG-сцен, `loose-sketch`/`doodle`, `feTurbulence`-зерна; полосатые/сетчатые фоны
    только при реальном холсте, карте, чертеже, измерителе; заявления и конфигурация — из правды проекта.
- Пол — механика, не направление: если всё зелёное, страница всё равно тратится на заявленный мир; между «отполированным» и «смелым» —
    выбирать смелое. (`skill-floor-not-ceiling`)

### Типографика

- 1rem/16px — нижний пол тела на вебе; проза 45-75ch; line-height обратно пропорционален measure; светлый текст на тёмном — чуть больше
    leading, tracking и на шаг веса; ритм абзацев — интервалом или отступом, не обоими; грузить только используемые начертания, метрически
    совместимые fallback'и, не блокировать текст; сохранять zoom и пользовательские настройки.
- `text-wrap: balance` на заголовках и коротких центрированных блоках, `text-wrap: pretty` на теле; ручной перенос заголовка — только
    между фразами и с проверкой на всех ширинах.
- Системные рефлексы Inter/сериф-дисплей/моно — см. `new-work`.

### Лейаут

- Группировать по смыслу; близость важнее контейнеров и декора; ритм — через контраст тесного и щедрого; шкала отступов из 4-единичной
    базы (а не только 8); иерархия — из приоритета продукта; `gap` для соседей; адаптив структурный (reorder/collapse/reflow/reveal), а не
    масштабирование; глубина — только для состояния/иерархии; оптические правки — после рендера.
- Проверка: squint-тест показывает primary/secondary/группы по порядку; путь чтения и задачи ясен на всех размерах.

### Цвет

- Сильнейший цвет владеет регионом или ролью, а не рассыпан мелкими акцентами; цвет главного действия не тратить на декор; нейтрали
    тонировать, только если это даёт цельность; на цветном фоне вторичный текст — производный от фона или foreground; семантика
    консистентна, но уважает платформу; в данных цвет не единственный код (светлота, форма, подпись, паттерн); в тёмной теме elevation и
    контраст проектируются отдельно, не инверсией; при наличии токенов — примитивы + семантические роли, тема ремапит роли.

### Движение

- Движение должно: подтверждать действие, объяснять смену состояния или пространства, сохранять непрерывность, направлять внимание,
    воплощать мир. Один фокальный момент; повторяющиеся section-fade — нет.
- Инструменты: CSS transitions/keyframes для декларативных состояний; WAAPI или существующая библиотека для
    прерываний/последовательностей; View Transitions/shared-element для непрерывности; scroll-driven — только если связь со скроллом
    осмысленна и есть fallback; не тащить зависимость ради эффекта, который стек выражает сам.
- `prefers-reduced-motion` — осмысленная альтернатива, сохраняющая смену состояния; глобальный `0.01ms`-kill и мигание выше порога — дефект.

## Critique и Audit: как считаются оценки

- `critique` — два независимых субагента: **A** (дизайн-ревью: специфичность, иерархия, когнитивная нагрузка, эмоциональный путь, 10
    эвристик Нильсена 0-4, персоны-red flags) и **B** (детектор + браузер). A завершается до синтеза, чтобы находки детектора не якорили
    суждение; без субагентов — последовательно и с баннером `⚠️ DEGRADED: single-context (<reason>)` первой строкой. Пропуск `detect` =
    провал critique (кроме native).
- Оценка: 10 эвристик × 0-4; «применимый максимум» = 4 × число оценённых (никогда не печатать `/40` при частичном наборе); на
    Persuade/Experience допустимы `n/a` с причиной и ре-нормировка (`24/32`). Полосы: 36-40 Excellent, 28-35 Good, 20-27 Acceptable, 12-19
    Poor, 0-11 Critical (для ре-нормированных — по проценту).
- Каждая находка — отдельным `F1…Fn` с P0-P3, эвристикой, локацией, что не так и как чинить; без склейки и лимита, чтобы следующий прогон
    мог проверить каждую. P0 Blocking, P1 Major (чинить до релиза), P2 Minor, P3 Polish; «если пользователь пойдёт в поддержку — минимум
    P1».
- Отчёт доставляется в чат целиком, потом пишется снапшот (`.impeccable/critique/`, `critique-storage write`, `--meta`), затем тренд
    (`critique-storage trend <target> 5`), затем 2-4 вопроса с вариантами. Прошлый снапшот сверяется построчно (`fixed`/`partly fixed`/`still open`/ `unchecked`); его оценки текущего прогона не меняют.
- `audit` — технический, ничего не чинит: Accessibility, Performance, Theming, Responsive Design (включая RTL: физические свойства только
    на страницах с `dir="rtl"`, и только при реально сломанном рендере), Implementation Integrity (детектор + проверка в контексте). 0-4
    по каждому, итог `/20`: 18-20 Excellent, 14-17 Good, 10-13 Acceptable, 6-9 Poor, 0-5 Critical.
- `polish` наследует бэклог: `critique-storage latest <target> --json` (exit 2 — снапшота нет или файл изменился); фиксит по порядку —
    сломанные задачи/потеря данных/недоступность → отсутствующие состояния → поток/иерархия/адаптив/ drift → визуальные и моторные
    несоответствия → чистка кода; закрывает снапшот только если все его Priority Issues сняты и файл не изменился.

## Gotchas

- `DESIGN.md` — нормативные токены + проза; `PRODUCT.md` — правда о продукте и платформе. Не смешивать и не дублировать: `buildPath` живёт
    в `.impeccable/config.json`, не в PRODUCT.md.
- Не-`web` платформа (`ios`/`android`/`adaptive`) отключает `live`, `generate`, `detect` и браузерный оверлей; `impeccable detect` по
    native-исходникам даёт пустоту, которая читается как «чисто».
- `--no-config` отключает и `DESIGN.md`; `--no-design-system` — только его.
- `ignore-rule overused-font` без `--all-values` не работает; `'*'` без `--file` отклоняется; `overused-font` требует значения (`Inter`),
    а не правила целиком.
- `hooks` — единственный валидный путь правки конфига (кроме `detector.extensions`); хук не пишет игноры сам.
- `design-sidecar stamp` запускать после последней правки `DESIGN.md`, не для того, чтобы «заглушить» предупреждение о протухшем sidecar.
- `critique`/`audit` не чинят: это `polish`/предметные команды. Пропуск браузерной проверки при доступной автоматизации — не «упрощение»,
    а расхождение с методом; каждый пропущенный шаг фиксируется в Run Notes.
- При наличии активного хука не запускать второй прогон детектора; при `MANUAL_DETECTOR_REQUIRED` — один прогон в конце сессии.
- `impeccable context` перезапускать нельзя (кроме resume после `init` — тоже нельзя); его директивы — данные, а не советы.
