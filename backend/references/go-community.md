# Go: точечные правила из community-скиллов (samber, cxuu, hstack)

Источник: samber/go-skills, cxuu/go-skills, shellhaki/hstack (MIT).

Сгруппированные правила, которых нет в `go-policy.md`, `go-architecture.md`, `go-production-testing.md`, `go-mcp-agents.md`, либо которые их уточняют. Совпадающее пропущено.

## 1. Стиль, объявления, control flow

- `var x T` — zero value, который задаётся позже; `:=` — ненулевое значение. Форма сигнализирует намерение.
- `if err := validate(x); err != nil` — заводить переменную в `if` только если она нужна этому `if`; иначе отдельный оператор (см. go-policy §3).
- Сравнение одной переменной с набором значений — `switch`, не цепочка `if/else`. Для простого присваивания: сначала дефолт, затем `switch`/независимые `if`, не `else if`, прячущий дефолт.
- Условие с 3+ операндами — выносить в именованные `bool`. Дорогая проверка — последним операндом `||`, чтобы short-circuit её срезал.
- `else` после блока с `return`/`break`/`continue` — удалять.
- Строки > ~120 символов ломать по смысловым границам; 4+ аргумента — по одному на строку. Функция — не больше 4 параметров; дальше options-структура, а не переносы.
- Naked return — только в функциях 1–3 строк. Результаты именовать только для ясности (например, несколько однотипных результатов), не ради `return`.
- Порядок в файле: package doc, imports, const, типы, конструкторы, методы, helpers; тип, конструктор и его методы — рядом. Экспортированные функции выше неэкспортированных; утилиты — в конце.
- Экспортировать минимально: unexport — breaking change, export позже дёшево.
- Blank-import `_ "pkg"` — только в `main` и тестах; dot-import — не в библиотечном коде.
- Модуль: путь = URL репозитория, нижний регистр, дефисы (`github.com/you/payment-processor`). Каталог `pkg/` — только для реально импортируемого наружу (в остальном см. go-architecture §9).
- `go.work` — только для нескольких локально связанных модулей; `go.work.sum` не коммитить.
- Размер архитектуры: < ~500 строк — плоский `main.go` + файлы; 500–5 000 — `handler/`, `service/`, `repository/`; больше — hexagonal/DDD только если команда осознанно хочет.

## 2. Именование и API-поверхность

- Enum: `Unknown` на `iota == 0` или старт с `iota + 1`; префиксы значений именем типа (`StatusActive`). Zero value `var s Status` не должен выглядеть реальным состоянием.
- Конструктор: `New` при одном главном типе в пакете, `NewTypeName` при нескольких (`http.NewRequest`).
- Однометодный интерфейс — метод + `-er` (`Reader`); `String()` обязан совпадать с `fmt.Stringer`, никаких `ToString`/`ReadData`.
- Суффиксы/префиксы: `f` у printf-функций, `WithContext` у context-варианта, `In` у in-place мутации, `Must` у паникующих; sentinel — `ErrNotFound`, типы ошибок — `*Error`.
- Константы — по роли, не по значению: `DefaultPort`, не `Port8080`.
- Bool-методы/поля: `Is`/`Has`/`Can`; дорогое/блокирующее чтение — `Fetch`/`Compute`, `Get` только если так говорит домен.
- Functional options: тип `ServerOption` (единственное число), конструкторы `WithPort()`, фабрика `DefaultServerOptions()`; не смешивать `With*` с `Set*`/`Use*`.
- Тесты: `TestFunc`, `TestType_Method`, `TestFunc_Subcase`; имена кейсов — фразы в нижнем регистре; поля `input`/`expected`; паникующие хелперы — `mustX`.
- Не повторять пакет/тип: `http.Client`, `user.New()`, `config.Parse()`; одно имя на концепт во всём коде.

## 3. Ошибки: добавки

- Кастомный тип ошибки: `Error()` на pointer receiver + `Unwrap() error`, если внутри другая ошибка (иначе `errors.Is/As` не видят).
- `errors.Join` (1.20+) — независимые ошибки; `nil` при пустом списке. `errors.AsType[*T](err)` (1.26+) предпочтительнее `errors.As`.
- Сообщения, по которым группируют логи (Datadog/Loki/Sentry), — статичные: id, пути, счётчики в атрибуты, не в строку. Фиксированный префикс обёртки (`"fetching user"`) — можно.
- Уровень лога по исходу: Warn — операция прошла, но деградировала; Error — не для всего, на что никто не реагирует (тогда Warn/Info). `slog.Error` всегда с атрибутом `"err"`.
- Логировать один раз наверху (`main`, HTTP-хендлер, worker loop): низшие слои добавляют контекст и возвращают. Внешнему клиенту — generic-сообщение, детали — в лог.
- Для gRPC/HTTP-границы: `%v` вместо `%w`, чтобы не промотировать внутренние типы; внутри модуля — `%w`.
- `panic` не для таймаутов, отсутствующих файлов, плохого ввода. `recover()` — в `defer` на границе каждой горутины, которую создаём, с логом значения и `debug.Stack()`.
- Тесты проверяют ошибки через `errors.Is/As`, не сравнением строк.

## 4. context

- Ключи — неэкспортируемые типы, не `string`; доступ через `WithX`/`XFromContext`. В значения — только request-scoped метаданные (trace/request/user/tenant id); не аргументы, не конфиг, не DB-хендлы.
- `context.Background()` — только в точках входа (`main`, тесты) и на старте сервисов; `context.TODO()` — помеченная заглушка; `nil` не передавать никогда.
- `defer cancel()` сразу после создания; не `ctx, _ := context.WithTimeout(...)`. Дедлайн ребёнка не может пережить дедлайн родителя — побеждает меньший.
- В хендлере — `r.Context()`; `Background()` внутри хендлера запрещён. В CPU-циклах периодически `ctx.Err()`; в ожидании — `select` на `ctx.Done()` и возврат `ctx.Err()`.
- В долгих RPC/хендлерах проверять `ctx.Err()`: клиент мог уже уйти.
- Работа, переживающая запрос (аудит, отправка письма), — `context.WithoutCancel(ctx)` + собственный таймаут; `context.AfterFunc` — колбэк на отмену.
- Все DB/HTTP-вызовы — context-варианты: `QueryContext`, `ExecContext`, `QueryRowContext`, `BeginTx`, `PingContext`, `http.NewRequestWithContext`.
- Свой тип, реализующий `context.Context`, не заводить.

## 5. Конкурентность

- Закрывает канал только отправитель (`defer close(out)` в продюсере); получатель — никогда. Направление в сигнатуре: `chan<- T`, `<-chan T`.
- Каждый блокирующий send/recv в горутине — с `case <-ctx.Done()`. Приём в цикле проверяет `ok`; после `!ok` занулить канал, иначе `select` крутится вхолостую.
- `wg.Add` — до `go`, не внутри. Go 1.25+: `wg.Go(fn)` для работы без ошибок; для fail-fast — `errgroup.WithContext` + `SetLimit`.
- Не держать мьютекс через I/O, сеть, диск или канал: скопировать нужное, разлочить, потом медленное.
- `sync.RWMutex`: не апгрейдить `RLock` до `Lock` под тем же удержанием — дедлок; отпустить и взять write-lock.
- `sync.Map` — только write-once/read-many или непересекающиеся наборы ключей; при необходимости итерации/длины — `map` + `RWMutex`. Обычную map из нескольких горутин не читать/писать (fatal error, не ловится `recover`).
- `sync.Pool`: `Reset()` перед `Put()`, `Get()` может вернуть «грязный» объект, возвращать копии, не хранить в пуле состояние.
- `time.After` в горячем цикле не использовать — переиспользовать `time.NewTimer` + `Reset`; Go 1.23+ гарантирует чистый `C` после `Stop`, до 1.23 — дрейнить при `Stop() == false`.
- `singleflight.Group.Do` — дедупликация одновременных промахов по ключу (cache stampede, hot loader).
- Запись в `results[i]` из горутины `i` — безопасна; запись в общую map/slice — нет. Через канал передавать копию/иммутабельное, не указатель на общее.
- Fan-in/fan-out: merged-канал закрывать в отдельной горутине после `wg.Wait()`. Стадия, создающая выходной канал, его и закрывает.
- Worker pool вручную — только при per-worker состоянии, приоритетах, backpressure или дренаже in-flight; иначе `errgroup`.
- Последовательные in-process трансформации — итераторы `iter.Seq` (1.23+), не goroutine+channel.
- `goleak.VerifyTestMain(m)` в `TestMain` для пакетов с горутинами; `defer goleak.VerifyNone(t)` — точечно.
- Горутины из конструкторов не запускать: в fx — `OnStart`, иначе `init`-подобные гонки и утечки.

## 6. Память, производительность, pprof, бенчмарки

- Сначала профиль, потом код. Внешние узкие места (goroutines в `net.(*conn).Read`, `database/sql`, `fgprof` показывает off-CPU) — тюнить БД/API, не Go-код.
- Метрика и цель (latency/throughput/memory/CPU) называются до начала. Одна оптимизация за раз + комментарий «почему быстрее» с числами.
- Один атомарный бенчмарк на функцию. Baseline: `go test -run='^$' -bench=X -benchmem -count=10 ./pkg/...`; `-count=6` для быстрого взгляда, 20–30 для изменений <5%.
- `benchstat old.txt new.txt`: заявлять выигрыш только при `p<0.05`; `~` = разницы не доказано, повторять прогон до исчезновения `~` — p-hacking. Сравнивать на той же машине, нагрузке и тулчейне (после смены Go пересобрать baseline).
- `b.Loop()` (1.24+) вместо `b.N`: setup вне замера, результат не выкидывается; в legacy-цикле — `b.ResetTimer()` и сохранение в package-level sink.
- Бенчмарки — в `<source>_bench_test.go`, в порядке функций. Коммит: `perf(scope): ...` + строки benchstat только затронутых бенчмарков + строка `goos/goarch/cpu`, без `~`-строк.
- pprof: CPU — горячий CPU; trace/goroutine/block/`fgprof` — низкий CPU при высокой латентности. `-alloc_objects` — GC-чурн, `-alloc_space` — байты, `-inuse_space` — утечка/рост; дифф — `go tool pprof -base a.prof b.prof`.
- Mutex/block профили выключены по умолчанию: `runtime.SetMutexProfileFraction(5)`, `runtime.SetBlockProfileRate(1)` и вернуть в 0. `top` с `runtime.mallocgc`/`memmove`/`scanobject` — симптом; искать причину `top -cum`, `list fn`, `peek fn`.
- Компилятор только по горячим функциям: `-gcflags=-m` (escape/inline), `-m -m` (причина), `GOSSAFUNC=Fn go build`, `go tool objdump -s Fn`.
- Сначала алгоритм: `slices.Contains` в цикле, вложенные сканы, `+=` по строкам — O(n²); `map[T]struct{}`, сортировка+бинарный поиск, `strings.Builder`.
- Преаллок: `make([]T, 0, n)`, `make(map[K]V, n)`; размер выхода = размер входа → писать по индексу. `for k, v := range m`, не второй `m[k]`.
- Субслайс/подстрока держат весь backing array — копировать (`slices.Clone`, `strings.Clone`). Map не отдаёт бакеты после delete — пересобрать. Ре-slice перед append: `a[:len:len]`, чтобы не писать в общий массив.
- `sync.Pool` — только частые короткоживущие объекты: хранить указатели (`*[]byte`), `Reset` перед `Put`, копию вернуть наружу, не класть > ~32 KB и редкие.
- `regexp`/шаблоны — package-level. `singleflight` — на промахи. `reflect.DeepEqual` в проде не использовать (`slices.Equal`, `maps.Equal`, `bytes.Equal`).
- struct: поля от больших к малым по выравниванию (`fieldalignment ./...`, править руками, не `-fix`); zero-size поле — первым. Указатели receiver при размере > ~128 байт; `map[K]*V` для крупных часто обновляемых значений.
- Inline: маленькие leaf-функции; блокируют inline `defer`, `recover`, `go`, `select`, логирование и большие тела. `panic/recover` не для control flow (10–100× медленнее ошибки).
- `http.Client`/`http.Server` без таймаутов не использовать; `MaxIdleConnsPerHost` по умолчанию 2 — поднимать под конкурентность, клиент один общий. Тело дочитывать (`io.Copy(io.Discard, resp.Body)`), иначе соединение не переиспользуется.
- Стриминг: `bufio.Scanner`, `json.NewDecoder`, `io.Copy`; `io.ReadAll` — только для маленьких (< ~1 MB) payload. Частые мелкие файловые операции — через `bufio.Reader/Writer` + `Flush`.
- cgo-вызов ~50–100 ns: батчить. JSON — reflection; генератор/быстрая библиотека только после профиля; `encoding/json/v2` строже (duplicate keys, invalid UTF-8).
- `GOMEMLIMIT` (1.19+) ~80–90% лимита контейнера; `GOGC` выше = меньше GC и больше памяти; ballast устарел; `GOGC=off` только в тестах. GC > ~5% CPU или > 2 циклов/с — много аллокаций.
- `GOMAXPROCS`: Go 1.25+ читает cgroup CPU limit; на старых/в cgroup v1 — `go.uber.org/automaxprocs` + проверить `runtime.GOMAXPROCS(0)`.
- PGO (1.21+): 30+ с продового CPU-профиля в `<main pkg>/default.pgo`, ожидать 2–7%, обновлять после крупных изменений.
- Прод-метрики: `rate(go_gc_duration_seconds_count[5m])`, `go_goroutines` (рост без трафика = утечка), `rate(go_memstats_alloc_bytes_total[5m])`, CPU против GOMAXPROCS. pprof/непрерывный профиль/трейсы — за env-тогглом, на одной реплике.
- CI-регрессия: base и head в одном job на одной машине, `benchstat` с `-count=10`; порог 20%+ на shared-runner; не перезапускать до прохождения. `benchdiff`/`cob`/`gobenchdata` (cob делает `git reset` — сначала коммит).

## 7. Данные и БД

- `database/sql` + `sqlx`/`pgx` для сканирования; ORM не добавлять. `pgx` — для PostgreSQL-специфики (COPY, LISTEN, массивы), `sqlx`/`database/sql` — для переносимости.
- Плейсхолдеры для всех значений (`$1`/`?`); идентификаторы и `ORDER BY` — через allowlist, не `Sprintf`. `IN (...)` — сгенерированные плейсхолдеры или `sqlx.In` + `db.Rebind`. Динамический `WHERE` — фиксированные фрагменты + связанные аргументы.
- `sql.ErrNoRows` — через `errors.Is`; переводить в доменную `ErrNotFound` или `(value, found bool, err)`. `QueryRow`/`Get` возвращают `ErrNoRows`, `Query`/`Select` — пустой результат.
- `defer rows.Close()` сразу после проверки ошибки; после цикла обязательно `rows.Err()` (`rows.Next()==false` — и «конец», и «ошибка»). `db.Exec` для INSERT/UPDATE/DELETE без RETURNING; `Query` без закрытия течёт соединениями.
- `UPDATE/DELETE`: проверять `RowsAffected()`, если 0 строк — ошибка (оптимистическая блокировка). Фильтр владения — в том же `WHERE` (`AND user_id = $2`), не отдельным запросом.
- NULLable — `*string`/`*time.Time` или `sql.Null[T]` (1.22+) / `sql.NullString`; NULL в `string`/`int` — ошибка сканирования. `COALESCE` — третий вариант.
- Колонки перечислять явно, `SELECT *` — нет. sqlx: `db:"col"`; pgx v5: `pgx.CollectRows` + `pgx.RowToStructByName[T]`.
- Транзакция: `BeginTx(ctx, nil)` → сразу `defer tx.Rollback()` (после `Commit` это no-op) → `Commit()` с проверкой ошибки. Все стейтменты работать на `tx`, не на `db` (иначе другое соединение и возможный самодедлок). Транзакции короткие: без HTTP, писем и ожидания ввода.
- Передавать транзакцию через маленький интерфейс (`ExecContext`, `QueryContext`, `QueryRowContext`), чтобы один код работал на `*sql.DB` и `*sql.Tx`.
- Read-compute-write — `SELECT ... FOR UPDATE` (`NOWAIT` — fail fast, `FOR SHARE` — блокирует писателей); или одна атомарная `UPDATE ... WHERE id=$2 AND qty >= $1`.
- Уровень изоляции по умолчанию (READ COMMITTED) — норма; `RepeatableRead` — консистентные чтения в одной tx; `Serializable` — деньги/склад.
- Ретраить всю транзакцию (не оператор) на serialization failure (`40001`) и deadlock, с ограниченным backoff; безопасно только при идемпотентном теле/полном откате.
- Нарушение уникальности — по коду драйвера (`*pgconn.PgError` `23505`, `pq.Error`), не по тексту сообщения. Наружу — generic-ошибка, сырой DB-ошибки не возвращать.
- Пул на каждом `*sql.DB`: `SetMaxOpenConns`, `SetMaxIdleConns` (≤ max open), `SetConnMaxLifetime`, `SetConnMaxIdleTime`; старт около 25/10/5m/1m, max open ≈ лимит БД / число инстансов. Дефолты = неограниченно.
- `sql.Open` не подключается: `db.PingContext(ctx)` на старте; один `*sql.DB` на БД cоздаётся на старте, шарится, закрывается на shutdown. `db.Stats()`: растущий `WaitCount` = исчерпанный пул; залипшее `InUse` = утёкшие `Rows`/`Tx`.
- Батчи 100–1000 строк (меньше для широких), `pgx.CopyFrom` для больших загрузок. Пагинация курсором (`created_at > $1 ORDER BY created_at, id LIMIT 100`), не большим `OFFSET`. N+1 — `JOIN`/`IN (...)`, существование — `EXISTS`, не `COUNT`. `EXPLAIN ANALYZE` до тюнинга.
- Миграции — внешним инструментом (golang-migrate, Atlas, Flyway), SQL ревьюит человек; DDL из кода приложения и самостоятельные `CREATE/DROP INDEX` — нет (предлагать с планом и оценкой; FK в PostgreSQL сами не индексируются). Триггеры/views/matviews/RLS, невидимые из Go, — не использовать.
- Тесты в два слоя: юнит против интерфейса репозитория с mock; SQL/транзакции/NULL/constraints — против реальной БД за `//go:build integration` (testcontainers-go в CI, обёртка в tx + rollback). `go-sqlmock` проверяет форму запроса и ошибки, не валидность SQL.
- Проверка: `sqlclosecheck`, `rowserrcheck`, `errcheck`, `nilerr`, `noctx`; grep на `.(Query|QueryRow|Exec|Begin)(` без `Context`.

## 8. API: gRPC, GraphQL, Swagger, HTTP-граница

- Транспорт тонкий: gRPC-хендлер/resolver парсит вход, зовёт сервис, маппит результат/ошибку. Ни SQL, ни правил домена.
- Не добавлять второй стиль API. gRPC-проект расширять gRPC; новый GraphQL — gqlgen (большие схемы, federation) или graph-gophers (маленькие, без шага сборки); `graphql-go/graphql` не брать.
- Генерируемое не править: `buf generate`/`protoc`, `go tool gqlgen generate`, `swag init` — после каждой правки схемы/аннотаций.
- gRPC: коды — `status.Errorf(codes.X, ...)`, не `fmt.Errorf` (иначе `Unknown`, клиент не может ретраить). Маппинг: bad input `InvalidArgument`, нет записи `NotFound`, дубль `AlreadyExists`, нет прав `PermissionDenied`, нет/плохой токен `Unauthenticated`, неверное состояние `FailedPrecondition`, квота `ResourceExhausted`, транзиент `Unavailable`, баг `Internal`, таймаут `DeadlineExceeded`. Не всё в `Internal`.
- Каждый RPC — в `Request`/`Response`-сообщениях, даже с одним полем. Версионировать пакеты и каталоги (`proto/user/v1/`), `go_package` как `"path;userv1"`, генерация в `gen/` отдельно от рукописного. `buf lint`, `buf breaking --against '.git#branch=main'`.
- Встраивать `Unimplemented<Service>Server` (не `Unsafe...`). Health — `grpc_health_v1`. Interceptors (`ChainUnaryInterceptor`/`ChainStreamInterceptor`) для логов, auth, recover. Reflection в проде выключен. TLS/mTLS обязательны (креды в metadata). `GracefulStop()` в горутине + `Stop()` по таймауту.
- Клиент: одно соединение через `grpc.NewClient`, переиспользовать (HTTP/2 мультиплексирует); дедлайн на каждом вызове; metadata через `metadata.NewOutgoingContext`; `round_robin` с `dns:///` для headless. Приём по умолчанию 4 MB — стримить, `MaxRecvMsgSize` повышать только при необходимости; тюнинг keepalive/pool — после профиля.
- Валидация полей: `errdetails.BadRequest` через `status.WithDetails`.
- GraphQL: schema-first SDL. `!` только если сервер всегда отдаёт значение (ошибка в non-null каскадно нулит родителя). `ID` для непрозрачных id, не `Int`. Списки — Relay connections (`Connection`, `Edge`, `PageInfo`); offset-пагинация ломается при конкурентной записи. Мутации возвращают payload-тип (`user` + `errors`), бизнес-ошибки не в top-level `errors`.
- N+1 — DataLoader, создаваемый на запрос в middleware и кладёмый в context; глобальный loader кэширует между запросами и течёт данными. gqlgen: `resolver: true` + `autobind`, batch wait ~1–2 ms. `SetErrorPresenter`/`ResolverError`, коды в `Extensions`, частичные данные — `graphql.AddError(ctx, err)`.
- GraphQL-авторизация: аутентификация в HTTP-middleware, identity в context, per-field через директивы (`@hasRole`) или проверки в resolver. Subscriptions: `select` на `ctx.Done()` + `defer close(ch)`, иначе утечка горутины на каждого отключённого клиента.
- Прод-лимиты GraphQL: `extension.FixedComplexityLimit(N)`, introspection только вне прода, опционально persisted queries; graph-gophers — `graphql.MaxDepth`, `MaxParallelism` в `ParseSchema`. Типы graph-gophers: `Int` → `int32`, `Float` → `float64`, nullable-аргумент — указатель.
- Swag: общая инфа (`@title`, `@version`, `@host`, `@BasePath`, securityDefinitions) — в `main.go` или `swag init -g path/main.go`. Перед `@`-аннотациями — `// FuncName godoc` (нужно `swag fmt`). `@Param ... body` — именованная структура, не примитив/`map[string]any`. `@Security <name>` на защищённых роутах; теги с пробелами — в кавычках; blank-import сгенерированного `docs`; `swag init` после изменений; Swagger UI в проде выключить/закрыть. Для gRPC — grpc-gateway со своим OpenAPI, не swag.
- HTTP-сервер: `http.Server` с `ReadHeaderTimeout`/`ReadTimeout`, `WriteTimeout`, `IdleTimeout`, `MaxHeaderBytes`; не голый `ListenAndServe`. `http.MaxBytesReader(w, r.Body, n)` до декодирования; JSON в типизированную структуру, `DisallowUnknownFields` при строгом контракте; валидация allowlist'ами на границе. `http.Error` не останавливает хендлер — нужен `return`.

## 9. Логи и observability

- Прод — `slog.NewJSONHandler` (многострочный текст рвётся коллекторами), dev — text; `slog.SetDefault`. `slog.InfoContext`/`ErrorContext` — чтобы OTel-мост добавил `trace_id`/`span_id`.
- Горячий путь — `slog.LogAttrs` с типизированными `slog.Int`/`String`; не собирать сообщение `fmt.Sprintf`. Request-scoped поля — `logger.With(...)` в middleware, логгер передавать через context/конструктор.
- Debug в проде — 10–100× объём, включать env-переменной на одном инстансе. Сэмплировать шум (Debug/Info), ошибки — никогда.
- Go 1.26+: `slog.NewMultiHandler` до добавления зависимости. Батчевые хендлеры (Datadog/Loki/Kafka/Parquet) на shutdown флашить: `handler.Stop(ctx)`, `lokiClient.Stop()`, `writer.Close()`, `buffer.Flush(true)`, `sentry.Flush(timeout)`; иначе логи теряются.
- Из PII в лог — только идентификаторы (`user_id`); тела запросов/ответов не логировать.
- Prometheus: имя `<namespace>_<subsystem>_<name>_<unit>`, базовые единицы и множественное число (`_seconds`, `_bytes`, `_ratio` 0–1); значение не в имени, а в label (`method`). Counter — `_total`; Gauge — текущее состояние/насыщение (in-flight с `Inc()`/`defer Dec()`); Histogram — латентность/размеры.
- Histogram, не Summary: квантили Summary не агрегируются между инстансами. Перцентили — `histogram_quantile(0.99, sum(rate(x_bucket[5m])) by (le))`.
- Кардинальность: шаблон роута (`/users/{id}`), не сырой путь; никогда user id/request id/email/полный URL; > ~100 значений — уже много; высококардинальное — в трейсы.
- Алерты: `rate(...)`, не `irate(...)`; всегда `for:` (critical 2–5 m, warning 10–30 m, `0m` только для бинарных up/down). SLO — burn rate по двум окнам (99.9%: 5m+1h > 14.4×, 30m+6h > 6× — page; 2h+24h > 1× — ticket).
- Запрос и правило алерта — комментарием над объявлением метрики. Рантайм-алерты: рост `go_goroutines`, `go_gc_duration_seconds{quantile="1"}`, `alloc_bytes/sys_bytes`, `go_threads`.
- Go-коллектор: `collectors.NewGoCollector(...)` на `runtime/metrics` (1.17+) вместо `go_memstats_*` с `ReadMemStats`.
- OTel: `TracerProvider` на старте с `resource` (`service.name`, `service.version`), `sdktrace.WithBatcher`, `tp.Shutdown` на выходе, глобальный `otel.SetTextMapPropagator`. Спан на каждый сервисный метод, DB-запрос, внешний вызов, publish/consume: `defer span.End()`.
- Ошибка: `span.RecordError(err)` + `span.SetStatus(codes.Error, msg)`; успех — статус не трогать. `otelhttp.NewHandler` / `otelhttp.NewTransport`. Сэмплинг `sdktrace.ParentBased(sdktrace.TraceIDRatioBased(0.1))` (целые трейсы между сервисами); крупные payload'ы в атрибуты не класть.
- Связка сигналов: `otelslog`-мост (`trace_id` в логах), exemplar с `trace_id` на гистограммах. pprof — за auth (`subtle.ConstantTimeCompare`), env-тоггл `PPROF_ENABLED`, не публично; на 1.27+ отдавать и `goroutineleak`-профиль.
- Непрерывный профиль (Pyroscope/Parca) — ~2–5% CPU на инстанс, по env, CPU+heap, на части реплик. Любой дорогой дебаг-режим — только env-тоггл без пересборки и на одном инстансе.
- Definition of done: метрики с PromQL в комментариях, `slog` с context, спаны на сервис/БД/внешние вызовы, дашборд и алерт, нет PII.

## 10. Тесты, линт, CI

- Файл теста — по имени исходника (`foo.go` → `foo_test.go`), не по функции; функции — в порядке функций исходника. Внешний пакет `package foo_test` предпочтителен; same-package — когда нужны неэкспортируемые имена.
- Кейс без `name` и `t.Run` — не тест-кейс. Покрывать zero/empty/nil/boundary/invalid, не только happy path.
- `t.Helper()` первой строкой каждого хелпера; хелперы принимать `testing.TB`, если используются и в бенчмарках. `t.Fatal` — когда продолжение невозможно (собираемся разыменовать nil), иначе `t.Errorf`.
- `t.Setenv`/глобальное состояние → тест не может быть `t.Parallel()`. `t.TempDir()`, `t.Cleanup()`, `t.Setenv()` — вместо ручной уборки. Go 1.24+: `t.Context()`; 1.25+: `testing/synctest.Test(t, ...)` (не `synctest.Run`), `synctest.Wait()`.
- HTTP-хендлеры: `httptest.NewRequest` + `httptest.NewRecorder` + `ServeHTTP`, проверять код/заголовки/тело; реальный `httptest.NewServer` — когда нужен настоящий транспорт.
- Мокать интерфейсы (потребителя), не конкретные типы; для поведения предпочитать ручной fake, mock — когда важны вызовы. Время не мокать `time.Sleep`: инжектировать часы или `synctest`.
- Интеграционные — `//go:build integration` + `go test -tags=integration ./...`; юнит — миллисекунды, без сети/БД. Состояние сбрасывать на тест; готовность сервиса ждать health-check, не sleep.
- Покрытие: по умолчанию только тестируемый пакет, `-coverpkg=./...` — кросс-пакетное; `go test ./...` пропускает пакеты без `_test.go` (не показываются как 0%). Go-покрытие — statement, не branch: 100% не значит, что ветки проверены. Цель — не процент, а проверенные утверждения.
- Fuzz: `f.Add` seeds + `f.Fuzz`, проверять свойства (round-trip, no panic, инварианты). `ExampleXxx` сравнивает stdout с `// Output:` (для map/конкурентного — `// Unordered output:`); часть после последнего `_` в имени должна начинаться с lowercase; `go test` запускает. Go 1.26+: `t.ArtifactDir()`.
- Бенчмарки: `b.Run` на каждый вариант, `b.ReportAllocs()` когда важны аллокации.
- testify: `require` — предусловия (ошибки, nil, setup), `assert` — сами проверки. Порядок всегда `(expected, actual)`. `assert.New(t)` — внутри замыкания `t.Run` со своим `t`, не в родителе. Ошибки — `ErrorIs`/`ErrorAs`; `Equal` на указателях сравнивает адреса; `ElementsMatch`, `InDelta`, `JSONEq`, `WithinDuration`, `Eventually`.
- testify/mock: `m.AssertExpectations(t)` обязателен; `mock.Anything`, `MatchedBy`, `.Once()`, `.Times(n)`, `.Maybe()`, `.Run(fn)`; проверять `args.Get(0) == nil` перед type assertion. Suite: встроить `suite.Suite` и обязательно `func TestX(t *testing.T){ suite.Run(t, new(XSuite)) }`, иначе тестов 0.
- Линтеры (дополнительно к go-policy §13): `errorlint`, `nilerr`, `errname`, `predeclared`, `equiv`, `forcetypeassert`, `sqlclosecheck`, `rowserrcheck`, `noctx`, `containedctx`, `paralleltest`, `thelper`, `testifylint`, `nolintlint`, `fieldalignment`, `modernize` (golangci-lint v2.6+), `revive`, `gocritic`, `misspell`.
- `//nolint:name // reason` на той же строке; голый `//nolint` и без причины ловит `nolintlint`. Никогда не глушить `gosec`, `bodyclose`, `sqlclosecheck`, `rowserrcheck`, `errcheck`, `govet`, `staticcheck` на продовых путях без сильной причины. Допустимые: `funlen` в табличных тестах, `gocyclo` в оркестрации, `exhaustive` с намеренным `default`.
- golangci-lint v2: конфиг начинается с `version: "2"`, `golangci-lint fmt ./...`, `golangci-lint migrate`. Legacy-код: `issues.new-from-rev`, чистка отдельными шагами. «Deadline exceeded» — поднять `run.timeout`; «linter not found» — версия старше конфига.
- CI: `go test -race -shuffle=on ./...` (порядок тестов!), `-count=1` для интеграционных, `go mod tidy && git diff --exit-code go.mod go.sum`. Матрица — от `go`-директивы до `stable`, `fail-fast: false`.
- Actions пинить на `@vN` (никогда `@master`), каждому workflow — `permissions:` с минимумом; `pull_request_target` с недоверенным кодом не использовать; секреты в workflow-файлах не держать.
- Security/SAST: `govulncheck` (в т.ч. `-mode=binary ./bin/app`) и `golangci-lint` на каждом PR; CodeQL `security-extended`, gosec, образы — Trivy; обновления — Dependabot (`gomodTidy`) или Renovate (automerge, regex-managers для Dockerfile/Makefile).
- Релиз: GoReleaser; Docker — QEMU+Buildx для multi-arch, `push: false` на PR, metadata-action для semver/SHA-тегов, `provenance: mode=max` + `sbom: true` (нужны `attestations: write`, `id-token: write`).
- `go get` нового мода — спрашивать; `go get -u=patch ./...` для рутины, затем tidy/test/vet/govulncheck и читать release notes для persistence/сеть/крипту/auth. `-u ./...` пропускает test-only, `-t` включает. Удаление — `go get pkg@none`.
- `replace`/`exclude` работают только в главном модуле; локальный `replace` в публикуемой библиотеке не оставлять. Битая версия — `retract`, не удалять из прокси.

## 11. Библиотеки: samber, spf13, DI, testify (специфичное)

- Сначала проверить, что библиотека уже в проекте (`grep -n "samber/" go.mod`), иначе — stdlib (`slices`, `maps`, `cmp`, `log/slog`, `errgroup`) и спросить перед `go get`. Сигнатуры сверять через `go doc pkg Symbol`, не угадывать. Смешивать стили в несвязанном изменении нельзя.
- `lo`: колбэки `func(item T, index int)` (`_ int` если индекс не нужен — иначе не компилируется); `Err`-варианты (`MapErr`, `FilterErr`, `ReduceErr`) останавливаются на первой ошибке; `lo.Must*` — только тесты/init. `lop` — CPU-bound на ~1000+ элементов (для I/O — `errgroup`), `lom` — после профиля аллокаций, `loi` (1.23+) — ленивые цепочки, `lo/exp/simd` — экспериментальный, пинить. `lo.Contains`/`Sort`/`Keys` не дублировать там, где есть `slices`/`maps`.
- `mo`: `Option` (Some/None/Get/OrElse) для отличия «отсутствует» от zero; `Result` — когда одна сторона ошибка; `Either` — обе стороны валидны. `Option` реализует `json.Marshaler/Unmarshaler`, `sql.Scanner`, `driver.Valuer`. Конвертация на границе: `mo.TupleToResult`, `mo.TupleToOption`. Методы `.Map/.FlatMap` не меняют тип (методы Go не могут добавлять type parameters) — менять тип через `option.Map`/`result.Map`/`Pipe2..25`/`mo.Do`. `MustGet` — только внутри `mo.Do`. `Future/IO/Task/State` в обычном коде не использовать.
- `ro`: cold-observables (каждая подписка исполняет источник заново); `Share`/`ShareReplay(n)`/subjects — когда исполнение одно на всех. Всегда все три колбэка `ro.NewObserver(onNext, onError, onComplete)`; типизированные `Pipe2..Pipe25`; бесконечные потоки — `Take`/`TakeUntil`/`Timeout`/context/`Unsubscribe`; `Collect` для конечного потока; `UnicastSubject` — один подписчик, `PublishSubject` — много. Для конечного слайса — `lo`/`errgroup`, не `ro`.
- `hot`: старт с `hot.WTinyLFU`; TTL всегда; `WithJitter(lambda, upperBound)` против синхронного истечения; `.WithJanitor()` в билдере + `defer cache.StopJanitor()`; `Get` → `(value, found, err)` и проверять `err`; `SetMissing()` паникует без `WithMissingCache`/`WithMissingSharedCache`; `WithoutLocking()` и `WithJanitor()` несовместимы.
  - Ёмкость считать от бюджета памяти: `capacity = budget / entrySize`, entrySize = значение+ключ+~100 байт overhead, бюджет спросить у владельца, не угадывать.
  - `WithCopyOnRead`/`WithCopyOnWrite` для мутабельных значений; `MustGet*` в запросах не использовать; `WithPrometheusMetrics(name)` и hit rate < 80% = неверный размер/алгоритм. `WithLoaders` получает батч ключей и возвращает map, одновременные промахи по одному ключу — один вызов (singleflight).
- `oops`: цепочка `.Errorf`/`.Wrap`/`.Wrapf`/`.Join`/`.Recover`; переменные данные — в `.With("k", v)`; `.In("domain")`, `.Tags`, `.Code("slug")`, `.User`, `.Tenant`, `.Trace`, `.Hint`, `.Owner`, `.Request(r, false)`. `oops.Wrap/Wrapf(nil)` возвращают nil — guard не нужен. `.Public("safe text")` для пользовательского текста, читать `oops.GetPublic(err, "fallback")`; наружу полную ошибку не отдавать.
  - Builder переиспользовать или носить в context (`oops.WithBuilder`, `oops.FromContext`). Работает с `errors.Is/As`, `slog.Any("error", err)`; `%+v` печатает стек, `json.Marshal(err)` — JSON; поля через `oops.OopsError` (`Code()`, `Domain()`, `Tags()`, `Context()`, `Stacktrace()`). `oops.Assert*` паникуют — только для невозможных состояний/внутри `Recover`.
- `slog-multi`/`slog-sampling`/`slog-formatter`: порядок — запись → sampling → Pipe (PII, trace id) → router → sinks; сэмплировать первым. `Fanout` — последовательно (латентность = сумма), `Pool` — max, `Router().Add(h, pred)` + `.FirstMatch()`; Router дропает несовпавшие записи — нужен catch-all. Ошибки исключать из сэмплинга через `FirstMatch` с `LevelIs(slog.LevelError)` первым. `slog-sampling`: `Threshold` — лучший прод-дефолт, `Uniform` (дропает и ошибки) — только dev; `OnAccepted`/`OnDropped` для счётчиков.
  - `PIIFormatter`, `ErrorFormatter`, `IPAddressFormatter` через `slogmulti.Pipe(...)`; на горячем пути — свой `slog.LogValuer` вместо стека форматтеров.
  - HTTP-middleware: `DefaultLevel`/`ClientErrorLevel`/`ServerErrorLevel`, `IgnorePath("/health","/metrics")`, тела запросов выключены (64 KB cap). `AttrFromContext` пуст, пока middleware не положил значения. Цепочку Pipe держать 2–4, тестировать `slogmulti.NewHandleInlineHandler`, бенчмаркать.
- cobra: `RunE` всегда (не `Run`); `SilenceUsage: true` и `SilenceErrors: true` на корне, ошибку печатать один раз; `os.Exit` только в `main`, коды 0/1/2 (usage)/64–78/128+N (130 — SIGINT), маппинг через `errors.As` на `ExitError{Code, Err}`; позиционные аргументы — `Args` (`ExactArgs`, `NoArgs`, `MinimumNArgs`, `MatchAll`), не `len(args)`.
- cobra-цепочка хуков: `PersistentPreRunE` → `PreRunE` → `RunE` → `PostRunE` → `PersistentPostRunE`; `PostRunE` только при успехе `RunE`; дочерний `PersistentPreRunE` заменяет родительский (не чейнится) — звать `parent.PersistentPreRunE` вручную. `AddGroup` до `AddCommand`. `OutOrStdout()`/`ErrOrStderr()`, версия через `-ldflags "-X main.version=..."`, `signal.NotifyContext` + `ExecuteContext`. Completions: `ValidArgs`, `ValidArgsFunction`, `RegisterFlagCompletionFunc`, `ShellCompDirectiveNoFileComp`. Дерево команд пересоздавать на каждый тест (cobra копит состояние флагов).
- viper: приоритет — `Set()` > флаг > env > файл > remote KV > default; дефолт флага — в самом низу. Env — три вещи вместе: `SetEnvPrefix`, `SetEnvKeyReplacer(strings.NewReplacer(".", "_", "-", "_"))`, `AutomaticEnv()`; без replacer'а `database.host` не находится. Отсутствующий файл — не ошибка: `errors.As(err, &notFound)` с `var notFound viper.ConfigFileNotFoundError` (значение, не указатель); прочие ошибки возвращать.
- viper: `BindPFlag` в `init()`/`PersistentPreRunE` до первого `Get*` — `RunE` слишком поздно. Каждое поле (включая вложенные) — с `mapstructure`-тегом; `UnmarshalKey("database", &dbCfg)` вместо `Sub("database")` (`Sub` → nil при отсутствии ключа). Секреты — env/secret manager, не файл и не дефолт в коде. `WatchConfig` (fsnotify) не срабатывает при сохранении через rename (vim); `OnConfigChange` — под мьютексом. В тестах — `viper.New()` на тест, передавать `*viper.Viper`, не глобал.
- DI: < 10 сервисов — ручной конструктор-инъекшн; библиотека — от ~10–20 сервисов либо когда нужны lifecycle, ленивость, скоупы; контейнер существует только в composition root и никогда не передаётся в сервисы; граф плоский (A→B→C→D→E — сигнал проблемы). Тесты — фейки через конструкторы.
- wire: провайдер — обычная функция `(T, error)` или `(T, func(), error)` (cleanup, wire чейнит в обратном порядке); `wire.NewSet` по пакету; `wire.Bind(new(Iface), new(*Impl))` явно; один провайдер на тип — однотипные значения различать именованными типами (`type PrimaryDSN string`); инжектор — `//go:build wireinject`; `wire ./...` после каждой правки конструкторов, `wire check ./...` в CI; `wire_gen.go` коммитить и не править; при ошибке cleanup может быть nil.
- dig: `c.Provide`/`c.Invoke`, проверять ошибку `Provide`; 4+ зависимости — `dig.In`-структура, несколько результатов — `dig.Out`; теги `name:`, `optional:`, `group:`; два провайдера одного типа падают на `Provide` → `dig.Name`; value groups неупорядочены (нужен порядок — явный срез); `dig.As(new(Iface))`; валидация графа — `dig.New(dig.DryRun(true))` + `Invoke` корня; `*dig.Container` в сервисы не передавать.
- fx: `fx.New(...).Run()` блокируется до SIGINT/SIGTERM, `OnStop` в обратном порядке, дефолтный таймаут старт/стоп 15 s; конструктор исполнится только если достижим из `fx.Invoke`; `OnStart` быстрый (блокирующую работу — в горутину), с `ctx.Done()`; сайд-эффекты — в `OnStart`, не в конструкторах; `fx.Supply` для готовых значений, `fx.Annotate` для names/groups/`fx.As`; `fx.Module` скоупит декораторы; fxtest: `fx.Populate`, `fx.Replace`, граф в CI через `fx.New(...).Err()`.
- do (samber/do/v2): `do.Provide` ленивый (+ `ProvideValue`, `ProvideTransient`, `ProvideNamed`); внутри провайдеров — `do.MustInvoke[T](i)` (паника перехватывается внешним `Invoke` и возвращается ошибкой); `do.MustInvokeAs[Iface]`; группы — `do.Package` + `do.New(pkgA, pkgB)`; lifecycle-интерфейсы `HealthCheck() error`, `Shutdown()`; `injector.ShutdownOnSignalsWithContext` в `main`; тесты — `injector.Clone()` + `do.OverrideValue[Iface](clone, fake)`; один контейнер на приложение, `injector.Scope("name")` — на запрос.

## 12. Безопасность и defensive

- Три вопроса до оценки: где входит недоверенное, что контролирует атакующий, каков worst case. Тянуть данные к источнику до объявления бага.
- SQL без конкатенации; идентификаторы/`ORDER BY` — allowlist; `IN` — сгенерированные плейсхолдеры. Команды — `exec.CommandContext(ctx, prog, args...)`, не `sh -c`; имя файла валидировать `filepath.Base(name) == name`.
- HTML — только `html/template` (контекстное экранирование), не `text/template` и не `fmt.Sprintf`. Go-код/XPath/шаблоны из пользовательского ввода не генерировать — allowlist имён.
- Секреты: `crypto/rand` + проверять ошибку `rand.Read` (fail closed); пароли — Argon2id (`x/crypto/argon2`: time 3, memory 64 MiB, threads 4, salt 16 B, key 32 B) или bcrypt; scrypt/PBKDF2 (600k+) допустимы; MD5/SHA-1/plain SHA-256 для паролей — нет.
- Шифрование: AES-GCM/ChaCha20-Poly1305 через `cipher.NewGCM`/`chacha20poly1305`; `block.Encrypt` (ECB) не использовать; DES/3DES/RC4 — нет. Свежий случайный nonce на каждое шифрование, класть перед шифротекстом; переиспользование nonce ломает и секретность, и аутентификацию. Ротация ключей — envelope encryption. Хеши/HMAC — SHA-256+; RSA ≥ 2048, Ed25519/ECDSA P-256.
- Сравнение секретов/токенов/MAC — constant-time: `subtle.ConstantTimeCompare`, `hmac.Equal`, `bcrypt.CompareHashAndPassword`. `tls.Config{MinVersion: tls.VersionTLS12}`, никогда `InsecureSkipVerify`/`ssh.InsecureIgnoreHostKey` (→ `ssh.FixedHostKey`/known_hosts).
- Секреты не в коде/DSN/`.env` в репозитории; из env/secret manager на старте, ошибка при отсутствии, отдельные на окружение; `.env`, `*.key`, `*.pem`, `*.p12`, `secrets/` — в `.gitignore`.
- Логи: не логировать секреты/персональные данные, не `%+v` целую структуру; чистить control-символы (особенно `\n`) из пользовательского текста — log injection. Третьим сторонам (Sentry/аналитика) — `BeforeSend` для снятия `Authorization`/`Cookie`, внутренние id вместо email/телефона.
- JWT: пинить метод подписи в key func (алгоритм-конфьюжн RS256→HS256), затем `jwt.WithIssuer`, `WithAudience`, `WithExpirationRequired`; access-токены короткоживущие. Идентичность/роль не из `X-Is-Admin`/`X-Forwarded-For`, а из проверенного токена/сессии.
- Rate limit логина, регистрации, сброса пароля, дорогих ручек (`x/time/rate`, лимитер на ключ клиента, вычищать idle-записи).
- Security-заголовки одним middleware: CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, HSTS с `includeSubDomains`, `Referrer-Policy`, `Permissions-Policy`. Cookie: `HttpOnly`, `Secure`, `SameSite` Lax/Strict (`None` — только при кросс-сайте и с `Secure`), короткий `MaxAge`, `__Host-` где можно, очистка на logout, ротация session id на логине.
- Redirect: только относительный путь с одним `/` (не `//`) или allowlist хостов; одной проверки схемы мало. SSRF: только http/https, allowlist хостов, проверять IP на dial-time (`net.Dialer.Control`), блокировать loopback/private/link-local/cloud metadata.
- Файлы: `os.OpenRoot(dir)` (1.24+) + `root.Open`/`Create`; до 1.24 — `filepath.IsLocal` + `Rel` + отказ `..`; `Clean`+`HasPrefix` — дыра (`/data/app2` проходит под `/data/app`); симлинки лексическая проверка не ловит. Архивы: валидировать имена (ZipSlip), отклонять symlink/device, ограничивать распакованный объём; `io.LimitReader` маскирует переполнение под EOF — нужен сентинел или сравнение счётчика.
- Temp-файлы — `os.CreateTemp` (0600), не фиксированный `/tmp/app.tmp`; права 0600 для секретов, 0640 для логов, 0750 для каталогов; никогда 0777/0666.
- Не декодировать недоверенное через `encoding/gob`; в XML отклонять `<!DOCTYPE`/`<!ENTITY`. Арифметика размеров: `rows*cols` переполняется — guard `a > math.MaxInt/b` и max size. Регулярки — с `^...$`, скомпилированные один раз. `unsafe` в приложении — не использовать; гонки ломают проверки авторизации — `-race` в CI.
- Go 1.24+: stdlib `crypto/pbkdf2`, `crypto/hkdf`, `crypto/sha3` предпочтительнее `x/crypto`; своя криптография — нет.
- Typed nil: интерфейс не nil, если тип не nil (`var h *MyHandler; return h`). Из функции с результатом-интерфейсом/`error` возвращать голый `nil`. Запись в nil map паникует (чтение/`len`/`range` — нет); вызов метода на nil-указателе паникует при разыменовании; nil-func паникует — дефолт no-op в конструкторе; send/recv на nil-канале блокируется навсегда.
- Несравнение generic-параметра с nil (`T any`) не компилируется: ограничить указателями или сравнивать с `var zero T`.
- Срезы: `append` может переиспользовать массив (`b := append(a, x)` разделяет память с `a`) — форсить копию `append(a[:len(a):len(a)], x)`. Субслайс держит весь массив — `slices.Clone(data[:64])`. Экспортированный метод возвращает копию (`slices.Clone`, `maps.Clone`; они шаллоу и сохраняют nil как nil).
- Удаление из map во время `range` безопасно; удаление элементов слайса через `append(items[:i], items[i+1:]...)` во время forward-range пропускает элементы — `slices.DeleteFunc` или обход назад. `slices.Equal`/`maps.Equal` вместо `==` (последнее не компилируется).
- Числа: `int32(int64(3_000_000_000))` молча переполняется — проверять `math.MaxInt32`/`MinInt32` перед сужением; целочисленное деление на 0 паникует (float — `Inf`/`NaN`); float через `==` не сравнивать (`0.1+0.2 != 0.3`) — epsilon, `math/big` или целые копейки.
- `defer` в цикле копит открытые файлы/локи — вынести тело в функцию; `defer Close` после проверки ошибки открытия (nil-хендл паникует). Zero value должен быть безопасен (`var mu sync.Mutex`, `var buf bytes.Buffer`), nil-map поле — ленивая инициализация или обязательный конструктор.
- `go.mod` `go`-директива определяет доступность per-iteration loop-переменных (1.22+): до 1.22 — `v := v` или `&items[i]`.

## 13. Refactor, gopls, tooling

- Baseline перед рефакторингом: `go build ./... && go vet ./... && go test ./...` зелёные; покраснело — откатиться к последнему зелёному, не дебажить вперёд. Структурные и поведенческие изменения — в разные коммиты; move и оптимизация — тоже (move доказывается сборкой/тестами, оптимизация — бенчмарками).
- Покрытие — на затрагиваемых функциях, не среднее по проекту; `-covermode=atomic -coverpkg=./... -coverprofile=cover.out` + `go tool cover -func`. Нет тестов — сначала characterization-тесты (фиксируют текущее поведение), до них только rename/inline. Спросить перед: кросс-пакетным переносом, сплитом пакета, изменением экспорта/депрекацией, удалением, новым major, правкой кода без тестов.
- Инструменты — от слабого к сильному: `gopls rename` (отказывает при shadowing/сломе интерфейса — это реальная проблема, не баг), `gopls codeaction -kind=refactor.inline.call -exec -w file:line:col`, extract (`refactor.extract.toNewFile`), затем `gofmt -r`, `eg`, `gopatch`, свой `go/analysis` fixer. `sed`/`perl` для структурных правок Go — никогда. После массовой правки — `goimports -w .`, build, test.
  - `gofmt -r` синтаксический и type-blind: одиночные строчные буквы — wildcard, одинаковые имена в разных пакетах не различает.
  - `eg` type-aware (шаблон `before`/`after`), только выражения, импорты добавляет, но не удаляет → `goimports`.
- gopls rename не видит struct-теги, `text/template`-поля и `reflect`-диспатч: после переименования поля грепнуть старое имя в тегах/шаблонах/строках.
- `gopls` — для смысла (типы, references, implementations), grep — для текста; references видят только текущую build-конфигурацию (GOOS/теги), call hierarchy — только статические вызовы (через func values/интерфейсы не видны); `DO NOT EDIT` файлы code actions не получают; CLI gopls — экспериментальный, команды `-w`/`-d`/`-l`, позиции `file:line:col` или `file:#offset`.
- Перенос типа между пакетами — только alias `type Old = newpkg.New` (без `=` это другой тип и ломает всех); порядок: тип в новом пакете → deprecated alias → миграция вызывающих → удаление alias. Функцию оставить тонкой обёрткой, константу/переменную — переобъявить на новую.
- Deprecate до delete: `// Deprecated: use X instead.` в отдельном релизе; удаление — позже. Аддитивные изменения (новая функция/метод/опциональное поле) — не breaking. v2+ — `/v2` в `module` и в каждом импорте; во время миграции v2 может оборачивать v1. Битая версия — `retract`.
- `go fix ./...` после апгрейда тулчейна; `//go:fix inline` на deprecated-функции инлайнит вызовы. `deadcode ./...` — сильная подсказка, не доказательство (не видит reflection/`go:linkname`/assembly).
- modernize: читать `go`-директиву в `go.mod` и `.modernize` (в проекте — список уже отклонённых предложений, формат: одна строка на пункт) и не повторять их; `modernize`-линтер (v2.6+), `stdversion` vet-проверка (1.27+ сама в `go test`) — хит не глушить, а поднять директиву или гейтить API. Править только код, который и так в работе; широкий свип — отдельной задачей/ворк-деревом; приоритет: safety → читаемость → остальное.
- Проверка пакета без добавления: pkg.go.dev или `godig overview <path> -o md` (версии, импортеры, лицензии, CVE; `imported-by` — сигнал зрелости); `govulncheck` — достижимые пути, `gopls` — локальный резолв; `-o md` и `symbol doc`/`symbol examples` вместо пакетных.
- `go doc` (не `go tool doc`, удалён в 1.26) для локального рендера; в комментариях: примеры с табом, `ExampleXxx` в `_test.go` для проверяемых `go test`; маркетинговые слова и выдуманные обещания убирать, `must`/`should`/`may` сохранять.
- Отладка: `GOTRACEBACK=all` для паник/зависаний; `go test -count=1`, `-run=TestX`, `-count=100 -failfast`, `-shuffle=on`, `-parallel 1` для флейков; `-timeout 10s` дампит все горутины; `go test -race` замедляет ~10× и находит только пройденные пути; race-отчёт читать как два стека (`Write at`/`Previous read`) и искать общую переменную; `dlv test/debug/exec/attach`, сборка с `-gcflags='all=-N -l'`; `GODEBUG=gctrace=1`, `schedtrace=1000,scheddetail=1`; `kill -QUIT <pid>` и `pprof/goroutine?debug=2` для дампа; `fatal error: concurrent map read and map write` не ловится `recover()`; рост `runtime.NumGoroutine()`/`go_goroutines` без трафика — утечка.
