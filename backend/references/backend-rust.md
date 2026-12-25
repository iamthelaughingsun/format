# Backend: Rust

Rust-профиль для backend и tooling-кода: идиомы, gates, ревью-чеклист, экосистема.

## Gates (до любых выводов)

1. **Cargo.toml прочитан:** `edition`, `rust-version` (MSRV), зависимости и features. Edition 2024 требует MSRV 1.85+; без прочитанного edition не ссылаться на edition-specific правила.
2. **Clippy чистый:** `cargo clippy --all-targets --all-features -- -D warnings` → exit 0.
3. **Компилятор:** `cargo check --all-targets`. Не оформлять как finding то, что уже показывают компилятор или clippy — автор должен сначала починить их.
4. **Performance claim:** только с before/after на одном профиле, одном инструменте и одной метрике (`ns/iter`, allocations, flamegraph). Иначе явно: «не заявляю performance delta».
5. **Docs:** `cargo doc --no-deps` проходит; при `#![deny(missing_docs)]` нет новых missing-doc.
6. **Expanded read:** перед Major/Critical прочитать полную функцию, `unsafe`-блок или `impl`, а не только дифф-хунк.

## Идиомы

- Borrow by default; `&str`/`&[T]` в параметрах, `impl AsRef<T>`/`Into<T>` для гибкости, `Cow` при неоднозначном ownership.
- `LazyLock`/`OnceLock` вместо `once_cell`/`lazy_static` (MSRV ≥ 1.80).
- Drop guards: `let _guard = ...`, никогда `let _ = ...` (второй дропается сразу).
- Extension traits только для чужих типов; index pointers (`slotmap::DefaultKey`) для циклических графов без unsafe.
- Итераторы вместо индексных циклов; без преждевременного `.collect()`; `.sum()` вместо `.fold()`; `_or_else`-варианты, если fallback аллоцирует.
- `Copy` для типов ≤ 24 байт со всеми Copy-полями.
- Crate prelude: каждое добавление считается semver-minor (RFC 1105).
- **Edition 2024:** RPIT захватывает все лайфтаймы → `+ use<'a, T>` для точного захвата; временные в `if let` дропаются перед `else`, но живут в `then`; `gen` → `r#gen`; `!` fallback изменился; `Box<[T]>: IntoIterator`; `unsafe extern "C" {}`; `#[unsafe(no_mangle)]`; `unsafe_op_in_unsafe_fn` — warn по умолчанию.

## Обработка ошибок

- `Result` для восстановимых ошибок; `panic!`/`unwrap`/`expect` только в тестах, примерах или доказанно безопасных местах.
- `thiserror` в библиотеках (enum, который матчат), `anyhow` в бинарях/CLI, `eyre` при кастомном reporter. `anyhow::Error` не выходит в публичном API библиотеки.
- `?` с `From`/`map_err`; `let-else` для раннего возврата; `inspect_err` для лога, `map_err` для трансформации.
- Варианты ошибок достаточно конкретные, чтобы вызывающий мог действовать.

## Cargo и workspace

- `dep:`-синтаксис для optional-зависимостей, чтобы имена не протекали в публичный feature namespace.
- Features аддитивные: проверять комбинации `cargo hack check --feature-powerset --no-dev-deps`, MSRV — `cargo +nightly update -Z minimal-versions && cargo check`.
- `[target.'cfg(feature = "...")'.dependencies]` молча игнорируется (резолв раньше features) → `optional = true` + `[features]`.
- Workspace `path` без `version` → у потребителя может резолвиться crates.io-версия и получится другой тип. Писать `{ path = "../foo", version = "..." }`.
- `cargo-deny` в CI (лицензии, advisories, дубли), `cargo-machete` для неиспользуемых зависимостей.
- Clippy: `[workspace.lints.clippy]`, приоритеты групп `priority = -1`, `#[expect(...)]` вместо `#[allow]`, обоснование рядом с suppression.
- Ускорение debug-сборки: `[profile.dev.package.<slow-dep>] opt-level = 3`.

## Ревью-чеклист

### Ownership и borrowing

- Нет `.clone()` ради обхода borrow checker и клонов в цикле (лучше `.cloned()`/`.copied()`).
- Лайфтаймы не шире нужного (`'static` только когда правда надо).
- Внутренняя мутабельность (`Cell`/`RefCell`/`Mutex`) только при реальной shared-мутации.
- Нет use-after-move и висячих ссылок.

### Traits и интерфейс

- Трейты минимальные и связные; новые трейты поставляются с blanket impls для `&T`, `&mut T`, `Box<T>`.
- `IntoIterator` для `&Self` и `&mut Self`, а не только `Self`.
- `Deref` только для прозрачного форвардинга, не как «наследование».
- Fallible cleanup — явный `close()`/`shutdown() -> Result`; `Drop` только best-effort. Никакого `block_on`/нового runtime в `Drop`.
- `Send + Sync` проверены для шаренных типов; `fn is_normal<T: Sized + Send + Sync + Unpin>() {}` как compile-time тест на auto-trait регрессии.
- Реэкспорт чужих типов в публичном API помечен: мажор зависимости становится breaking change.
- Геттеры `fn name(&self)`, не `get_name`; `as_*` дешёвый ref→ref, `to_*` может аллоцировать, `into_*` consumes.
- `#[diagnostic::on_unimplemented]` на сложных публичных трейтах.

### Unsafe

- У каждого `unsafe`-блока safety-комментарий с инвариантами; блок минимальный.
- Инварианты держит окружающий безопасный код; нет UB (null deref, data race, invalid access).
- `unsafe impl Send/Sync` сопровождается комментарием с инвариантом.
- Edition 2024: явные `unsafe {}` внутри `unsafe fn`.

### Concurrency

- Каждая атомарная операция привязана к named happens-before edge (`Release` публикует, `Acquire` наблюдает).
- `SeqCst` не по умолчанию; `Relaxed` не используется для публикации неатомарных данных.
- `compare_exchange_weak` в retry-циклах; spinlock со `spin_loop()`, backoff и `yield_now()`.
- `Arc`-циклы разорваны `Weak`; hand-rolled lock-free примитивы имеют `#[cfg(loom)]` и Miri-тесты.
- `MutexGuard` не живёт через `.await` (или `tokio::sync::Mutex`).
- Горячие атомики на одной cache line → `CachePadded`/`#[repr(align(64))]`.
- Модель конкурентности названа: shared memory / worker pool / actor; очереди bounded с backpressure.

### Async (tokio)

- Runtime model назван: `multi_thread`, `current_thread`, tests-only или нет своего runtime.
- Blocking inventory проверен: `std::fs`/`std::net` без async-обёрток, `thread::sleep`, тяжёлый CPU в `async fn` → `spawn_blocking`.
- `JoinHandle` не теряется; `spawn` только для `'static`-задач.
- Каналы: правильный тип (`mpsc`/`oneshot`/`watch`/`broadcast`), backpressure.
- Отмена: `Drop` = cancel; cancel-safety публичных `async fn` задокументирована (`recv` vs `read_exact`).
- Таймеры через `tokio::time`, не `sleep` без таймаута.

### Axum

- Версия зафиксирована: 0.7 (`/:id`, `#[async_trait]`) vs 0.8+ (`/{id}`, `/{*rest}`, без async_trait у `FromRequest`).
- Порядок extractors: `FromRequestParts` до `FromRequest`; body-extractor один и последним.
- State через `State<T>`, не глобалы.
- Порядок middleware: onion-модель, `layer` вокруг `route_layer` осознанно.
- Ошибки хендлера не утекают сырыми в клиента — `IntoResponse` с маппингом.

### Serde

- Derive и атрибуты (`rename`, `skip`, `default`) осознанно, а не копипастой.
- Enum representation выбрана явно: externally / internally / adjacently / untagged. `untagged` ловит неоднозначности; `flatten` несовместим с `deny_unknown_fields`.
- `bincode` несовместим с `untagged`/`flatten`.
- serde-типы согласованы с sqlx-типами (одинаковое поле не парсится двумя разными способами).

### SQLx

- `query!` (compile-time) vs `query()`: тип проверен или осознанно динамический.
- Offline mode: `.sqlx/` и `DATABASE_URL` в контексте; без них claim о проверке не делается.
- Pool: `max_connections`, `acquire_timeout`, `idle_timeout` заданы.
- Транзакции: `begin` → `commit`, при ошибке явный rollback (drop тоже rollback, но не полагаться слепо).
- Migration'ы упорядочены, идемпотентны, не переписаны задним числом.

### Macros

- Читать полное определение макроса, а не call sites.
- Гигиена: типы/модули/функции в `macro_rules!` НЕ гигиеничны; `$crate` для экспортируемых макросов; `::core::`/`::alloc::` только для `no_std`.
- Fragment-типы соответствуют входу (`expr` vs `tt` vs `ident`).
- Proc-macro: `syn` с минимальными features, `syn::Error::new_spanned` + combine, trybuild UI-тесты.

### FFI

- `repr(C)` только у типов, реально пересекающих границу (или `repr(transparent)`-обёртка); opaque pointers не требуют layout-гарантий.
- `// SAFETY:` у вызовов; ownership передан однозначно (`Box::into_raw`/`from_raw` парами).
- `CString` живёт дольше указателя, переданного в C.
- Callback не паникует через FFI (`catch_unwind` на границе).
- `build.rs`/bindgen-контекст прочитан до выводов.

## Severity

- **Critical (block merge):** unsound unsafe/UB, use-after-free, `unwrap` на внешних данных в проде, data race, неверный memory ordering, гейтящий другие данные, утечка через `Arc`-цикл без `Weak`.
- **Major:** ошибка без контекста на границе модуля, `.clone()` маскирует ownership-проблему в hot path, отсутствие `Send`/`Sync` у шаренных типов, `panic!` для восстановимой ошибки в библиотеке, overly broad `'static`.
- **Minor:** нет доков на `pub`, `String` вместо `&str`, отсутствующие derives, неиспользуемые features, неоптимальные цепочки итераторов.
- **Informational:** newtype-советы, рефакторинг трейтов, перформанс без измерения, `#[must_use]`/`#[non_exhaustive]`.

Формат finding'а: `[FILE:LINE] ISSUE_TITLE`, строка `Severity: Critical | Major | Minor | Informational`, одно-два предложения почему важно.

## Valid patterns (не флагать)

`.clone()` в тестах; `unwrap()` в тестах/примерах; `Box<dyn Error>` в простых бинарях; `String`-поля структур; `#[allow(dead_code)]` в разработке; `todo!()`/`unimplemented!()` в активной разработке; `.expect("reason")`; `use super::*` в тестах; type alias для `Result`; `impl Trait` в возврате; turbofish; `_`-префикс; `#[expect(clippy::...)]` с обоснованием; `Arc::clone(&arc)`; `std::sync::Mutex` для коротких секций в async; `for`-цикл при early exit; `async fn` в trait (1.75+); `LazyLock`/`LazyCell`; `+ use<'a, T>`.

## Тестирование

- Edition записан до любых 2024-специфичных findings: не 2024 → максимум Informational.
- Unit: `rstest`, snapshot-тесты, doc tests (`cargo test --doc`; nextest их пропускает), `LazyLock`-фикстуры, `#[expect]` вместо `#[allow]`.
- Integration: `#[tokio::test]`, test DB на транзакции-откате, native `async fn` моки только если не нужен `dyn Trait`.
- Advanced: proptest/fuzz, Miri для UB, Loom для interleavings, trybuild для ошибок макросов, criterion с сохранённым baseline и `black_box`.
- Assertions: не `assert!(x == y)` без сообщения; проверять error path, не только happy path; snapshot'ы не «обновляй и забудь».

## Глубокий чеклист

### Ошибки

- `unwrap`/`expect` в проде, кроме доказанно безопасных мест;
- ошибка без контекста;
- stringly-typed ошибки вместо enum;
- `panic!` для восстановимой ошибки;
- проглоченная ошибка.

### Unsafe

- safety-комментарий по шаблону: инвариант, кто его держит, почему блок корректен;
- минимальный `unsafe`-блок, а не весь метод;
- panic safety при работе с `MaybeUninit`;
- soundness: validity vs safety, provenance, aliasing, drop, unwind;
- выбран правильный тип указателя (`&`, `&mut`, `*const`, `*mut`, `NonNull`).

### Async и конкурентность

- блокирующий вызов в async-контексте;
- удержание лока через `.await`;
- `std::sync::Mutex` в async, когда guard живёт через await;
- `tokio::spawn` без `JoinHandle` (потерянные ошибки);
- отсутствие cancel-safety у публичного `async fn`;
- нарушенные `Send`/`Sync` bounds.

### Атомики и memory ordering

- `Relaxed` не публикует и не наблюдает неатомарные данные;
- `Acquire`/`Release` — пара на одном атомике; `AcqRel` только для RMW; `SeqCst` только для единого глобального порядка нескольких атомиков;
- тип ловит `store(Acquire)`/`load(Release)`, но не ловит `Relaxed` там, где нужна пара.

### Layout и repr

- `repr(C)` только на FFI-границе; `repr(Rust)` по умолчанию; `repr(transparent)` для newtype;
- переусердствование с repr ломает оптимизации;
- `PhantomData` для владения и вариантности;
- static dispatch по умолчанию, `dyn` для гетерогенных коллекций и границ.

### Lifetime variance

- `&mut T` инвариантен по `T`;
- `Cell<&'a T>` инвариантен по `'a`;
- `'static` ≠ «живёт вечно»;
- учитывать `Drop` при лайфтаймах.

### Lock-free

- false sharing и выравнивание;
- drop safety и panic safety;
- ABA-проблема и её митигации;
- `Condvar`: spurious wakeups обрабатываются в цикле.
