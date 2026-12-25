# Backend/инфра: паттерны из LibreUIUX

Источник: Ormus-Solutions/LibreUIUX-Claude-Code.

Сверка (не дублируется): `backend-api.md`, `rest-api-conventions.md`, `solid-principles.md`,
`backend-python-patterns.md`, `backend-postgres.md`, `backend-migrations.md`, `testing.md`,
`production-readiness.md`, `container-hardening.md`, `backend-security.md`. Ниже — только то,
что апстрим добавляет сверх них; повторный текст не копируется.

## 1. API-контракт

- Ресурсы — существительные (`users`, `orders`), действия — HTTP-методы; иерархия URL последовательна (`/api/users/{id}/orders`), глаголов в путях нет.
- Семантика: `GET` safe + idempotent, `POST` создание, `PUT` полная замена (idempotent), `PATCH` частичное изменение, `DELETE` удаление (idempotent).
- Пагинация: `page` (`ge=1`) + `page_size` (`1..100`, дефолт 20), ответ `{items, total, page, page_size, pages}` с `has_next`/`has_prev`; `pages = ceil(total/page_size)`.
- Фильтры/поиск — отдельные query-параметры (`status`, `created_after`, `search`), границы валидируются в схеме запроса, а не в теле хендлера.
- Версионирование: URL (`/api/v1/users`) по умолчанию; заголовок (`Accept: application/vnd.api+json; version=1`) и query (`?version=1`) — только под существующих клиентов; не смешивать схемы в одном сервисе.
- GraphQL: schema-first, типы = домен; `Query`/`Mutation`/`Subscription`, один эндпоинт, типизированная схема, introspection. N+1 — обязанность резолверов: `DataLoader` с батчингом на запрос, а не запрос на каждый узел.
- HATEOAS (ссылки `_links`) — опционально, для discovery; не обязательный слой.
- Форма ответа не повторяет схему БД (иначе миграции = ломающие изменения для клиентов).
- Rate limit, единый формат ошибок и документация — части контракта: их отсутствие апстрим называет типовой причиной уязвимости и «нелюбимых» API.

## 2. Ошибки и статусы

- Конверт ошибки: `{error, message, details, timestamp, path}`; `details` структурный (поле, сообщение, значение), не строка.
- Сетка: 200/201/204 успех, 400 запрос, 401 нет идентичности, 403 нет прав, 404 нет ресурса, 409 конфликт, 422 валидация, 500 сбой.
- Шесть правил: fail fast (валидация входа); сохранять контекст (stack trace, метаданные, timestamp); сообщение объясняет «что и как исправить»; логировать ошибки, но не ожидаемые отказы; обрабатывать там, где возможна реакция; освобождать ресурсы (context manager, `try-finally`, `defer`).
- Не глотать: либо лог, либо re-raise; пустой `except` и `except Exception` как основной обработчик скрывают баги. Не «лог + re-raise» — это двойной лог.
- Не коды возврата, а исключения или `Result`; типизированные ошибки (`ValidationError`, `NotFoundError`, `ExternalServiceError`).
- Обёртка внешнего сбоя: `raise ExternalServiceError(...) from e` — причина сохранена, наружу приложенческий тип, детали (`service`, `order_id`, `amount`) в `details`.
- В async: непойманные исключения task'ов собирать явно — «ignoring async errors» в списке смэллов апстрима.

## 3. Аутентификация и авторизация

- AuthN (кто: пароль, OAuth, биометрия) и AuthZ (что можно: RBAC, владение ресурсом, политика) — разные слои и проверки, не один middleware.
- Три стратегии: сессии (состояние на сервере, id в cookie), JWT (stateless, claims, горизонтальное масштабирование), OAuth2/OIDC (делегирование, соцлогин, SSO).
- JWT: access `15m`, refresh `7d`, разные секреты; claims `userId`, `email`, `role`, `iat`, `exp`.
- Пароли — только bcrypt/argon2. Cookie: `httpOnly`, `secure`, `sameSite`; JWT в `localStorage` — запрещённое решение (XSS).
- Токены истекают; права проверяются на сервере; клиентские проверки не считаются.
- Rate limit на auth-эндпоинты; сброс пароля — токен с TTL; CSRF-защита для session-based.
- Логировать события безопасности, ротировать секреты, MFA где возможно; текст ошибки не раскрывает существование пользователя.

## 4. Async Python

- Примитивы: event loop, корутины, `Task` (планирование), `Future` (результат), async context managers (`async with`), async iterators (`async for`).
- Параллельный I/O — `asyncio.gather`; таймауты/отмена — `asyncio.timeout`/`wait_for`; не оставлять ожидание без предела.
- Конкурентность — `Semaphore` (в т.ч. rate limiting), очередь — `asyncio.Queue` (producer-consumer), синхронизация — `Lock`.
- Блокирующий вызов в loop запрещён: sync I/O и CPU-bound — в `run_in_executor` (`ThreadPoolExecutor`/процесс-пул).
- Пулы: `aiohttp.TCPConnector(limit=100, limit_per_host=10)`; батчи — `gather` по срезам (`batch_size=10`), а не миллион задач разом.
- Антипаттерны: забытый `await` (корутина вместо результата), блокировка loop, отсутствие обработки `CancelledError`, смешивание sync- и async-клиентов в одной транзакции.
- Тесты async — async-фикстуры/`pytest-asyncio`.

## 5. FastAPI-шаблон

- Структура: `app/api/v1/endpoints/*` + `api/v1/router.py`, `api/dependencies.py`, `core/{config,security,database}.py`, `models/` (ORM), `schemas/` (Pydantic), `services/` (логика), `repositories/` (данные), `main.py`.
- Направление зависимостей: endpoint → service → repository; Pydantic-схемы наружу, ORM-модели не покидают repository.
- `Depends` для сессии БД, текущего пользователя, сервиса, конфигурации.
- `response_model` на эндпоинтах, `Query(..., ge=, le=)` для границ пагинации, валидация — Pydantic-схемами; ошибки — обработчиками исключений, а не `return {"error": ...}`.
- Async-драйвер и async-сессии БД; sync-драйвер в async-хендлере блокирует loop.

## 6. Пакеты, uv, окружения

- `uv` (Rust): резолвер + установщик + venv + Python-версии + workspaces. Команды: `uv init`, `uv add`, `uv remove`, `uv lock`, `uv run`, `uv sync`, `uv python install`.
- `uv.lock` коммитится; CI — `uv sync --frozen` (воспроизводимость), локально — `uv sync --all-extras --dev`.
- Версия Python — в `.python-version`, CI ставит её `uv python install`; `uv run` вместо ручной активации venv; глобальный кэш не отключать в Docker-слоях без причины.
- Упаковка: `pyproject.toml` + build backend (`hatchling`/`setuptools`/`uv_build`), src-layout (`src/<pkg>/`), namespace-пакеты для нескольких дистрибутивов.
- Semver для версий, entry points для CLI, данные пакета через `package-data`/`include`, публикация в PyPI из CI по тегу. `requirements.txt` — экспорт совместимости, не истина.

## 7. Python: производительность

- Сначала профиль, потом правка: `cProfile` (CPU), `line_profiler` (по строкам), `memory_profiler` (память), `py-spy` (живой прод без рестарта).
- Оптимизировать горячий путь; бенчмарк до/после (`pytest-benchmark`, свой замер через `perf_counter`); «сначала ясность, потом оптимизация».
- Данные: list comprehension вместо цикла с `append`; генераторы для больших наборов; `dict`/`set` вместо линейного поиска по списку.
- Строки — `"".join(...)`, не `+=` в цикле; locals в горячих циклах; инварианты из цикла наружу; меньше вызовов в цикле.
- `lru_cache` для дорогих чистых вычислений, `__slots__` для памяти, `weakref` для кэшей, которые не должны удерживать объекты.
- I/O-bound → async; CPU-bound → `multiprocessing`; численные задачи → NumPy.
- БД: батчевые вставки/чтения вместо запроса на строку (см. §12).
- Чек-лист: профилирование, структуры данных, кэш, запросы, генераторы, multiprocessing/ async по типу нагрузки, утечки памяти, замер до/после.

## 8. Python: тесты

- AAA, один ассерт на тест по возможности, имя теста = поведение, тесты независимы и изолированы; unit быстрые и без сети/БД, интеграционные — на границах, E2E экономно.
- Фикстуры для setup/teardown, общие — в `conftest.py`, `yield`-фикстуры для ресурсов.
- Мок только внешних зависимостей (сеть, платежи, время); `monkeypatch` для env и атрибутов модулей; `tmp_path` для файлов; `unittest.mock` точечно.
- `parametrize` для матриц входов, property-based (`hypothesis`) для инвариантов.
- Async — `pytest.mark.asyncio`; тесты БД — транзакционный rollback на тест.
- Маркеры (`slow`, `integration`) для разделения прогонов; покрытие мерить, но качество важнее процента; всё в CI на каждом коммите.

## 9. Node.js backend

- TypeScript по умолчанию; кастомные классы ошибок + единый error handler; валидация входа Zod/Joi на границе.
- Конфиг — env (12-factor), секреты не в коде, CORS не `*` в проде.
- Структурные логи (Pino/Winston), graceful shutdown (HTTP, БД, очереди), health-checks, rate limiting, пулы соединений, сжатие, APM.
- Порядок middleware: logger → cors → body → auth → routes → error handler; асинхронные ошибки уходят в `next(err)`, не теряются.
- DI (фабрики/контейнер) для тестируемости; Express — middleware-конвейер, Fastify — схемы и производительность; GraphQL — отдельный слой схемы.

## 10. TypeScript: продвинутые типы

- `unknown` вместо `any`; `interface` для форм объектов, `type` для union/пересечений; выводить, а не аннотировать избыточно.
- Инструментарий: генерарики, conditional (`T extends U ? X : Y`), mapped (`{[K in keyof T]: ...}`), template literal (`\`${Prefix}-${Id}\``), `infer` в `extends`.
- Utility-типы (`Partial`, `Pick`, `Omit`, `Record`, `ReturnType`, `Awaited`) + свои helper-типы отдельной библиотекой.
- `as const` сохраняет литеральные типы (таблицы роутов, конфиги); discriminated union (`type: "ok" | "err"`) + исчерпывающий `switch` с `never`.
- `readonly` на границах; `satisfies` для проверки формы без потери вывода; type guards вместо `as`; type-тесты (`expectTypeOf`/`tsd`); `strict` и остальные флаги включены.
- Антипаттерны: `any` как решение, игнор strictNullChecks, чрезмерно сложные типы (тормозят компиляцию), циклические ссылки, необработанные `null`/пустые массивы.

## 11. Postgres: схема

- PK справочных таблиц — `BIGINT GENERATED ALWAYS AS IDENTITY`; `UUID` только для глобальной уникальности/непрозрачности (`uuidv7()` на PG18+, иначе `gen_random_uuid()`); у time-series/логов PK может отсутствовать. `serial` запрещён.
- Нормализация до 3NF по умолчанию, денормализация — по измеренной причине; `NOT NULL` везде, где требует семантика; `DEFAULT` для частых значений.
- Типы: `TIMESTAMPTZ` (никогда `TIMESTAMP`/`TIMETZ`, без указания точности), `TEXT` (никогда `CHAR(n)`/`VARCHAR(n)`; лимит — `CHECK (LENGTH(col) <= n)`), `NUMERIC` для денег (никогда `money`/float), `BIGINT` для целых, `DOUBLE PRECISION` для вещественных, `BOOLEAN NOT NULL`, `JSONB` вместо `JSON` (кроме сохранения порядка).
- Enum — только малые стабильные множества; изменяемые бизнес-статусы — `TEXT` + `CHECK` или lookup-таблица.
- Специальные типы: массивы + GIN (`@>`, `<@`, `&&`); range-типы (`tstzrange`) + GiST; `INET`/`CIDR`/`MACADDR`; `TSVECTOR` + GIN с явным языком (`to_tsvector('english', col)`, одноаргументные версии запрещены); домены для переиспользуемых проверок; `vector` (pgvector).
- Гочи: идентификаторы без кавычек → нижний регистр (значит `snake_case`); `UNIQUE` допускает много NULL (нужен `NULLS NOT DISTINCT`, PG15+); FK не индексируется автоматически; переполнение длины/точности падает, а не обрезается; разрывы identity — норма; heap без кластерного PK; MVCC оставляет мёртвые кортежи (vacuum).
- Ограничения: `CHECK` пропускает NULL (трёхзначная логика) — сочетать с `NOT NULL`; `EXCLUDE USING gist (room_id WITH =, period WITH &&)` против пересечений; FK с `ON DELETE/UPDATE` и индексом на ссылающемся столбце; `DEFERRABLE INITIALLY DEFERRED` для циклических ссылок.
- Индексы: B-tree по умолчанию; композит — порядок колонок решает (левосторонний префикс), частые/селективные фильтры первыми; covering (`INCLUDE`) для index-only scan; partial для горячих подмножеств; expression точно совпадает с выражением в `WHERE`; GIN — JSONB/массивы/FTS; GiST — ranges/геометрия; BRIN — большие упорядоченные по времени.
- Партиционирование: RANGE/LIST/HASH, только при >100M строк и фильтрации по ключу; PK/UNIQUE включают ключ партиционирования; глобальных UNIQUE и FK из партиционированных нет. Table inheritance не использовать.
- UPDATE-тяжёлые таблицы: hot/cold-колонки в разных таблицах, `fillfactor=90`, не обновлять индексируемые столбцы, партиционировать по паттерну обновления.
- Вставка: минимум индексов, `COPY`/многострочный `INSERT`, `UNLOGGED` для пересоздаваемых стадий, снятие индексов на bulk-load, естественный ключ (`timestamp, device_id`).
- Upsert: `ON CONFLICT (col1, col2)` требует точного UNIQUE-индекса (partial не подходит), `EXCLUDED.col` для новых значений, `DO NOTHING` дешевле `DO UPDATE`.
- Безопасная эволюция: DDL транзакционен; `CREATE INDEX CONCURRENTLY` вне транзакции; volatile-дефолты (`now()`, `gen_random_uuid()`) переписывают таблицу; снимать constraint до drop column; `CREATE OR REPLACE` с другим набором аргументов создаёт перегрузку.
- RLS: `ENABLE ROW LEVEL SECURITY` + `CREATE POLICY ... USING (user_id = current_user_id())`.
- JSONB: GIN по умолчанию; `jsonb_path_ops` дешевле, но теряет `?`/`?|`/`?&`; частый скалярный доступ — generated column + B-tree; тип столбца ограничивать `CHECK (jsonb_typeof(config) = 'object')`.

## 12. SQL-оптимизация и миграции

- Индексов — сколько нужно запросам, не больше; каждый замедляет запись; следить за неиспользуемыми.
- План — источник истины: `EXPLAIN`/`EXPLAIN ANALYZE` до и после; slow query log как регулярный источник кандидатов.
- Статистика: `ANALYZE` после изменения данных; `VACUUM ANALYZE` по расписанию, `VACUUM FULL` — с блокировкой; `REINDEX` после массовых изменений/раздутия.
- Соединения переиспользовать (пулинг), горячие чтения кэшировать на уровне приложения.
- Ловушки плановера: неявное приведение типов, `OR` в `WHERE`, `LIKE '%abc'`, функция над колонкой без functional-индекса.
- Миграции: только вперёд по умолчанию, транзакционно там, где БД позволяет; destructive — expand/contract (сначала добавить, потом удалить), чтобы откат кода не требовал отката схемы; долгие операции (индексы, backfill) — вне релизной блокировки.

## 13. E2E-тесты и стратегия

- Селекторы: `data-testid`/`data-cy` или role/label (`getByRole`, `getByLabel`); CSS-классы и `nth-child` запрещены как привязка к реализации.
- Тестировать поведение пользователя (клик, ввод, видимость), а не внутренности; Page Object для инкапсуляции страницы.
- Каждый тест самостоятелен: создаёт и удаляет свои данные; независимость важнее переиспользования состояния.
- Ждать события, а не фиксированные таймауты (главный источник флейков); параллелить прогон; внешние API мокать.
- E2E — критические пути, не полное покрытие; остальное — unit/integration.

## 14. Git

- `--force-with-lease` вместо `--force`; перед рискованным rebase — `git branch backup-<...>`, при провале — `git reset --hard backup`.
- Rebase только локальных коммитов; перед push прогнать тесты; коммиты атомарные (одна логическая правка) с осмысленным сообщением; reflog — 90 дней страховки.
- `git bisect` — только на чистом дереве (commit/stash сначала); worktrees убирать за собой.
- Debug: сначала воспроизвести (стабильно/иногда/при каких условиях), затем минимальное репро, затем фикс; читать сообщение ошибки; проверять последние изменения; чинить причину, а не симптом.

## 15. CI/CD

- Пайплайн: lint → unit → build → интеграционные → скан безопасности → staging → smoke → approval → prod → verify → (auto)rollback. Быстрые стадии первыми, независимые параллельно, зависимости и артефакты кэшировать, окружения согласованы.
- GitHub Actions: версии экшенов фиксировать (`@v4`, не `@latest`); `permissions:` сузить; matrix для версий; reusable workflows; environments/approval для прода; self-hosted раннеры для чувствительного; статус-чеки на PR.
- GitLab CI: конкретные теги образов (`node:20`), `stages` + `artifacts`/`cache`, `environment:` для трекинга, `when: manual` на прод, MR-пайплайны, dynamic child pipelines, security scanning шаблоны.
- Стратегии: rolling (шаги + проверка готовности), blue-green (переключение трафика, мгновенный откат), canary (доля трафика + метрики), feature flags (выключение без деплоя).
- Гейты: manual approval, time-based (окно деплоя), multi-approver; аудит кто/когда.
- Откат: автоматический по health-check/метрикам; ручной — `kubectl rollout undo [--to-revision=N]` + `rollout history`.
- Метрики пайплайна: lead time, deploy frequency, failure rate, MTTR; аномалии после выката → откат.

## 16. Kubernetes, Helm, Terraform, GitOps

- Манифесты: `requests`+`limits`, liveness/readiness probes, конкретный тег образа (не `latest`), `securityContext` (non-root, drop capabilities), ConfigMap/Secret вместо конфига в образе, единые labels/annotations, `kubectl apply --dry-run=server` и валидация до применения, всё в Git.
- Security: Pod Security Standards на уровне namespace (privileged/baseline/restricted), default-deny NetworkPolicy + явные allow (включая DNS), least-privilege RBAC, admission control (OPA Gatekeeper/Kyverno), read-only root FS, resource quotas/limit ranges, audit logging, скан образов.
- Helm: `Chart.yaml` + `values.yaml` с комментариями ко всем values, helpers в `_helpers.tpl` (names/labels), `condition` для опциональных ресурсов, запиненные зависимости, `NOTES.txt`, `helm lint`/`template` перед пакетом, semver для chart и app.
- Terraform: модуль = `main.tf`/`variables.tf`/`outputs.tf`/`versions.tf` + `examples/`; описания и `validation` у переменных; провайдеры запинены; `locals` для вычислений; `count`/`for_each` для условных ресурсов; outputs для композиции; единые теги; Terratest; semver для модулей.
- GitOps (OpenGitOps): declarative, versioned & immutable (желаемое в Git), pulled automatically, continuously reconciled. ArgoCD (Application, App-of-Apps) или Flux (`GitRepository` + `Kustomization`); auto-sync с self-heal; progressive delivery — Argo Rollouts canary/blue-green; секреты — External Secrets Operator / Sealed Secrets.

## 17. Observability

- Prometheus: `scrape_interval` 15–60s; имя `prefix_name_unit`; recording rules для тяжёлых выражений; retention по ёмкости; relabeling для чистки меток; HA (две реплики); Thanos/Cortex для долгого хранения; мониторить сам Prometheus.
- Grafana: иерархия (сверху — что сломано, ниже — детали), RED для сервисов (Rate/Errors/Duration), USE для ресурсов (Utilization/Saturation/Errors); переменные для фильтрации; единицы и пороги у панелей; ряды для группировки; дефолт ~6h; dashboards-as-code.
- Трейсинг: trace = span'ы с общим trace id; инструментация OpenTelemetry (Python/Node/Go), экспорт в Jaeger/Tempo; контекст пробрасывать заголовками (`traceparent`) во всех исходящих вызовах, включая фоновые задачи.
- Сэмплирование: probabilistic (фиксированный %), rate-limiting (потолок span/с), adaptive (по нагрузке) — иначе объём и стоимость растут линейно трафику.
- SLI/SLO/SLA: SLI — измеряемая величина (availability = доля не-5xx; latency = доля быстрее порога; durability), SLO — цель с окном (например 99.9% за 28 дней), SLA — внешнее обязательство. Error budget = 1 − SLO; исчерпан → заморозка фич; политика бюджета описана заранее.
- Алерты — multi-window burn rate: короткое и длинное окно одновременно (1h и 5m с порогом 14.4; 6h и 30m с порогом 6) — меньше ложных срабатываний, чем по одному окну.
- SLO не 100%: учитывать ожидания пользователя, бизнес-требования, стоимость надёжности; пересматривать еженедельно/ежемесячно/ежеквартально.

## 18. Секреты, SAST, shell

- Секреты — в Vault / AWS Secrets Manager / Azure Key Vault / GCP Secret Manager или через External Secrets Operator для k8s; в репозитории — никогда.
- Разные секреты на среду; ротация по расписанию и при подозрении на утечку; least privilege; аудит доступа; маскирование в логах; шифрование at rest; короткоживущие токены (OIDC-федерация вместо долгих ключей).
- Secret scanning (GitGuardian/TruffleHog) в CI и pre-commit; при утечке — ротация, а не удаление коммита.
- SAST: Semgrep/SonarQube/CodeQL в CI и pre-commit. Старт с baseline, блокировать только critical, false positives — через документированный allow-list, исключать тесты и генераты, инкрементальный скан на больших репо.
- ShellCheck: `.shellcheckrc` с `shell=bash`; `--enable=all` с осознанными исключениями; подавление только с объяснением рядом; целевой shell указывать, иначе bash анализируется как sh.
- Частые нарушения: SC2086 (незакавыченная переменная), SC2181 (проверка `$?` вместо условия), SC2015 (`A && B || C`), SC2016 (переменные в одинарных кавычках).
- Defensive bash: `set -euo pipefail`, `IFS=$'\n\t'`, `trap` на cleanup/ERR/EXIT, кавычки вокруг всех раскрытий, `[[ ]]` вместо `[ ]`, проверки аргументов и зависимостей в начале; тесты — bats (`setup`/`teardown`, `run`, TAP-вывод).

## 19. Monorepo, microservices, оркестрация, Temporal

- Monorepo: единые версии зависимостей и общие конфиги (eslint/ts/prettier) в корне; граф ацикличен; явные `inputs`/`outputs` кэша (Turborepo/Nx) — иначе кэш врёт; общие типы между фронтом и бэком; unit в пакетах, E2E в приложениях; README в каждом пакете; релизы через changesets.
- Антипаттерны монорепо: циклы, фантомные зависимости (используются, но не объявлены), over-sharing и under-sharing, отсутствие инструментария (сборка деградирует).
- Microservices: границы по бизнес-способностям; БД на сервис (никаких общих таблиц); контракты версионированы и обратно совместимы; async по умолчанию (события), sync — где нужен ответ; circuit breaker, distributed tracing, health-checks, service discovery.
- Антипаттерны: распределённый монолит, chatty-вызовы, синхронность «через всё», отсутствие компенсаций, преждевременный распил монолита, предположение о надёжности сети.
- Saga: локальные транзакции + компенсирующие действия на каждый шаг; оркестрация (координатор) vs хореография (события) — выбор осознанный.
- Temporal: **workflow = оркестрация и решения, activity = внешние взаимодействия** (API, БД, сеть). В workflow запрещены `datetime.now()` (нужен `workflow.now()`), threading и async-вызовы, прямые внешние вызовы, любая недетерминированная логика.
- Состояние workflow восстанавливается из истории; изменения — версионирование (`workflow.patched`, детерминированные ветки), а не правка старых путей.
- Activity: идемпотентность обязательна (ретраи), таймауты обязательны, классификация ошибок (валидационные не ретраить), heartbeat для долгих операций, payload ≤ 2MB на аргумент. Паттерны: saga с компенсациями, entity workflow (actor), fan-out/fan-in, async callback; retry policy с backoff и лимитами.
- Тесты Temporal: большинство — интеграционные с pytest и time-skipping (месячный workflow за секунды); unit — workflow с `ActivityEnvironment`, activity изолированно; replay-тесты всех версий workflow перед деплоем; покрытие workflow/activity ≥ 80%.

## 20. Stripe и стоимость облака

- Stripe: три потока — одноразовая оплата (hosted Checkout), PaymentIntent (свой UI, SCA/3DS), подписки (Subscription + customer portal); Customer привязан к записи в БД через `metadata`.
- Webhooks — источник истины, а не клиентское подтверждение: проверять подпись (`stripe.Webhook.construct_event` или HMAC SHA-256 + `hmac.compare_digest`), обрабатывать идемпотентно по `event.id` (журнал обработанных), отвечать 2xx быстро, ошибки логировать и позволять Stripe ретраить.
- Сырые данные карты на своём сервере не принимать (PCI); refunds — через API с идемпотентным ключом; тест-режим (test keys, test clocks для подписок) до прода; мониторинг доли успешных платежей и ошибок.
- Cost optimization — четыре рычага: visibility (теги, бюджеты, anomaly detection), right-sizing, pricing models (reserved/savings plans/spot, committed use, preemptible), архитектура (serverless-first для пиков, right-sized БД, lifecycle-политики S3).
- Тегирование обязательно (env/team/service/cost-center); бюджеты и алерты на аномалии; регулярный обзор неиспользуемых ресурсов и idle-мощностей.

## 21. LLM-слой

- Prompt engineering: few-shot, chain-of-thought для многошаговых задач, шаблоны с переменными (не склейка строк), иерархия system → developer → user → данные, отдельная секция для недоверенного контента.
- Progressive disclosure: в промпт попадает только нужное для шага; ошибки — с инструкцией восстановления (что не так и как исправить), а не только текст ошибки.
- Токены/латентность: сжатие контекста, кэш префиксов, без дублирования правил; меньше выходных токенов, стриминг, батчинг.
- RAG: чанкинг (recursive character / token / semantic / markdown-header) под структуру документа + перекрытие; embeddings + векторная БД (Pinecone/Weaviate/pgvector/Chroma); retrieval — гибрид (BM25 + вектор), multi-query, context compression, parent-document retriever, метадата-фильтры, MMR для разнообразия, cross-encoder rerank.
- В ответе RAG — цитаты на источники; без контекста — отказ, а не догадка; контекст ограничивать бюджетом, а не «сколько влезло».
- Оценка: автоматические метрики (BLEU/ROUGE/BERTScore — сходство, не истина), LLM-as-judge (single output по рубрике, pairwise), человеческая разметка с гайдлайнами и inter-rater agreement, A/B со статистикой, regression-набор на каждый релиз промпта, бенчмарки с фиксированными версиями моделей.
- Промпт — такой же релиз, как код: версия, датасет, метрики, порог, откат.
- LangChain: chains (последовательности), agents (LLM выбирает инструменты), memory (buffer/window/summary/vector — по задаче), loaders/splitters, callbacks для трейсинга и стоимости. Прод-чеклист: таймауты, ретраи, учёт токенов, трейсинг, кэш, стриминг, обработка ошибок парсинга вывода.

## Где искать в апстриме

- `backend-development/skills/{api-design-principles,architecture-patterns,microservices-patterns,workflow-orchestration-patterns,temporal-python-testing}`
- `developer-essentials/skills/{auth-implementation-patterns,error-handling-patterns,e2e-testing-patterns,git-advanced-workflows,monorepo-management,sql-optimization-patterns,debugging-strategies,code-review-excellence}`
- `python-development/skills/{async-python-patterns,uv-package-manager,python-packaging,python-performance-optimization,python-testing-patterns}`
- `javascript-typescript/skills/{nodejs-backend-patterns,typescript-advanced-types,javascript-testing-patterns}`
- `database-design/skills/postgresql`, `api-scaffolding/skills/fastapi-templates`
- `cicd-automation/skills/{deployment-pipeline-design,github-actions-templates,gitlab-ci-patterns,secrets-management}`
- `kubernetes-operations/skills/{k8s-manifest-generator,k8s-security-policies,helm-chart-scaffolding,gitops-workflow}`
- `cloud-infrastructure/skills/{terraform-module-library,cost-optimization}`
- `observability-monitoring/skills/{prometheus-configuration,grafana-dashboards,distributed-tracing,slo-implementation}`
- `security-scanning/skills/sast-configuration`, `shell-scripting/skills/{shellcheck-configuration,bash-defensive-patterns,bats-testing-patterns}`
- `llm-application-dev/skills/{prompt-engineering-patterns,rag-implementation,llm-evaluation,langchain-architecture}`
- `payment-processing/skills/stripe-integration`
