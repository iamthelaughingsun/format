# TypeScript-экосистема: NestJS, Next.js, Drizzle, auth, валидация, монорепо

Источник: giuseppe-trisciuoglio/developer-kit (typescript plugin).

Типизация React-компонентов/хуков — `typescript-react.md`; сборка Vite и сплиттинг —
`react-vite.md`; клиентское состояние (TanStack Query, Zustand) — `state-management.md`;
базовые утилиты Tailwind — `tailwind.md`.

## NestJS: модули и DI

- Один `@Module()` на доменную фичу; экспортировать только нужное наружу, внутренние провайдеры держать приватными; кросс-каттинг (logging, config, cache) — `SharedModule`.
- `forwardRef()` — только крайняя мера; предпочтительно перестроить модули.
- Скоупы провайдеров: `DEFAULT` (singleton) по умолчанию; `REQUEST` — данные запроса (tenant, user); `TRANSIENT` — на каждую инъекцию. `REQUEST` каскадится на всех зависимых — вводить только с обоснованием.
- Только конструкторная инъекция (никакой property injection, никаких `new` для инжектируемых сервисов). Кастомные провайдеры: `useClass`, `useValue`, `useFactory`, `useExisting`.
- Пайплайн запроса: Middleware → Guards → Interceptors (before) → Pipes → Handler → Interceptors (after) → Exception Filters.
- Контроллеры тонкие: только HTTP-метод, статус, DTO, делегирование в сервис; бизнес-логика и доступ к БД — в сервисе/репозитории, никогда в контроллере.
- `@nestjs/config` с типизированной схемой; не читать `process.env` россыпью, не хардкодить `DATABASE_URL`/`JWT_SECRET`.

## NestJS: валидация, ошибки, тесты

- `ValidationPipe` глобально с `{ transform: true, whitelist: true }`; все поля DTO с декораторами `class-validator`; коэрция через `class-transformer` (`@Type()`, `@Transform()`); отдельные DTO для Create / Update / Response.
- `ParseUUIDPipe`, `ParseIntPipe` и др. для параметров пути; не принимать `@Body() body: any`.
- Ошибки: свои классы, наследующие `HttpException` (`OrderNotFoundException`); глобальный `ExceptionFilter` для единого формата; `NotFoundException` вместо `500` с `error.message`; Result-паттерн для ожидаемых бизнес-ошибок; не глотать исключения.
- Guard'ы для авторизации, не inline-проверки `req.user.role`: `@UseGuards(JwtAuthGuard, RolesGuard)` + `@Roles(Role.ADMIN)`; порядок — JWT guard до Roles guard.
- OpenAPI/Swagger декораторы (`@ApiTags`, `@ApiOperation`, `@ApiResponse`) на эндпоинтах.
- Тесты: unit для сервисов через `Test.createTestingModule` с `{ provide: Repo, useValue: { findAll: jest.fn() } }`; e2e для контроллеров; проверять поведение, не детали реализации.
- Транзакции в `db.transaction(async (tx) => ...)`, короткие, без вложенных и без сетевых вызовов внутри.
- Микросервисы: транспорты TCP/Redis, отдельные `@MessagePattern`-хендлеры; GraphQL — через `@nestjs/graphql` (resolver'ы повторяют тонкость контроллеров).

## NestJS code review

- Порядок: scope (`glob`/`grep` по controllers/services/modules/guards/interceptors/pipes) → структура модулей → DI → контроллеры → сервисы → security → тесты → валидация находок → отчёт.
- Каждая Critical/Warning-находка обязана иметь доказательство (файл, строки, точный сниппет) и конкретный фикс; стилевые предпочтения и субъективные замечания удалять или понижать.
- Формат отчёта: Summary со score 1–10 → Critical (Must Fix) → Warnings (Should Fix) → Suggestions → Positive Observations → Recommendations с примерами кода.
- Типовые антипаттерны: толстый контроллер с `@Body() body: any` и репозиторием в конструкторе; `new EmailService()` внутри сервиса; `try/catch` с `throw new HttpException(error.message, 500)`; проверка роли внутри хендлера; `AppModule`-монолит вместо feature-модулей; отсутствие DTO/валидации.
- Не навязывать один ORM (TypeORM/Prisma/Drizzle/MikroORM) и не предлагать архитектурные переписывания без критических причин; уважать конвенции проекта.

## NestJS + Drizzle: CRUD-модуль

- Drizzle-клиент — инжектируемый провайдер (`DatabaseService`); репозиторий инкапсулирует запросы; схемы — отдельными файлами по доменам.
- Генератор: `python scripts/generate_crud.py --feature <name> --fields '<json-array>'
  --output ./libs/server` (JSON в одинарных кавычках).
- Структура: `controllers/`, `services/` (+ `*.service.spec.ts`), `dto/`, `schema/ <feature>.table.ts`, `<feature>-feature.module.ts`.
- Модуль: `forRootAsync` (lazy-конфиг `defaultPageSize`/`maxPageSize`), экспортирует сервис, импортирует `DatabaseModule`.
- Контроллер: POST/GET/PATCH/DELETE + валидация query для пагинации; сервис: soft delete через `deletedAt`, пагинация limit/offset, фильтрация, типобезопасные возвраты.
- DTO: Zod-схемы Create/Update и query-фильтров (`drizzle-zod`, `nestjs-zod`).
- Обязательные проверки после генерации: `npx tsc --noEmit`, `npm test --
  --testPathPattern=<feature>`; миграции создавать отдельно; auth-guard'ы генератор не добавляет; сложные запросы/транзакции дописывать руками.

## Clean Architecture / DDD в NestJS

- Слои снаружи внутрь: Infrastructure (фреймворки, БД) → Adapters (controllers, repositories) → Application (use cases, DTO) → Domain (entities, value objects, aggregates, domain events, repository ports).
- Dependency Rule: зависимости только внутрь; домен не знает про NestJS, ORM и HTTP.
- Ports — интерфейсы потребностей приложения; adapters — конкретные реализации; DI-токены и декораторы только во внешних слоях, сущности — обычные конструкторы.
- DDD-тактика: entities с идентичностью и логикой; value objects иммутабельны и валидируются в конструкторе; aggregates защищают инварианты; domain events фиксируют изменения; repository ports узкие.
- Rich domain model, не anemic: логика в сущностях, а не только в сервисах; use case — один сценарий с методом `execute`; маппинг domain↔ORM в persistence-адаптере.

## Next.js App Router

- Файловые конвенции: `page.tsx`, `layout.tsx`, `loading.tsx`, `error.tsx`, `not-found.tsx`, `route.ts`, `proxy.ts`.
- Server Components — дефолт (async, прямой доступ к данным). `"use client"` только для хуков, browser API и обработчиков событий; клиентский компонент не может быть async; `window`/`document` в Server Component бросают ошибку.
- `"use server"` — в отдельных файлах; действия форм и мутаций. Server Actions — публичные эндпоинты: валидировать Zod'ом и проверять авторизацию.
- Next.js 16: `params`/`searchParams` — Promise; `cookies()`, `headers()`, `draftMode()` асинхронны (забытый `await` даёт Promise вместо значения); `proxy.ts` вместо `middleware.ts`.
- Кэш: `"use cache"`, `cacheLife`, `cacheTag`; ревалидация `revalidateTag`/ `revalidatePath` (предпочтительно on-demand, а не по времени); `React.cache()` для дедупликации в пределах рендера.
- Данные: `fetch` в Server Components, `Promise.all()` для независимых запросов, без водопадов; `Suspense`/`loading.tsx` для стриминга; `cache: 'no-store'` для динамики.
- Статика: `generateStaticParams`; мета: `generateMetadata`, OpenGraph, sitemap; `next/image`, `next/font`; пакет `server-only` в серверных модулях.
- Роутинг: параллельные маршруты `@folder`, перехватывающие маршруты, route groups.
- Server Component не может использовать хуки и браузерные API; клиентские компоненты — листья дерева; `dynamic(..., { ssr: false })` недоступен в Server Component.

## Next.js: данные и мутации

- (`state-management.md` — query keys, инвалидация, optimistic) SWR/React Query — для realtime, пользовательских взаимодействий и фоновых обновлений; серверный fetch — для первичных данных; гидратация обязательна, иначе hydration mismatch.
- Кэширование: статика — длинный интервал; динамика — короткий/`no-store`; персональные данные — dynamic rendering, никогда `force-cache` (cache poisoning).
- Последовательные запросы — только при реальной зависимости; независимые — параллельно.
- `force-cache`/`revalidate`/`cache` не путать с клиентским кэшем SWR/RQ.
- Клиентские фетчи — в Error Boundary с reset; отписки и cleanup в `useEffect`.
- Server Actions: мутации с ревалидацией; ошибки форм — `useActionState`, оптимистика — `useOptimistic`.

## Next.js: аутентификация (Auth.js 5)

- `auth.ts` в корне: провайдеры + callbacks; `app/api/auth/[...nextauth]/route.ts`; `middleware.ts`; секрет `AUTH_SECRET` через `openssl rand -base64 32`, `.env.local`.
- `auth()` в Server Components и Server Actions; `useSession()` — только для реактивных обновлений на клиенте; повторные проверки — через `cache()`.
- Middleware — optimistic-проверка (redirect), работает на Edge: нельзя драйверы БД и Node API; полную проверку и сессию делать в DAL / Server Action.
- Server Components не умеют ставить cookie — только Server Actions.
- Каждый Server Action аутентифицирует сам: middleware недостаточно; `unauthorized()` для неаутентифицированных, `redirect()` для остальных случаев.
- RBAC: роли в сессии и проверка в компоненте/действии; ошибки — корректные HTTP-коды.
- Токены — в `httpOnly`-cookie, `sameSite`, HTTPS в продакшене; расширение типов — `types/next-auth.d.ts`; в тестах мокать `auth()`.

## Next.js: производительность

- Ориентиры: LCP → изображения и шрифты; INP → меньше JS и Server Components; CLS → размеры и `next/font`.
- `next/image` для всех картинок: `width`/`height` или `fill` + `sizes`, `priority` только для LCP-изображения, `placeholder="blur"`, `remotePatterns` в `next.config`.
- `next/font` вместо CSS-импортов: `subsets`, `display: 'swap'`, `variable`, проброс в Tailwind; ноль CLS.
- Тяжёлое ниже сгиба — `dynamic()`; критичный контент не ленивить (SEO).
- Бандл: `@next/bundle-analyzer`, именованные экспорты для tree-shaking, ESM вместо CJS, `modularizeImports`, избегать barrel-экспортов; клиентские компоненты — по необходимости.
- Кэш дорогих запросов — `unstable_cache` с осмысленными тегами и TTL по частоте изменений; `revalidatePath` для маршрутов.
- Конверсии: `useEffect`+fetch → async Server Component; `useState` для данных → прямой доступ к БД; клиентский fetch → ISR/`unstable_cache`; `img` → `next/image`; CSS-font → `next/font`. Замеры Lighthouse до/после обязательны.

## Next.js: деплой

- `output: 'standalone'` для Docker/контейнеров (Node 18+); `output: 'export'` — статика без сервера (runtime-env не работают); дефолт — `next start`.
- Docker: multi-stage, non-root пользователь, healthcheck через `app/api/health/route.ts`; один образ для всех окружений, конфиг — через runtime env.
- `NEXT_PUBLIC_*` инлайнится на билде и публичен — секреты только без префикса.
- `NEXT_SERVER_ACTIONS_ENCRYPTION_KEY` одинаковый на всех инстансах, иначе «Failed to find Server Action» в мульти-серверном деплое.
- `instrumentation.ts` в корне для OpenTelemetry; `.env.local` не коммитить; статика — за CDN; CI/CD через GitHub Actions с тестами и security-сканом.

## Next.js code review

- Границы: `'use client'` максимально глубоко, серверные модули не импортируются в клиентские, `server-only` на месте; нет клиентского fetch для первичных данных.
- Данные: `Promise.all`, нет водопадов, корректные `cache`/`revalidate`, нет утечки серверных данных в клиент.
- Кэш: осознанный выбор static/ISR/dynamic, `generateStaticParams`, `revalidatePath`/`revalidateTag`, cache-заголовки у route handlers.
- Server Actions: валидация на сервере, проверка авторизации, обработка ошибок, оптимистика; действия не должны без проверки выполнять чувствительные операции.
- Middleware: `config.matcher`, только необходимые маршруты, без тяжёлой логики.
- Каждый сегмент имеет `loading`/`error`/`not-found`; `generateMetadata` для динамики.
- Проверять находки по коду (без false positives); не предлагать миграцию Pages Router → App Router; кэш проверять на production-сборке.

## React 19 patterns (сверх типизации)

- `useTransition` — низкоприоритетные обновления (поиск/фильтр больших списков); `useDeferredValue` — stale-while-updating.
- `use()` — чтение промисов/контекста только во время рендера, обёрнуто в `Suspense`; `useOptimistic` — мгновенный отклик на мутации; `useFormStatus` — pending в дочернем компоненте формы; `useActionState` — результат Server Action.
- React Compiler включён → не писать руками `useMemo`/`useCallback`/`memo`.
- Состояние минимально, производные значения считать в рендере, не в эффектах; сложные переходы — `useReducer`; поднятие состояния — до ближайшего общего предка.
- `useEffect` только для синхронизации с внешними системами: полный массив зависимостей, cleanup для подписок и таймеров; состояние не мутировать, создавать новые ссылки.
- `key` — стабильные ID, не индексы; props Server→Client — сериализуемые.
- Server Actions валидировать; `use(promise)` — только в рендере, не в callback/эффекте.

## React code review

- Компонент: одна ответственность, < 200 строк, < 7 пропсов; композиция вместо флагов.
- Хуки: корректные зависимости, cleanup, отсутствие лишних ререндеров; состояние колокируется, не поднимается без нужды.
- Серверное состояние — TanStack Query/SWR, а не `useEffect` + `useState`.
- Доступность: семантический HTML сначала, ARIA только при недостатке семантики; label у полей, клавиатура, focus management; baseline — WCAG 2.1 AA.
- `React.memo` — только при измеренной стоимости ререндера; мемоизация не всегда полезна.
- TypeScript strict, без `any` в пропсах; error boundaries для сбоев.
- Не навязывать state-библиотеку и не переписывать рабочие компоненты без измеримой выгоды; уважать версию React.

## Drizzle ORM

- Диалекты: `pgTable` (`drizzle-orm/pg-core`), `mysqlTable`, `sqliteTable`, `mssqlTable`; типы — `$inferInsert` / `$inferSelect`.
- Связи — `relations()` / `defineRelations()`; внешние ключи только стрелкой `() => table.column`, иначе циклы.
- `db.transaction(async (tx) => ...)` для атомарных шагов; `tx.rollback()` бросает исключение; `.returning()` поддержан не всеми диалектами.
- Миграции: `generate` + `migrate` в проде, `push` — в разработке; миграции прогонять на staging.
- Индексы на частые фильтры и FK; cursor-пагинация для больших выборок; `.where()` и `.limit()` вместо вытягивания всего.
- Soft delete через `deletedAt`; upsert, батчи (чанками), audit trail — типовые паттерны.

## better-auth

- 4 фазы: БД (`user`, `account`, `session`, `verification_token` + миграции) → бэкенд (Drizzle-адаптер, auth-инстанс, контроллер) → фронтенд (`lib/auth.ts`, `middleware.ts`, sign-in) → плагины.
- Чекпоинты: `GET /auth/get-session` возвращает `{ session: null }` без ошибки; после плагинов — повторные миграции и новые таблицы; `/dashboard` без сессии редиректит на `/sign-in`.
- Плагины: `twoFactor({ issuer, otpOptions: { sendOTP } })`, `passkey({ rpID, rpName })`, `organization({ avatar: { enabled: true } })`, `magicLink({ sendMagicLink })`, `sso({ saml: { enabled: true } })`.
- `BETTER_AUTH_SECRET` — `openssl rand -base64 32`, `.env` в `.gitignore`; Node 18+.
- OAuth-callback'и требуют HTTPS (локально ngrok); валидировать redirect URL от open redirect; сессии по умолчанию 7 дней; в проде — Redis/масштабируемый store.
- Пароли хэширует сама библиотека (не писать свой хэш); email-верификация обязательна для парольного входа; индексы на `email`, `userId`.

## Zod-валидация

- Схемы на границах: HTTP-хендлеры, очереди, config-лоадеры; объекты strict и с явными ограничениями полей.
- Zod 4: опция `error` для сообщений; `z.coerce.*` для неопределённых входных типов; `preprocess` — только если без него никак.
- Бизнес-инварианты — в `refine`/`superRefine` рядом со схемой; discriminated union с стабильным ключом-дискриминатором.
- Экспортировать и схему, и типы `z.input`/`z.output` (когда coercion/transform меняют рантайм-форму).
- `safeParse` для восстановимых сценариев, `parse` для fail-fast; ветвление по `result.success`; общие микро-схемы (`id`, `email`, `slug`).
- React Hook Form — `zodResolver`; внешние payload'ы всегда недоверенные.

## shadcn/ui

- Компоненты копируются в проект (`npx shadcn@latest add <component>`), это не npm-пакет: править файлы можно и нужно напрямую; версионирования зависимостей нет.
- База — Radix UI (`@radix-ui/*` обязательны), доступность (ARIA, keyboard) из коробки; стилизация — Tailwind + CSS-переменные; тёмная тема через `next-themes` и переменные.
- Интерактивным компонентам нужен `"use client"`; алиас `@` в `tsconfig.json`.
- Формы: `Form` + `FormField` + `FormItem` + `FormLabel` + `FormMessage` только вместе + Zod-схема; `<Toaster />` один раз в root layout.
- Графики — обёртка Recharts (`ChartContainer`) с токенами темы.
- Безопасность реестра: ставить компоненты только из доверенных реестров, сгенерированный код просматривать до продакшена.

## Tailwind: дизайн-система (уровень системы)

- Токены только в `globals.css` — единственный источник правды; в компонентах не хардкодить цвета.
- Именование семантическое: `--primary`, `--destructive`, а не `--blue-500`; к каждому фоновому токену — парный `-foreground`.
- Цвета в `oklch` (перцептивная равномерность), но проверять поддержку браузеров; для кастомных палитр — полная шкала 50–950.
- Для каждого токена обязательны значения в dark-режиме, иначе визуальные регрессии.
- `@theme inline` — мост CSS-переменных к утилитам; `@theme` — прямое определение токенов (Tailwind 4.1+; в v3 — `theme.extend` в `tailwind.config.js`).
- Обёртки над shadcn/ui тонкие: только ограничения дизайн-системы, без дублирования логики.
- Мульти-темы — через `[data-theme]`, а не переопределение `:root`; все DS-компоненты экспортировать из одного `index.ts`; избегать глубоких цепочек `var()`.

## Монорепо: Turborepo

- Задачи в `turbo.json`: `dependsOn`, `outputs`, `inputs`, `env`, `cache`, `persistent`, `outputLogs`.
- Зависимости: `^build` — сначала зависимости (топологический порядок), `build` — та же задача в пакете, `package#task` — конкретный пакет.
- `outputs`: `.next/**` (Next.js), `dist/**` (NestJS), `env: ["NEXT_PUBLIC_*"]`; dev — `cache: false, persistent: true` (у persistent не может быть зависимых).
- Фильтры: `web`, `web...` (пакет + зависимости), `...web` (пакет + зависимые), `...web...`, `[HEAD^]` (изменённые с прошлого коммита), `./apps/*`.
- Проверка графа до CI: dry-run; кэш-промахи искать через `globalDependencies`/`inputs`; typecheck — параллельно через transit-ноды (`dependsOn: ["^typecheck"]`), иначе кэш скрывает ошибки типов.
- В CI — `--filter`/affected, проверка cache hit; remote cache (Vercel) для команды.
- Требования: Node 18+, поле `packageManager` в корневом `package.json`, outputs обязательны для кэширования; per-package `turbo.json` для тонкой настройки.

## Монорепо: Nx

- `nx affected -t lint test build` в CI; `nx run-many -t build`, `--projects=*-app`; `nx run my-app:build`; `nx graph` для графа и циклических зависимостей.
- Генераторы: `nx g @nx/react:app|lib|component`, `@nx/js:lib`, `@nx/nest:app`, `@nx/react:remote --host=`, `@nx/react:host`; проверка — `nx show projects`.
- `project.json`: targets, `dependsOn: [{ projects, target }]`; теги `type:app|lib`, `scope:frontend|backend|shared`, `platform:web`.
- Библиотеки организовывать по доменам/бизнес-возможностям, не по техническим слоям; границы и запрет циклов — `workspaceLayout`/boundaries в `nx.json`.
- `namedInputs` исключают тесты из production-кэша; при ложных ребилдах — явные зависимости или `namedInputs`.
- Module Federation: webpack 5+, host/remote, независимый деплой микрофронтендов.
- Nx 17+: Node 18.10+; 50+ проектов — distributed task execution; `cacheDirectory` настраивать (дефолт `~/.nx/cache` растёт); генераторы предпочтительнее ручного создания файлов; workspace-генераторы держать в `tools/`.

## AWS CDK

- Конструкты: L1 (`Cfn*`) — прямой CloudFormation, L2 — разумные дефолты (рекомендуется), L3 (Patterns) — многоресурсные архитектуры.
- Один концерн на стек (network/compute/storage/monitoring); `env` с account и region явно; `removalPolicy: RETAIN` для stateful (RDS, DynamoDB, S3 с данными) в проде.
- Права — через `.grant*()`-хелперы, а не рукописный IAM.
- Цикл: `cdk synth` → infra-тесты (assertions: IAM scope, stateful-ресурсы, outputs) → `cdk diff` (расширение IAM, replacement, экспорты, удаления) → `cdk deploy`.
- `cdk bootstrap` — один раз на account/region; `cdk synth` ≠ деплой; лимит 500 ресурсов на стек; кросс-стек-экспорты удалять с учётом порядка; ассеты (Lambda, Docker) уходят в bootstrap-бакет.

## AWS Lambda с TypeScript

- Выбор: NestJS (`@codegenie/serverless-express`) — DI и модули, холодный старт < 500 мс, бандл 100KB+; raw TS — < 100 мс, < 50KB, для простых хендлеров.
- Холодный старт: ленивые импорты, tree-shaking, esbuild/terser, кэширование инициализированных сервисов и подключений между вызовами (вне хендлера).
- Типы событий — `@types/aws-lambda`; таймауты — `context.getRemainingTimeInMillis()`.
- Память: старт 512MB (NestJS) / 256MB (raw TS); таймаут: 10–30 с (NestJS), 3–10 с (raw).
- Лимиты: пакет 250MB распакованный / 50MB zip; память 128MB–10GB; таймаут 15 мин; 1000 конкурентных вызовов; env 4KB; нативные модули — под Amazon Linux.
- Деплой: Serverless Framework или AWS SAM; до деплоя — `npm test`, `npm run build`, бандл < 50MB, `serverless invoke local` / `sam local invoke`; после — `aws lambda invoke`, curl эндпоинта, CloudWatch-логи, замер cold start.
- Безопасность: никаких захардкоженных кредов (IAM-роль + env); данные событий (тело API Gateway, S3-объекты, SQS-сообщения) — недоверенные: валидировать и санитизировать; least privilege; CloudTrail; не логировать секреты.

## DynamoDB-Toolbox v2

- Сначала access patterns, затем ключи; single-table: одна таблица, много сущностей со строгими схемами.
- Схемы: `item`, `string`, `number`, `list`, `set`, `map`, `record` + модификаторы `.key()`, `.required()`, `.default()`, `.transform()`, `.link()`.
- Все операции — через `.build()` (`GetItem`, `PutItem`, `UpdateItem`, `DeleteItem`), без ручной сборки команд; AWS SDK v3 `DocumentClient`.
- Ключи предсказуемые и композитные: `TENANT#`, `USER#`, `ORDER#`; единый источник композиции ключа (`computeKey`); GSI-ключи кодируют access path, а не фильтрация в памяти.
- `.options({ consistent: true })` — только где нужно read-after-write; запросы вместо scan в request-пути (scan — только с границей); conditional expressions для идемпотентности и оптимистической блокировки.
- Batch — для пропускной способности, transactions — для атомарности (медленнее, лимиты); проверять лимиты до выполнения; эволюция схемы — optional-поля и defaults; hot-партиции — scoping/sharding; audit — append-only таймлайны.

## TypeScript-документация

- TypeDoc (`npx typedoc`) для API-документации, Compodoc — Angular; в CI — `docs:generate` + `docs:validate` (ESLint JSDoc).
- JSDoc-теги: `@param`, `@returns`, `@throws`, `@example`, `@remarks`, `@see`, `@deprecated` (с миграцией); доменные — `@security`, `@performance`.
- Документировать публичный API: классы, методы, интерфейсы; примеры запускаемые; приватное — `@private` или вне вывода; generic-ограничения описывать.
- ADR: `Status` / `Context` / `Decision` / `Consequences`.
- В документации нет секретов и кредов; `@see`-ссылки валидны.

## Security review (TypeScript/Node)

- Scope: auth/authz, обработка данных, API-эндпоинты, конфиги; `grep` по `eval`, `exec`, `innerHTML`, `password`, JWT; минимум 3 чувствительных модуля до начала.
- AuthN/AuthZ: алгоритм и срок JWT, refresh-токены, OAuth2/OIDC, сессии, bcrypt/argon2, MFA; grep'ом подтвердить guard/middleware на всех роутах.
- Инъекции: только параметризованные запросы, никакой конкатенации пользовательского ввода; `exec`/`spawn` — с валидацией; шаблоны, LDAP.
- Валидация: Zod/Joi/class-validator на всех публичных эндпоинтах; полнота схемы, лимиты длины, форматы, пути обхода валидации.
- XSS: `dangerouslySetInnerHTML` только с DOMPurify; CSP-заголовки; санитизация пользовательского контента; `helmet` глобально; CORS — только известные origin'ы.
- Секреты: `grep -r "password\|secret\|api.*key\|token" --include="*.ts"`; env/secret manager; `npm audit` в CI; rate limiting на публичных эндпоинтах.
- Пароли: только bcrypt/argon2 (не MD5/SHA); cookie `HttpOnly`, `Secure`, `SameSite=Strict`; least privilege для БД, ключей, IAM; логировать события безопасности без чувствительных данных.
- Отчёт: Security Posture → Critical → High (30 дней) → Medium (90) → Low → Positive → Remediation Roadmap; при Critical/High — повторный скан связанных модулей.
- Секреты не печатать и не логировать — только локацию; находки проверять на реальную эксплуатируемость; это не замена пентесту.

## Чеклист

- NestJS: feature-модули, конструкторный DI, `ValidationPipe` глобально, DTO, domain-ошибки, guard'ы вместо inline-проверок, БД только из сервиса/репозитория?
- Next.js: `'use client'` в листьях, данные в Server Components, `Promise.all`, осознанный кэш и ревалидация, `auth()` + проверка в каждом Server Action, `loading`/`error` на сегмент?
- Данные: Drizzle-типы `$inferInsert`/`$inferSelect`, FK стрелками, транзакции короткие, миграции `generate`+`migrate`?
- Auth: секрет из env, HTTPS, `httpOnly`-cookie, валидация redirect, миграции после плагинов?
- Валидация: Zod на каждой границе, `safeParse`, `z.input`/`z.output`, `refine` для инвариантов?
- UI: токены только в `globals.css`, семантические имена + `-foreground`, dark для всех токенов, shadcn-обёртки тонкие?
- Монорепо: `^build`, outputs/env заданы, affected в CI, typecheck без кэш-ловушек, границы и теги?
- AWS: `cdk diff` перед deploy, `RETAIN` для stateful, L2-конструкты, валидация данных событий Lambda, ключи DynamoDB из access patterns?
- Документация и security: JSDoc на публичном API, ADR, параметризованные запросы, `helmet`, `npm audit`, без секретов в коде?
