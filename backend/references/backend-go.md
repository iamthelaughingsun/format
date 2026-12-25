# Backend: Go

Стек разделён на два профиля:

- `startup` — минимум зависимостей, быстрый запуск, простая эксплуатация;
- `job-market` — технологии, которые чаще встречаются в российских Go backend-вакансиях и дают практику для найма.

Это профили выбора, а не два обязательных шаблона. Конкретный проект может брать startup-профиль и добавлять отдельные job-market-компоненты по необходимости.

## Общая база

| Задача | Выбор | Оба профиля |
|---|---|---|
| Язык | Go | да |
| HTTP API | `github.com/gin-gonic/gin` | да, если нужен Gin |
| Контексты и отмена | стандартный `context` | да |
| HTTP-клиент | стандартный `net/http` | да |
| JSON | стандартный `encoding/json` + Gin binding | да |
| Логи | стандартный `log/slog` | да |
| Ошибки | стандартный `errors` | да |
| Тесты | `testing` + `net/http/httptest` | да |

## Профиль `startup`

Цель: выпустить продукт без инфраструктурного аванса.

### Базовый набор

- Go;
- Gin;
- PostgreSQL;
- `github.com/jackc/pgx/v5` и `pgxpool`;
- SQL вручную или `sqlc` только при заметном объёме запросов;
- миграции — один выбранный CLI/пакет после фиксации БД;
- Docker для локального запуска и доставки;
- `testing`/`httptest`;
- `log/slog`.

### Правила

- Не добавлять gRPC, Kafka, Redis и Kubernetes заранее.
- Внешний HTTP-вызов делать через `net/http` с timeout и request context.
- Для маленького CRUD не добавлять ORM и DI-контейнер.
- Redis появляется только при измеренной потребности в кэше, rate limit, lock или временном состоянии.
- gRPC появляется, когда действительно появляется второй сервис или контракт, которому REST недостаточен.
- Kafka появляется при реальной потребности в durable event streaming, а не просто потому, что проект «может вырасти».
- Kubernetes не является day-one требованием: начать с простого deploy shape, если SLA и команда это позволяют.

### Startup-профиль по умолчанию

```text
Gin + PostgreSQL + pgx/pgxpool + Docker + testing/httptest + slog
```

## Профиль `job-market`

Цель: практиковать стек, который регулярно встречается в российских вакансиях Go backend.

### API и сервисы

- Gin для REST API;
- `google.golang.org/grpc` для internal RPC;
- `google.golang.org/protobuf` и Protocol Buffers;
- REST и gRPC должны рассматриваться как разные контракты, а не как взаимозаменяемые названия.

### Данные и сообщения

- PostgreSQL;
- `github.com/jackc/pgx/v5`/`pgxpool`;
- `sqlc` для типобезопасного доступа к нетривиальному SQL;
- Redis;
- Apache Kafka;
- для Kafka-клиента сравнивать `segmentio/kafka-go`, IBM Sarama и `franz-go` на конкретном проекте, не объявлять один клиент универсальным.

### Runtime и эксплуатация

- Docker;
- Linux;
- Kubernetes;
- CI/CD;
- Prometheus/OpenTelemetry по задаче наблюдаемости.

### Job-market-профиль по умолчанию

```text
Gin + PostgreSQL/pgx + gRPC/protobuf + Kafka + Redis + Docker + Kubernetes
```

Этот профиль не означает, что каждый новый сервис должен использовать всё перечисленное. Он описывает учебный/карьерный охват технологий.

## Что не считать библиотекой

Вакансии часто смешивают в одном списке библиотеки и платформы. Разделяем:

- библиотеки: Gin, pgx, gRPC, protobuf, sqlc, Redis/Kafka Go-клиент;
- технологии: PostgreSQL, Apache Kafka, Redis;
- runtime/platform: Docker, Kubernetes, Linux, CI/CD;
- инженерные навыки: concurrency, networking, distributed systems, observability.

## Основание выбора

По текущей выборке российских вакансий `golang + postgresql`, `golang + grpc`, `golang + redis`, `golang + kafka`, `golang + docker` и `golang + kubernetes` повторяются заметно чаще, чем прямое требование Gin. Поэтому Gin остаётся нашим стандартом REST API, но job-market-профиль не должен сводиться к одному веб-фреймворку.

## Архитектура сервиса

- Stdlib first: `net/http` + enhanced `ServeMux` (Go 1.22+); фреймворк (chi/echo/gin) только при конкретной нужде, которую stdlib не закрывает.
- Composition root: `main.go` собирает сервер и зависимости. Никаких `init()`-сайд-эффектов и package-level `var` для DB/logger/clients.
- Handlers и domain-код получают зависимости через структуры и аргументы; `os.Getenv` внутри хендлеров запрещён (env читается в `main` или config-пакете).
- Graceful shutdown: `signal.NotifyContext` → `srv.Shutdown(ctx)` с bounded context (`context.WithTimeout`).
- Версия тулчейна проверяется до использования API: Go 1.22+ для `"GET /x/{id}"` и `r.PathValue`, 1.23+ для `r.Pattern`, 1.24+ для `slog.DiscardHandler`; `go.mod`/`go version` должен это поддерживать.

## Ревью-чеклист

### Error handling

- Все ошибки проверены; `_ = err` только с обоснованием.
- Контекст через `fmt.Errorf("...: %w", err)`; `errors.Is`/`errors.As` вместо сравнения строк; `errors.Join` для агрегации нескольких ошибок (1.20+).
- При ошибке возвращаются нулевые значения.

### Concurrency

- Нет утечек горутин: существует отмена по context или shutdown-сигнал.
- Каналы закрывает только отправитель и ровно один раз; `WaitGroup` для ожидания; context прокинут по цепочке.
- Захват переменной цикла учитывается только для кода до Go 1.22.

### Interfaces и types

- Интерфейс объявляет потребитель, а не производитель; имя на `-er`; 1–3 метода; конструкторы возвращают конкретный тип.
- `any` вместо `interface{}` (1.18+); generics там, где они уместнее `any` или кодогенерации.

### Resources

- `defer` сразу после создания ресурса; тела HTTP-ответов закрываются всегда; `defer` в цикле только через замыкание.
- `init()` избегается в пользу явной инициализации.

### Naming и style

- Doc-комментарии у экспортируемых имён; без статтеринга (`user.Service`, не `user.UserService`); без naked returns в функциях длиннее 5 строк; `ctx` первым параметром; `slog` вместо `log` (1.21+).

### Severity (Go)

- **Critical:** непроверенные ошибки I/O/network/DB, утечка горутин без shutdown, гонки на shared state, неограниченный рост ресурсов.
- **Major:** ошибка без контекста, нет WaitGroup для запущенных горутин, `panic` для восстановимой ошибки, context не прокинут дальше.
- **Minor:** `interface{}` вместо `any`, нет doc-комментариев у экспорта, статтеринг, slice без preallocation при известном размере.
- **Informational:** советы по generics, рефакторинг интерфейсов, перф без измерения.

Valid patterns (не флагать): `_ = err` с комментарием; `any` для действительно generic-кода; naked returns в коротких функциях; канал без `close` при остановке через context; мьютекс вокруг полей структуры; `//nolint` с причиной; `defer` в цикле при осознанном function-scope; functional options; `sync.Pool` в hot path; `context.Background()` в main и тестах; `select` с `default`; короткие имена в малом scope.

## Данные (sqlx/pgx, ORM, migrations)

- Выбор: raw SQL для сложных запросов и контроля плана; `pgx` предпочтителен для PostgreSQL, `sqlx` — при нужде в `database/sql`-совместимости или нескольких БД; ORM (Ent/GORM) для CRUD с тривиальными связями.
- Pool: `MaxOpenConns` ≈ (БД `max_connections` − резерв) / число инстансов приложения; `MaxIdleConns` ≈ 40% от MaxOpen; `ConnMaxLifetime` ~5 мин (1–2 мин при DNS-failover); `ConnMaxIdleTime` ~1 мин и меньше lifetime.
- Миграции: `golang-migrate`, всегда пара up/down, идемпотентность через `IF NOT EXISTS`/`IF EXISTS`, применённую в проде миграцию не редактировать.
- Транзакции: helper с `defer`-rollback (panic-safe), граница транзакции на service-слое, а не в store.

## Наблюдаемость (Prometheus)

- Тип метрики по смыслу: Counter для монотонного, Gauge для мгновенного значения, Histogram для распределений.
- Низкая кардинальность: без `user_id`, timestamps и сырого URL path; `r.Pattern` (1.23+) с fallback на константу (`"unmatched"`).
- Регистрация один раз (package var или конструктор с явным `prometheus.Registry`), не на каждый запрос; `promauto.With(reg)` для тестируемости.
- Имена snake_case с суффиксом единицы (`_seconds`, `_bytes`, `_total`); осмысленные buckets; `/metrics` доступен.

## Тестирование

- Table-driven с `t.Run`; имя кейса описывает поведение.
- Ошибки с got/want и контекстом (`t.Errorf("GetUser(%d) = %v, want %v", ...)`); для сложных структур `cmp.Diff`.
- Параллельные тесты не делят mutable state; cleanup через `t.Cleanup`.
- Моки через интерфейсы, определённые в тесте; error paths покрыты.
- `Benchmark*` для горячих функций, `Fuzz*` для парсеров/валидаторов, `httptest` для хендлеров, golden-файлы с `-update`-флагом.

## Глубже: анти-паттерны и практики

### Ошибки

- игнорирование ошибки;
- необёрнутая ошибка;
- строковая ошибка вместо `%w`;
- `panic` для восстановимой;
- проверка текста ошибки вместо типа (`errors.Is`/`errors.As`);
- возврат ошибки вместе с валидным значением.

### Конкурентность

- утечка горутины;
- неограниченная отправка в канал;
- многократное закрытие канала;
- гонка на shared state;
- нет `WaitGroup`;
- захват переменной цикла (до Go 1.22);
- context не прокинут.

### Интерфейсы

- преждевременный интерфейс;
- интерфейс на десять методов;
- неверное имя (не `-er`);
- возврат интерфейса вместо конкретного типа;
- интерфейс под единственную реализацию;
- `any` вместо type constraints в generics; `~` для underlying types.

### Частые ошибки

- нет `defer Close()`;
- `defer` в цикле;
- не закрыто тело HTTP-ответа;
- статтеринг;
- нет doc-комментария на экспорт;
- naked return в длинной функции;
- злоупотребление `init()`;
- глобальный mutable state;
- `log` вместо `slog`;
- конкатенация строк в цикле;
- slice без preallocation;
- `range` по int (1.22+); misuse `sync.Pool`; functional options; отсутствие table-driven тестов.

### HTTP-сервер и shutdown

- `signal.NotifyContext` → bounded `Shutdown`: таймаут выбирается по длительности запросов с запасом;
- после таймаута `Shutdown` возвращает ошибку, соединения закрываются принудительно;
- фоновые воркеры останавливаются до HTTP-сервера или вместе с ним;
- health-check перестаёт отдавать 200 до начала shutdown.

### DI

- глобальная DB-переменная;
- `os.Getenv` в хендлерах;
- передача всего config-структа вместо нужных полей;
- `init()` для сборки зависимостей;
- composition root в `main`.

### Структура проекта

- flat server для маленького проекта, модульная структура — при росте и реальных доменах;
- пакеты по домену (`users`, `billing`), а не по типу (`models`, `handlers` на весь проект);
- в `main.go` только wiring; регистрация роутов в доменных пакетах.

### Пул соединений

- формула: `MaxOpenConns` от `max_connections` БД, резерва админа и числа инстансов;
- PgBouncer при множестве инстансов;
- DNS-based failover → короткий `ConnMaxLifetime`;
- следить за idle/in-use/waits через stats и Prometheus.

### Миграции

- idempotency (`IF NOT EXISTS`), транзакции вокруг DDL, отдельно schema и data migrations;
- большие таблицы — батчами, без OFFSET-циклов;
- dirty state: как восстанавливаются;
- обратимая down-миграция;
- CI/CD-шаги и порядок при multi-instance деплое.

### Транзакции

- уровень изоляции выбран осознанно;
- единый порядок захвата локов;
- advisory locks для внешних ресурсов;
- тесты транзакций на реальной БД, хелпер с savepoints;
- анти-паттерны: транзакция в store-методе, забытый rollback, транзакция вокруг внешнего API-вызова, context не прокинут в операции.

## Источники

- Gin: https://gin-gonic.com/en/docs/
- Gin API: https://pkg.go.dev/github.com/gin-gonic/gin
- Go database docs: https://go.dev/doc/database/
- Go cancellation and database contexts: https://go.dev/doc/database/cancel-operations
- pgx: https://github.com/jackc/pgx
- sqlc + pgx: https://docs.sqlc.dev/en/latest/guides/using-go-and-pgx.html
- hh.ru Go + PostgreSQL: https://hh.ru/search/vacancy?text=golang%20postgresql&area=113
- hh.ru Go + gRPC: https://hh.ru/search/vacancy?text=golang%20grpc&area=113
- Хабр Карьера Go: https://career.habr.com/vacancies?q=golang
