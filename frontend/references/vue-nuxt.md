# Vue / Nuxt: экосистемные правила

Источник: onmax/nuxt-skills.

## Vue 3.5+

- Канон: только Composition API, `<script setup lang="ts">`, TypeScript. Options API и JSX — лишь если проект уже на них; тогда отдельные `vue-options-api-best-practices` / `vue-jsx-best-practices`.
- Для deep reactivity не нужен `ref` → `shallowRef` (и `shallowRef` для рефов на динамические компоненты).
- Reactive Props Destructure — не рекомендуется, хотя фича 3.5 есть.
- Порядок секций SFC: `<script>` → `<template>` → `<style>`. Именованные экспорты из `<script setup>` запрещены.
- Состояние: минимальный `ref`/`reactive`, всё производное — `computed`; побочные эффекты — только в `watch`/`watchEffect`. Никаких побочных эффектов в `computed` и в вызовах функций из шаблона.
- `computed` без параметров; при параметре — `computed(() => fn(arg))` и никаких мутаций исходного массива (`sorted` через `[...arr].sort()`).
- Хранить `computed`, который вычисляет объект, нельзя без стабилизации: сравнивается ссылка, эффекты перезапускаются.
- `defineProps<...>()`, `defineEmits<{ update: [value: string] }>()`, `defineModel<string>()`; `defineEmits` — строго top-level и либо типа, либо runtime-аргумент, не оба.
- Обязательное условие: Props down / Events up — основной контракт; `v-model` только для настоящего двунаправленного контракта. Предоставление через `provide`/`inject` — с `InjectionKey`, и только когда промежуточные компоненты чисто передают.
- Шаблоны декларативны: ветвления и выводы — в скрипт. `v-if` и `v-for` на одном элементе не совмещать; у `v-else` обязателен предыдущий `v-if`; `v-show` не работает на `<template>`.
- Не выносить компоненты в списки «просто так»: обёртка в hot-path списка ухудшает производительность (child instability). Стабильные пропсы и `v-memo`/`v-once` — преждевременны до готовой функциональности.
- Опциональные фичи подключаются по требованию: slots, fallthrough attrs, `<KeepAlive>`, `<Teleport>`, `<Suspense>`, `<Transition>`/`<TransitionGroup>`, директивы, async-компоненты, render-функции, плагины, state management.
- Производительность — отдельный проход ПОСЛЕ того как поведение верно: виртуализация больших списков, `v-once` на статичных поддеревьях, проверка `updated`-хука.
- Границы: единица декомпозиции — поведение, которое меняется вместе или держит общий инвариант, а не «одна страница / один потребитель / один источник данных». Один shared-сервис — ещё не декомпозиция.
- Проверять `useTemplateRef()` (Vue 3.5) для шаблонных рефов и `useId()` для генерируемых id; оба доступны без ручных счётчиков.
- Плагины, глобальные свойства, `app.config.*` настраиваются ДО `app.mount()`; `mount()` возвращает экземпляр компонента, а не app.

## Vue Router 4 / 5

- Гварды пишутся return-синтаксисом: `async` гвард возвращает `false` (отмена), `true`, маршрут или `{ name: ... }`; `next()` — deprecated, ошибки с ним: двойной вызов, забытый вызов, зависание.
- В `beforeEnter` в конфиге маршрута не срабатывает на смену `params`/`query`/`hash` — только на вход с другого маршрута; для этого `onBeforeRouteUpdate` или глобальный `beforeEach` с проверкой.
- Смена только параметров переиспользует инстанс компонента: `onMounted` не срабатывает → `watch(() => route.params.id, ...)`, `onBeforeRouteUpdate` или `:key="route.params.id"`.
- `beforeRouteEnter` не видит `this` (компонент ещё не создан) — брать instance через колбэк `(vm) => {...}` или `onBeforeRouteUpdate`/`useRoute()` в setup.
- API внутри гварда только через `await`; без `await` гвард пропускает навигацию до ответа → потеря авторизации.
- Анти-петля: редирект в `beforeEach` проверяет `to.path !== '/login'` (и не редиректит на себя); пользователь без прав должен попадать в один терминальный маршрут.
- `router.push`/`replace` в обработчиках — с `await` и `.catch` (или `isNavigationFailure`); «переход на тот же маршрут» — типовой no-op.
- Продовый SPA — на настоящем роутере с history-mode, а не своя самописная навигация; обработчики (event listeners, `watch`, таймеры) снимаются на unmount.

## Тесты Vue

- Раннер — Vitest (Vue Test Utils + jsdom/happy-dom); E2E — Playwright.
- Тесты пишутся «чёрным ящиком»: рендерим, триггерим события пользователя, проверяем DOM/события, а не внутренности (`wrapper.vm.inner`) — иначе любое переименование ломает тесты.
- Асинхронщина: `await flushPromises()` после любых тиков/промисов, `nextTick()` после изменения реактивности; без этого — флаки.
- Композаблы с `onMounted`/`inject` не тестируются в вакууме: оборачивать в helper-компонент и монтировать его (`defineComponent({ setup() { ... } })`), иначе «no active instance».
- Тест с Pinia: `createPinia()` + `setActivePinia()` в `beforeEach`, либо `global.plugins: [createTestingPinia(...)]`; ошибка «injection Symbol(pinia) not found» — ровно про отсутствие плагина; `@pinia/testing` для моков стора.
- Async setup / `<Suspense>`: компонент под `defineAsyncComponent` или `async setup` не отрендерится без обёртки в `<Suspense>` (в VTU — `mount(Comp, { global: { stubs: {...} } })` + `flushPromises`).
- `<Teleport>`: искать содержимое в `document.body` (`document.querySelector`), а не в `wrapper.find`; `teleport` можно застабить в `global.stubs`.
- Снапшоты — не единственный ассерт: «снапшот зелёный, а поведение сломано» — обычный режим; снапшот только как дополнительный сигнал.
- События браузера/наличие computed styles проверять в браузерном раннере (Playwright component tests / browser mode), а не в node-окружении.

## Отладка Vue

- Реактивность: `.value` только для `ref`; деструктуризация `reactive` теряет связь; `ref` внутри массивов/Map/Set не разворачивается; nested ref в шаблоне рендерится как `[object Object]` (разворачивается только верхний уровень); `markRaw` для сторонних инстансов, иначе прокси ломает их идентичность; сравнение прокси `===` всегда `false`.
- `computed`/`watch`: геттер `computed` без мутаций; `watch` на свойство `reactive`-объекта требует геттер (`() => obj.prop`); `watchEffect` после `await` теряет отслеживание; `flush: 'post'` для чтения обновлённого DOM и шаблонных рефов; deep-watch отдаёт тот же объект в `oldValue`/`newValue`.
- watch асинхронщина: отмена устаревших ответов через `onWatcherCleanup`/`AbortController`; watcher не создавать внутри `async`-колбэков (утечка).
- Пакетная обработка: несколько изменений в одном тике → watcher сработает один раз; `nextTick()` перед чтением DOM после мутации.
- Хуки жизненного цикла и `provide`/`inject` только в синхронном `setup`; после `await` в `<script setup>` контекст инстанса теряется (в `defineExpose` до `await`).
- `defineExpose` обязателен, чтобы родитель через шаблонный ref видел данные; ref-массивы в `v-for` идут в порядке объявления — не полагаться на совпадение с данными.
- `inheritAttrs: false` обязателен для wrapper-компонентов, иначе оба слушателя (внутренний и fallthrough) срабатывают и события эмитятся дважды; необъявленный emit приводит к двойному срабатыванию.
- Модификаторы событий упорядочены (`@click.prevent.stop`), `passive` не смешивается с `prevent`, `exact` нужен для точных шорткатов.
- SSR-отладка: расхождение `server`/`client` — `window`/`localStorage` в setup → `import.meta.client`, `onMounted`, `ClientOnly` или `useCookie`/`useState`; `suspense` + SSR даёт собственные hydration-проблемы; `teleport` ломает SSR-hydration.
- Справочник симптомов/исправлений — `vue-debug-guides` (reactivity, computed, watchers, props/emits, templates, slots, provide/inject, SSR, perf, SFC, plugins, app config).

## Nuxt 4 / 5

- Раскладка Nuxt 4: `srcDir` = `app/` (`app.vue`, `components/`, `composables/`, `pages/`, `layouts/`, `middleware/`, `plugins/`, `utils/`, `assets/`); `server/`, `shared/`, `public/`, `modules/`, `layers/`, `nuxt.config.ts` — в корне. `~`/`@` → `app/`, `~~`/`@@` → корень.
- Nuxt 5 (5.0.0-0): Nitro v3 (h3 v2, web-standard `Request`/`Response`), серверные утилиты импортируются из `nuxt/server` (автоимпорт выключен, включается `experimental.nitroAutoImports: true`), `$fetch`/`useFetch` типизируются от сгенерированных маршрутов, роутинг регистрозависимый и типизированный по умолчанию, сборщик Vite 8 (Rolldown), Node 22.19+/24.11+. Совместимость со старым серверным кодом — `nitroLegacy`.
- Данные: `$fetch` — в обработчиках/на клиенте; `useFetch` — компонентное; `useAsyncData` — обёртка любой асинхронной функции. SSR всё равно ждёт запрос; `await` меняет только клиентскую навигацию (блокирует до ответа). Неблокирующее намерение — явный `lazy` (или `useLazyFetch`/`useLazyAsyncData`); `await` у `lazy`-вызова не блокирует.
- Ключ кэша: явный `key` при общих данных; реактивные параметры (`query: { page }`, URL-функция) перезапускают запрос; `transform`, `pick`, `default`, `immediate: false`, `server: false` — штатные опции.
- Кастомные обёртки не пишутся руками: `createUseFetch`/`createUseAsyncData` (только экспортируемое объявление в `app/composables/`); объект = defaults (вызывающий переопределяет), функция = override (жёсткая baseURL/auth), в функции доступен `useNuxtApp()`. `addons` + `defineUseFetchAddon`/`defineUseAsyncDataAddon` (v4.6+, тип `UseFetchAddonOptions<...>`), `middleware: AsyncDataMiddleware[]`, `onNuxtReady(cb, { timeout, signal })`.
- SSR-правила: Nuxt-композаблы только в `<script setup>`, `setup()`, `defineNuxtPlugin`, `defineNuxtRouteMiddleware` (иначе «Nuxt instance unavailable»); состояние запроса — `useState('key', () => init)`, никогда `ref` на уровне модуля; браузерные API — `import.meta.client`, `onMounted`, `useCookie`; `import.meta.server` для секретов; iOS Safari автолинкует телефоны до гидрации → `meta: [{ name: 'format-detection', content: 'telephone=no, date=no, email=no, address=no' }]`.
- `<ClientOnly>` с `#fallback` — для всего, что зависит от `window`; альтернатива — CSS-медиазапросы.
- Рендеринг: universal (SSR), client (SPA), гибрид через `routeRules` (`prerender`, `isr`, `swr`, `static`, `cache`, `headers`, `redirect`, `proxy`, `cors`).
- Сервер: файлы `server/api/*`, `server/routes/*`, `server/middleware/*`; при Nuxt 5 `defineEventHandler` из `nuxt/server` (не h3), иначе теряется типизация ответа в `$fetch`; `server/utils/` автоимпортируются только на верхнем уровне; renderer-логика — `useServerHooks()`, ин-процессный fetch — `serverFetch(event, path)`.
- Автоимпорт: компоненты по имени файла (папка = префикс), `Lazy`-префикс для ленивых; свои композаблы — из `app/composables/`; `shared/` доступно и клиенту, и серверу.
- Модули/слои: локальные — `modules/`, распределяемые — `@nuxtjs/`, `nuxt-*`; слои — `layers/` и `extends`.

## Nuxt-модули

- Скелет: `npx nuxi init -t module my-module`, `src/module.ts` (entry) + `src/runtime/` (components, composables, plugins, server), `playground/`, `test/fixtures/`.
- Три вида: published (npm), local (`modules/`), inline (`nuxt.config.ts`, простые хуки).
- `defineNuxtModule` + Nuxt Kit; зависимости шаблонов через `dependsOn` и явный watcher-режим; авторские модули — `advanced-module-authoring` (keyed composables, зависимости).
- Тесты модуля — E2E на фикстурах (`@nuxt/test-utils`), релиз/CI — по шаблонам `ci-workflows`.
- Тяжёлые референсы модуля грузить по одному (development / template-dependencies / testing-and-publishing / ci-workflows), не все сразу.

## Nuxt UI (v4)

- Стек: Reka UI + Tailwind CSS + tailwind-variants; работает в Nuxt, Vue (Vite), Laravel/Adonis (Inertia).
- Обязательно: корень приложения в `<UApp>` (тосты, тултипы, программные оверлеи; есть prop `locale`).
- Только семантические цвета: `primary`, `secondary`, `success`, `info`, `warning`, `error`, `neutral` и токены вида `text-default`, `bg-elevated`, `border-muted`. Сырая палитра Tailwind (`text-gray-500`) запрещена.
- Настройка темы: `app.config.ts` → `ui: { colors: { primary: 'indigo', neutral: 'zinc' } }`; свои оттенки — `@theme static` с 11 ступенями (`--color-brand-50..950`); новые семантические имена регистрировать в `ui.theme.colors`.
- Приоритет переопределений: `ui`-prop / `class`-prop → глобальный конфиг → дефолты темы.
- Слоты/варианты читать в сгенерированных файлах темы: `.nuxt/ui/<component>.ts` (Nuxt), `node_modules/.nuxt-ui/ui/<component>.ts` (Vue) — там же полный список слотов и классов.
- Иконки — `i-{collection}-{name}`, по умолчанию `lucide`; MCP `https://ui.nuxt.com/mcp` (`search-components`, `search-composables`, `search-icons`, `get-component`, `get-component-metadata`, `get-example`) для API, скилл — для выбора компонента.
- Формы: валидация через Standard Schema, ошибки/лейауты полей — по `guidelines/forms`; разметка страниц — по рецептам (landing, dashboard, docs, chat, editor; data-tables, auth, overlays, navigation).
- Vue-установка: `@nuxt/ui/vite` в `vite.config.ts`, `@nuxt/ui/vue-plugin` в `main.ts`, `@import "@nuxt/ui"` в CSS, `class="isolate"` на `#app`; Inertia — `ui({ router: 'inertia' })`.

## Nuxt Content

- Коллекции в `content.config.ts`: `defineCollection({ type: 'page', source: 'docs/**', schema: z.object({...}) })` внутри `defineContentConfig`.
- Запросы в странице — через `useAsyncData(route.path, () => queryCollection('docs').path(route.path).first())` и `<ContentRenderer :value="page" />`.
- Типы коллекций проверяются `npx nuxi typecheck`; пустой результат сначала проверять по `source` (включая `.navigation.yml`), потом менять запрос.
- Разделение ответственности: Content — коллекции/запросы/парсинг/рендер; Studio — редактор и публикация; Nuxt UI — компоненты; Nuxt — страницы и рендер.
- MDC/`ContentRenderer`, prose-компоненты, подсветка, навигация (`navigation`/`surroundings`/`search`), БД-адаптеры, хуки и миграция v2 — по разделам `rendering`, `querying`, `collections`, `config`, `advanced`.

## Nuxt i18n

- `@nuxtjs/i18n`: опции модуля — в `nuxt.config`, опции Vue I18n — в `i18n/i18n.config.*`, сообщения — в файлах локалей (`i18n/locales/` по умолчанию).
- Один и тот же код локали в конфиге, хелперах маршрутов, файлах и fallback-правилах; `defaultLocale`, `locales[].language` (BCP 47), `locales[].file`.
- Ссылки только через локализованные хелперы/`switchLocalePath` и композаблы модуля — чтобы роутинг, загрузка сообщений и SEO делили одно состояние локали.
- Проверка: `nuxi prepare` + typecheck + открыть маршрут в default и вторичной локали (сообщение, URL, language-мета, fallback).

## Nuxt SEO

- Мета-модуль `@nuxtjs/seo` = `nuxt-site-config`, `@nuxtjs/robots`, `@nuxtjs/sitemap`, `nuxt-og-image`, `nuxt-schema-org`, `nuxt-seo-utils`, `nuxt-link-checker`.
- База — `site` в `nuxt.config` и `useSiteConfig()`; дальше `useRobotsRule()`, `defineSitemapEventHandler()`, `defineOgImage()`, `useSchemaOrg()`, `useBreadcrumbItems()`.
- Content v3: `asSeoCollection({ type: 'page', source: 'posts/**' })` включает sitemap/og-image/schema-org из frontmatter (`ogImage`, `sitemap`, `robots`, `schemaOrg`).
- Порядок в `modules`: `@nuxtjs/seo` ДО `@nuxt/content`.

## Nuxt Studio

- Studio — только редактирование/публикация; коллекции, схемы, запросы, рендер остаются за `@nuxt/content`.
- Конфиг: `modules: ['@nuxt/content', 'nuxt-studio']`, `studio.repository = { provider: 'github', owner, repo, branch }`; креды только в env: `NUXT_STUDIO_AUTH_GITHUB_CLIENT_ID` / `..._SECRET`.
- Роут по умолчанию — `/_studio`. Локально проверять правку файлов, затем на SSR-деплое — логин и один цикл публикации до коммита в ветку.
- Конфликты/стратегия веток/monorepo — раздел deployment; наборы полей и валидаторы — в `content.config`.

## NuxtHub (v0.10.x)

- `modules: ['@nuxthub/core']`, `hub: { db: 'sqlite' | 'postgresql' | 'mysql', kv: true, blob: true, cache: true, dir: '.data', remote: false }`; `remote: true` — работать с продовыми биндингами в dev.
- Виртуальные модули: `hub:db` (`db`, `schema`), `hub:kv`, `hub:blob`; на сервере всё автоимпортируется.
- БД — Drizzle ORM: схема в `server/db/schema.ts` (или `schema/*.ts`), `db.select/insert/update/delete`, `db.query.*`; типизация для клиента — `typeof users.$inferSelect` / `$inferInsert` в `shared/types/`.
- Миграции: `npx nuxt db generate | migrate | sql "<SQL>" | drop <TABLE> | drop-all [--force] | squash | mark-as-migrated [NAME]`; авто-применение на `nuxi dev`/`build`, трекинг в `_hub_migrations`.
- Диалекты: sqlite локально в `.data/db/sqlite.db`, в прод — D1/Turso; postgresql локально PGlite, прод postgres-js/neon-http; mysql только в прод (mysql2). Опции: `casing: 'snake_case'`, `migrationsDirs`, `applyMigrationsDuringBuild/Dev`, `replica`.
- KV: `kv.set/get/has/del/keys/clear`, TTL в секундах; лимиты 25 MiB значение / 512 байт ключ; `getAndDelete`/`increment` только Redis/Upstash.
- Blob: `blob.put(path, body, { contentType, access: 'public' | 'private', addRandomSuffix, prefix })`, `get`, `list`, `serve(event, path)`, `del`, `head`; хелперы `blob.handleUpload(event, {...})`, `ensureBlob(file, { maxSize, types })`, `blob.handleMultipartUpload(event)`; клиент — `useUpload`, `useMultipartUpload`.
- Кэш: `cachedEventHandler`, `defineCachedFunction` (`maxAge`, `name`, `getKey`); инвалидация `useStorage('cache').removeItem('nitro:functions:<name>:<key>.json')` / `.clear('nitro:handlers')`.
- Хуки сборки: `hub:db:schema:extend`, `hub:db:migrations:dirs`, `hub:db:queries:paths`.
- Cloudflare: wrangler.json генерируется из `hub` (`db.driver: 'd1'`, `kv.driver: 'cloudflare-kv-binding'`, `blob.driver: 'cloudflare-r2'`); `CLOUDFLARE_ENV=preview`; D1 по HTTP — `driver: 'd1-http'` + `NUXT_HUB_CLOUDFLARE_ACCOUNT_ID/API_TOKEN/DATABASE_ID`.
- Realtime: `nitro: { experimental: { websocket: true } }` + `defineWebSocketHandler({ open, message, close })`.
- Убрано в 0.10: `hubAI()`, `hubBrowser()`, `hubVectorize()`, `npx nuxthub deploy`, NuxtHub Admin.

## Nuxt Better Auth

- `@nuxtjs/better-auth`: клиентская сессия/формы — `client-auth`, серверные проверки — `server-auth`, защита маршрутов — `route-protection`, плагины — `plugins`, БД/NuxtHub — `database`, типы — `types`.
- Обязательное правило: защищённые чтения и мутации API проверяются серверно через `requireUserSession(event)`; route rules и page meta — только для навигации.
- Редиректить только на провалидированный локальный путь.
- `clientOnly`-режим: без локальных серверных хелперов и без SSR-гидрации сессии.
- После серверного изменения полей сессии — `refreshSessionCookieCache(event)`; кастомные клиентские эндпоинты, создающие/меняющие сессию, оборачивать в `runWithSessionRefresh()`.
- Проверять версию установленного пакета: скилл может быть новее lockfile; финал — typecheck + минимальный auth-тест.

## nuxt-users

- Установка: `nuxt-users` + пиры `db0`, `better-sqlite3`, `bcrypt`, `nodemailer` (MySQL — `mysql2`, PostgreSQL — `pg`); модуль в `nuxt.config.ts`; `npx nuxt-users migrate` (из каталога с `nuxt.config`), `npx nuxt-users create-user -e ... -n "..." -p ... [-r role]`.
- Конфиг — `nuxtUsers`: `connector.name/options`, `apiBasePath` (`/api/nuxt-users`), `tables.*`, `mailer`, `siteUrl` (обязателен в проде — Host-заголовку доверяют только в dev), `passwordResetUrl`/`emailConfirmationUrl`.
- Авторизация — роли → пути: `auth.permissions: { admin: ['*'], user: ['/profile', '/api/nuxt-users/me'] }`, `auth.whitelist` (публичные пути; `/login` публичен всегда), `tokenExpiration` (1440 мин), `rememberMeExpiration` (30 дней), `allowCustomRoles` (по умолчанию `false`).
- Пароли — `passwordValidation` (`minLength`, `requireUppercase/Lowercase/Numbers/SpecialChars`, `preventCommonPasswords`); удаление — `hardDelete` (по умолчанию soft).
- Композаблы: `useAuthentication()` (`user`, `isAuthenticated`, `login(user, rememberMe?)`, `logout()`, `fetchUser(useSSR?)`, `initializeUser()`), `useUsers()` (админский CRUD + пагинация), `usePublicPaths()`, `usePasswordValidation()`, `useNuxtUsersLocale()`.
- Компоненты: `NUsersLoginForm` (`@success` → `login(user)`), `NUsersLogoutLink`, `NUsersProfileInfo`, `NUsersResetPasswordForm`, `NUsersList`, `NUsersUserForm`.
- Редирект на логин в защищённом маршруте = дыра в `auth.permissions`; CLI не находит конфиг = запуск не из корня проекта; ошибки драйвера = неверный peer.

## Nitro

- Nitro v3 (beta, 3.0.260903): пакет `nitro` (не `nitropack`), H3 v2, web-standard `Request`/`Response`, **автоимпорты убраны** (импортировать всё явно), сканирование каталогов только при заданном `serverDir`, `useStorage` → `useKV` (`nitro/kv`), опция `storage` → `kv`, `swr` по умолчанию `false`.
- Маршруты — файловые: `routes/` → `/`, `api/` → `/api`; один обработчик на файл; суффикс метода `users.post.ts`; `[name].ts`, `[...name].ts`, глобальный `[...].ts` (`event.context.params._`); группы `(admin)/`; окружения `test.get.prod.ts`; `ignore: ['routes/**/_*']`.
- Обработчик: `export default defineHandler((event) => ...)`; возвращать тело или бросать ошибку. `event.req` (Request), `event.res`, `event.url` (URL), `event.path`, `event.method`, `event.context.params`. Тело — нативным API, `readBody` из H3 v2 убран: `await event.req.json()/text()/formData()`.
- Ошибки — `new HTTPError({ status: 404, message })` (замена `createError`); прочие throw → 500 и скрытый стек; кастомный рендер — `defineErrorHandler((error, event) => Response)`, `errorHandler`/`devErrorHandler`.
- Middleware (`middleware/*.ts`) выполняется до матчинга, ничего не возвращает (return завершает запрос); порядок — числовые префиксы (`01.`, `10.`); route-scoped — через `handlers: [{ route, handler, middleware: true }]`.
- Route rules (`nitro.config.ts` → `routeRules`, руо3-глоб): `swr`, `cache`, `headers`, `cors`, `redirect` (307 по умолчанию), `proxy`, `static`, `prerender`, `isr`; правила мержатся от общего к частному, `false` отключает унаследованное; при `cache`/`swr` обработчик оборачивается в `defineCachedHandler`. Ключей `auth`/`basicAuth` нет — только middleware (или h3 `basicAuth`).
- Runtime config переопределяется env `NITRO_*`; серверные опции — `NITRO_PORT`/`PORT`, `NITRO_HOST`/`HOST`, `NITRO_UNIX_SOCKET`, `NITRO_SSL_CERT`/`NITRO_SSL_KEY` (TLS терминируется на Nitro), `NITRO_SHUTDOWN_*`. Опции читаются только из plain-object экспорта — не из инстансов фреймворка.
- Хранилище — unstorage (`useKV`), кэш (`defineCachedHandler`, `defineCachedFunction`, SWR, инвалидация), задачи (on-demand + cron, `runTask`), WebSocket/SSE (`defineWebSocketHandler`, pub/sub, namespaces), БД через db0 (`useDatabase`), OpenAPI (`defineRouteMeta`, Scalar/Swagger UI).
- Плагины/хуки — `definePlugin`, runtime-хуки, перехват ошибок; деплой — пресеты (Node/Bun/Deno/Cloudflare/Vercel/Netlify), `compatibilityDate`. При сомнениях v2/v3 — сначала `advanced-migration`.
- Самохостинг Node: `NITRO_SSL_CERT`/`NITRO_SSL_KEY` или TLS снаружи; SSL, скейлинг и мониторинг — ответственность деплоя.

## Pinia

- Nuxt: `npx nuxi module add pinia` — ставит `@pinia/nuxt` + `pinia`; у Pinia v4 `@vue/devtools-api` — обязательный peer. Автоимпорт `defineStore`, `storeToRefs`, `acceptHMRUpdate`, `usePinia()`. Сторы в `app/stores/` (Nuxt 4) автоимпортируются; свои каталоги — `pinia.storesDirs: ['./stores/**']`.
- Деструктуризация состояния/геттеров — только через `storeToRefs(store)`; экшены деструктурировать можно (они привязаны к стору).
- Сторы вызываются внутри функций (setup, гвард, экшен), не на уровне модуля — SSR-изоляция.
- SSR-загрузка в странице — `await callOnce('user', () => store.fetchUser())`; повторный запрос на каждой навигации — `{ mode: 'navigation' }`.
- Вне компонентов (middleware/гварды/другие сторы) — явный инстанс: `const nuxtApp = useNuxtApp(); const store = useStore(nuxtApp.$pinia)`.
- Плагин Pinia в Nuxt — через `defineNuxtPlugin(({ $pinia }) => { $pinia.use(MyPlugin) })`; HMR — `acceptHMRUpdate(useStore, import.meta.hot)` в конце файла стора.
- Экшены — асинхронные, состояние меняется только в них; `$subscribe`/`$onAction` для внешних эффектов; SSR-гидрация состояния — автоматическая, XSS-экранирование включено.
- Тесты — `@pinia/testing` (`createTestingPinia({ stubActions, initialState })`), без него — «injection Symbol(pinia) not found».
- Основные паттерны (setup-store по умолчанию, возврат всего состояния, store-vs-local, циклы между сторами, SSR-утечка module-scope состояния) — в `impulse/frontend/references/pinia.md`.

## VueUse

- Перед собственным кодом проверять VueUse: `useEventListener`, `useResizeObserver`, `useIntersectionObserver`, `useLocalStorage`/`useSessionStorage`/`useStorage`, `useDebounceFn`, `useClipboard`, `useMediaQuery`, `useBreakpoints`, `useDark`/`useColorMode`, `useElementSize`, `useElementVisibility`, `useWindowScroll`, `useVirtualList`, `onClickOutside`, `onKeyStroke`, `useThrottleFn`, `useAsyncState`, `useRefHistory`, `useTemplateRefsList`, `createSharedComposable`, `createGlobalState`, `createInjectionState`.
- Правило вызова (`Invocation`): `AUTO` — применять сразу; `EXTERNAL` — только если зависимость уже установлена (иначе не тащить); `EXPLICIT_ONLY` — только по явному запросу. Инструкции пользователя/`AGENTS.md` перекрывают правило.
- SSR: у браузерных функций окно конфигурируемое (`defaultWindow`), но на сервере его нет — для данных, нужных до гидрации, брать `useState`/`useCookie`, а не `useLocalStorage` (локальное хранилище доступно только клиенту).
- Перед использованием конкретной функции — сверить её reference (`references/<name>.md`) по сигнатуре и опциям; не угадывать.
- `createSharedComposable` — на несколько инстансов; `createInjectionState` — для provide/inject состояния; `useDebounceFn`/`useThrottleFn` вместо ручных таймеров с утечками.

## Reka UI (бывший Radix Vue)

- Версия v2.11.0; v3 — alpha (ESM-only, `data-state` нормализован, календарь через view/granularity) — в прод не ставить.
- Установка: `modules: ['reka-ui/nuxt']` (автоимпорт всех компонентов) или `RekaResolver()` в `unplugin-vue-components`.
- Модель: части `Root` → `Trigger` → `Portal` → `Overlay` → `Content` → `Title`/`Description`/`Close`; controlled — `v-model` (`v-model:open`), uncontrolled — `default*` props; `forceMount` для анимационных библиотек; `asChild` рендерит поведение на дочерний элемент без обёртки.
- Доступность: WAI-ARIA из коробки, `DialogTitle`/`DialogDescription` обязательны (иначе нет имени/описания); `dir` на Popper для RTL/LTR; `ConfigProvider` (`teleportTo`, `useId` на Vue 3.5+ имеет приоритет над нативным `useId`).
- Виртуализация — Combobox, Listbox, Tree; `estimateSize` может быть функцией.
- Композаблы `useLocale`, `useDirection`; для стилизованных компонентов — Nuxt UI / shadcn-vue поверх Reka, не свой велосипед.

## Regle (формы)

- `useRegle(state, rules)` из `@regle/core` + `@regle/rules` (опционально `@regle/schemas` для Zod/Valibot/ArkType); Vue 3.3+, TypeScript 5.1+.
- Правила зеркалят структуру данных; все правила опциональны — `required` добавляется явно; модификаторы `autoDirty`, `lazy`, `silent`, `rewardEarly`, `disabled`, `validationGroups`.
- Объект `r$`: значения через `v-model="r$.$value.name"`, ошибки `r$.$errors.name` / `$error`, флаги `$invalid`, `$dirty`, `$pending`, методы `$validate()`, `$touch()`, `$reset()`; вывод ошибок — `getErrors`/`flatErrors`.
- MCP-сервер `npx @regle/mcp-server` — свежее API; расширенные темы (коллекции, async, серверные ошибки, scoped validation, варианты) — `regle-advanced`; типы — `regle-typescript`.

## UnoCSS

- Сначала найти `uno.config.*` / `unocss.config.*` и понять набор пресетов/правил/шорткатов; если конфиг неясен — только обычный `class` (без attributify и прочей магии).
- Пресеты: `presetWind3` (Tailwind v3 / Windi, самый частый), `presetWind4` (Tailwind v4, современный CSS), `presetMini` (минимум); фичи — `presetIcons` (иконки через Iconify), `presetAttributify`, `presetTypography`, `presetWebFonts`, `presetTagify`, `presetRemToPx`.
- Трансформеры: `variantGroup` (`hover:(bg-red text-white)`), `directives` (`@apply`, `@screen`, `theme()`, `icon()`), `compileClass`, `attributifyJsx`.
- Тема/токены — `theme`, варианты `hover:`/`dark:`/адаптив, `safelist`/`blocklist`, `layers` + `outputToCssLayers`, processors (Lightning CSS).
- Nuxt-интеграция — `@unocss/nuxt`; Vite — `@unocss/vite`; Tailwind-совместимость синтаксиса переносится, но конфиг UnoCSS свой.

## Сборка: Vite 8

- Vite 8 (Rolldown + Oxc вместо esbuild + Rollup): `vite.config.ts`, ESM, `defineConfig`, условный конфиг через функцию, `loadEnv`.
- Возможности: `import.meta.glob`, запросы к ассетам (`?raw`, `?url`), `import.meta.env`, HMR API; плагины — Vite-хуки, виртуальные модули, порядок плагинов; окружения — Environment API (Vite 6+).
- Vue-плагины: `@vitejs/plugin-vue` (SFC), `@vitejs/plugin-vue-jsx`. SSR — `vite build --ssr`, `ssrLoadModule`, middleware-режим.
- Миграция на Rolldown/Oxc — отдельный reference; не тянуть старые esbuild-плагины без проверки.

## Vitest 5

- Конфиг — в `vite.config.ts` через `defineConfig` (общий с Vite) или `vitest.config.ts`; API совместим с Jest, ESM/TS/JSX нативно.
- `vi.*`: `vi.mock`, `vi.spyOn`, `vi.fn`, `vi.useFakeTimers`, `vi.hoisted`, `vi.waitFor`; моки модулей поднимаются (`hoisted`) до импортов.
- Хуки `beforeEach`/`afterEach`/`beforeAll`/`afterAll`/`aroundEach`; `test.skip`/`only`/`concurrent`; фильтрация по имени/паттерну/тегам; `test.extend` (фикстуры), `context.expect`.
- Проекты (`projects`) вместо workspace-конфигов; окружения `node`/`jsdom`/`happy-dom`; покрытие V8 или Istanbul; `bench` для бенчмарков.
- Тип-тесты — `expectTypeOf`/`assertType`; снапшоты — `toMatchSnapshot`/inline, но не как единственный ассерт.

## Прочее

- **arkenv**: типизированные env-переменные, единый вход `import { env } from './env'`. Движки: `@arkenv/core` (ArkType DSL, `"number.port = 3000"`, авто-коэрция) и `@arkenv/standard` (Zod/Valibot, Standard Schema). Nuxt — модуль `@arkenv/nuxt` (валидация на буте Nitro + runtime-прокси-гард). Правила: не использовать `import.meta.env`/`process.env` напрямую; не создавать ambient `.d.ts`-аугментации (`ImportMetaEnvAugmented` удалены в v1); секреты не префиксовать `NUXT_PUBLIC_`/`VITE_`; серверный модуль в Nuxt никогда не импортировать из клиентского кода. CLI: `pnpm dlx arkenv init --agent` (`--yes --quiet --json`, отказ — `ok: false` с `error.code` и `nextActions`, `--force` сам не подразумевается), `arkenv check --schema | --verify-example | --json`.
- **comark**: markdown-парсер с компонентами (блоки `::alert{type="info"}` / `::`, инлайн `:icon`), built on markdown-it, CommonMark + GFM, YAML frontmatter, TOC, Shiki. Рендеры: `@comark/vue` (`<Markdown :value="..." />`), `@comark/react`, `@comark/svelte`, `@comark/angular`, `@comark/html`, `@comark/ansi`, Nuxt-модуль `@comark/nuxt`. `parseMarkdown()` → `{ nodes, frontmatter, meta }`; streaming-режим с auto-close для вывода LLM, `componentsManifest` для ленивых компонентов, `__node` для доступа к узлу.
- **nanime**: Nuxt-модуль поверх Anime.js v4; композаблы и компоненты автоимпортируются, ждут mount (SSR-safe), пересобираются на изменении реактивных входов и откатываются на unmount. Выбор: `useAnimate`/`useWaapiAnimate`, `useAnimatable` (частые значения), `useAnimeTimeline`, `useAnimeScroll`, `useSplitText`, `useScrambleText`, `useDraggable`, `<AnimeTransition>`, `<AnimeTransitionGroup>`, `<AnimeLayoutGroup>`/`useAnimeLayout`. Типы/утилиты только из алиасов `#nanime/types`, `#nanime/utils` (`stagger`, `random`, `animate`), `#nanime/easings`, `#nanime/proxies/svg|text`, не из `animejs`. Параметры с шаблонным ref — геттером (`() => ({ target: el.value ?? undefined })`), вызов композаблов только в `setup`, `deps` обязателен для списковых/лейаут-групп, `reducedMotion` — опция модуля (`'never' | 'system' | 'always'`), `keepTime: true` для продолжения с середины.
- **selaras** (`@sewadah/selaras`): каталог компонентов с префиксом `S` (настраиваемый): `SApp`, Form/FormField, Select, Autocomplete, InputNumber, DatePicker, ColorPicker, Dropdown, CommandPalette, Table, Timeline, Tree, Modal, Drawer, Slideover, Popover, Tooltip, Card, Tabs, Dashboard-композиты. Темизация — CSS-токены, `app.config.selaras.ui`, scoped `STheme`; иконки — `app.config.selaras.icons`; локализация — `app.config.selaras` messages; `adaptive` — opt-in. API не выдумывать: сначала каталог/`llms.txt`/установленные типы.
- **nuxt-protokit** (`@websideproject/nuxt-protokit`): schema-driven прототипы на Y.js CRDT + IndexedDB, мультитаб-синк, опциональный серверный синк. `definePrototype({ key, title, fields, derived, collections, visualizations })`, `usePrototype(schema)`, `useProtoCollection()`, `useProtoDoc()`; компоненты `<ProtoTool>`, `<ProtoDashboard>`, `<ProtoCrudModal>`, `<ProtoCalendar>`, `<ProtoViz>`, `<ProtoActionBar>`; headless — `defineHeadlessSchema`; расширения — `defineProtokitExtension` + хук `protokit:register-extension`. Конфиг: `protokit.serverSync` (`true` → `/api/yjs`, `false` — только локально).
- **yapyak**: i18n-компилятор, где ключ — сама строка: `t('Save changes')`; ICU-плейсхолдеры (`{count, plural, one {# item} other {# items}}`, `select`, `selectordinal`, date/time/number), `format.list()`, `format.relativeTime()`, `t.as('action', 'Open')` для омонимов, `t.in('sv', ...)` для форсированной локали, `<RichText>` для тегов в строке. Правила: только статический строковый литерал и inline-объект параметров (не переменные, не шаблонные строки — `YAP0002`/`YAP0006`); `t()` внутри компонента/функции, не на уровне модуля (`YAP0055`); не склеивать строки вокруг `t()`; в `plural`/`select` обязательна ветка `other` (`YAP0008`); писать только ветки исходного языка. Nuxt: `modules: ['@yapyak/nuxt']`, процессор `nuxt()` из `@yapyak/nuxt/processor`, `nuxi module add yapyak`; Nuxt 4.1+, Node 22.23.4+, Vite 8+. Локали — `npx yapyak add sv`, `.yapyak/` в `.gitignore`, типы в `tsconfig.json`.
- **eve**: файловый фреймворк для durable AI-агентов (instructions, skills, tools, connections, channels, subagents, schedules — файлы каталога). Единственный источник истины — документация внутри пакета: `node_modules/eve/docs/`, начало — `README.md`; скилл сам по себе не руководство. Старт: `npm install eve` / `npx eve init <agent-name>`.
