# Rust: точечные правила из community-скиллов

Источник: leonardo-rust-skills, udapy/rust-agentic-skills и др. (MIT).

Дополняет `backend-rust.md`: то, чего там нет или что уточняется. Совпадающее пропущено. Порядок разделов — по частоте ошибок в ревью.

## 1. Ошибки, Result, panic-политика

- Выбор механизма: `Option<T>` — отсутствие нормально (`first()`, `checked_add`); `Result<T, E>` — вызывающему важно, что сломалось; `panic!/assert!/expect("why")` — баг или нарушенный инвариант внутри своего кода.
- Panic — не исключение: нельзя для плохого ввода, нельзя `catch_unwind` как control flow (под `panic = "abort"` не работает, состояние может остаться несогласованным), библиотека не ловит panic и не продолжает после него.
- Где паникующий удобный API оправдан, он парный к fallible (`v[i]`/`v.get(i)`, `new`/`try_new`) и задокументирован в `# Panics`.
- Сообщение каждой намеренной паники содержит значения: `assert!(buf.len() >= HEADER, "buffer too small: {} bytes", buf.len())`, `expect("config is loaded before workers start")`. `expect("reason")` лучше `unwrap()`; не пересказывать условие.
- Запрещён check-then-unwrap: только `if let Some(v) = opt` или `let Some(v) = opt else { return .. }`, никогда `if opt.is_some() { opt.unwrap() }`.
- Lock poisoning фатально: `.lock().expect("lock poisoned")`, не восстанавливать через `into_inner`.
- Публичный тип ошибки библиотеки: реализует `std::error::Error` (значит `Debug`+`Display`), `Send + Sync + 'static`, `source()` для вложенных причин. `()`, `String`, `Box<dyn Error>` — не публичный тип ошибки библиотеки.
- `Display` — lower-case, коротко, без завершающей пунктуации: `"invalid header length"`.
- `From<Upstream>` для `?`; `map_err` только для чужих ошибок или чтобы добавить контекст; `#[source]`/`source()` сохраняют цепочку.
- Две годные формы: enum, одна variant на причину (`thiserror`), или struct на ситуацию с приватным `kind` + `is_xxx()`/аксессоры. Один crate-wide enum со всеми failure modes — нет; детали, которыми вызывающий не может воспользоваться, не выставлять.
- Fallible-функция, потребляющая аргумент, возвращает его внутри ошибки, чтобы можно было retry без клона (`FromUtf8Error::into_bytes`).
- `anyhow::Error`/`eyre` не выходят в публичный API библиотеки. В приложении — один app-level тип, `.context("opening config")`, `main` может возвращать `Result<(), anyhow::Error>`.
- `# Errors` — у любого `Result`, `# Panics` — у любой достижимой паники, `# Safety` — у каждого `unsafe fn`.
- Деструкторы не падают, не паникуют, не блокируют; для падающей уборки — `close(self) -> Result<()>`, `Drop` делает best-effort.

## 2. Лайфтаймы, ownership, borrow checker

- Клон ради того, чтобы borrow checker замолчал, — тихий баг (копия потом не меняется). Порядок попыток: (1) продлить временное именованным `let`/сократить заём блоком; (2) разбить длинное выражение на типизированные промежуточные; (3) вынуть поле из `&mut self` через `mem::take`/`mem::replace`/`Option::take`; (4) разбить большой struct на меньшие — disjoint-займы полей видны внутри функции, но не через вызовы методов; (5) клонировать мелкие иммутабельные осознанно; (6) индексы в владеющий `Vec` или `Rc<RefCell<_>>` с `Weak`-обратными ссылками как последний вариант; self-referential struct не строить.
- Struct владеет данными: `&'a T` в структуре навязывает лайфтайм каждому контейнеру; `String`/`Vec<u8>` внутри обычно проще и не bottleneck.
- Лайфтайм на типе — описательное имя (`'src`, `'conn`); `'_`/`'a` — только в простых функциях.
- Freeze after setup: собрать под `let mut`, затем `let data = data;`.
- Accept the most general borrowed type: `&str` не `&String`, `&[T]` не `&Vec<T>`, `&T` не `&Box<T>`, `Option<&T>` не `&Option<T>`. `impl AsRef<Path/str/[u8]>` — в параметрах, никогда в полях (там `PathBuf`/`String`). Библиотека, которая только итерирует, принимает `impl IntoIterator<Item = T>`; приложению можно `&[T]`.
- Ownership брать только когда нужно, и тогда по значению: `T`, не `&T` + внутренний clone. Read → `&T`, mutate → `&mut T`. Несколько значений — tuple/struct, не out-параметры (исключение — переиспользование буфера вызывающего, как `Read::read`).
- `Rc`, `Arc`, `Box`, `RefCell` — вне публичных сигнатур; shared-сервис делает дешёвый `Clone` через `Arc<Inner>` внутри.
- `Rc`/`Arc`/`RefCell`/`Mutex` — осознанное решение: они переносят проверку с compile time на run time.
- Разбор E0xxx: E0502 — скоуп-блок или клон до мутационного займа; E0382 (use of moved value) — `&x`, `clone()` или `derive(Copy)`; E0597 (does not live long enough) — вернуть owned `String`/`Vec`, поднять хранилище выше скоупа.
- Rust — язык выражений: `let x = if cond { 1 } else { 2 };`, а не `let mut x; if .. { x = .. }`.

## 3. Трейты, generics, dyn

- Trait заводить только для generic programming (`T: Trait`, `impl Trait`, `dyn Trait`) или как extension trait (`FooExt`); не для «организации кода». Essential-функциональность — inherent-методы, trait-impl форвардит на них (вызывающему не нужен импорт).
- Порядок предпочтения: конкретный тип → generics (`T: Trait`, `impl Trait`) → `dyn Trait` (лучше в своей обёртке: `struct DynStore(Arc<dyn Store>)`). Generics дают static dispatch и inline; trait object — гетерогенные коллекции и меньший бинарь.
- Не вкладывать generics в service-level типы: `Service<Backend>` ок, `Service<Backend<Store>>` — нет.
- Associated type — когда у impl ровно один выход (`Iterator`/`Future`/`Deref`); generic-параметр — когда одна реализация на много входов (`Add<f64>` и `Add<Vec2>` сосуществуют). Bound по associated type: `P: Parser<Output = JsonValue>`.
- Object-safety решается сразу: generic-методы и `Self` вне receiver её ломают; такие методы исключать `where Self: Sized`.
- Required-методов минимум, остальное — default-методы поверх них (как `Iterator` из `next`).
- Есть явный receiver — это метод; вычисление без receiver — free function, не `Database::check(params)`; associated fn — для конструкторов.
- Замыкания: самый широкий подходящий bound (`FnOnce` ⊇ `FnMut` ⊇ `Fn`), `Fn*`-bounds предпочтительнее `fn`-указателя, параметр-замыкание последним и не больше одного, возвращать `impl Fn`, не `Box<dyn Fn>`.
- Bounds — на `impl`-блоках, не на определении struct: `#[derive(Clone)] struct Good<T>`, не `struct Bad<T: Clone + Debug>`.
- Coherence: чужой trait на чужом типе — через newtype. Sealed trait: `pub trait TheTrait: private::Sealed`, `mod private { pub trait Sealed {} }`.
- `Deref` только на smart pointers и владеющие коллекции (`Vec<T>` → `[T]`), никогда как наследование. `Deref`/`DerefMut` — не для «базового класса».
- Порядок параметров единый по крейту: call-specific первыми, ubiquitous context (логгер, аллокатор) последними.
- Макрос — последний аргумент: сначала функции, generics, трейты. `macro_rules!` предпочтительнее proc-macro; вход макроса похож на то, что он генерирует; макрос не меняет вид типа и сигнатуру функции.

## 4. API-дизайн (для библиотек строго)

- Граница: библиотека — есть `lib.rs`, `pub` для других крейтов, публикуемый `Cargo.toml`. Для неё API-правила обязательны. Приложение — простота: конкретные типы, `String`/`&str` вместо `impl Into<String>`, `anyhow`-ошибки, `Vec` в возврате, никакой спекулятивной общности. Сказать в отчёте, что предположено.
- Invalid states unrepresentable: enum вместо bool-флагов и комментариев «X значит Y»; newtypes для единиц и ID; fallible-конструктор, который валидирует один раз. Парси в типы на границе, не валидируй повторно (`parse, don't validate`).
- Никаких `bool`-параметров в публичных и шаренных сигнатурах: `Widget::new(Size::Small, Shape::Round)`, не `new(true, false)`; two-variant enum или два метода. Исключение — приватный хелпер в паре строк от вызова.
- `Option` для отсутствия, никогда sentinel `-1`/`""`. Data-carrying enum вместо «поле X значимо только когда Y». Named fields вместо tuple (кроме single-field newtype и совсем локального кода).
- Сильнейшие std-типы: `PathBuf`/`&Path`, `Duration`; `NonZeroU32` внутри, на границе — обычные целые. Независимые флаги — `bitflags`, enum — ровно один выбор.
- Derive сразу: `Debug` на всех публичных (руками — чтобы скрыть секреты), `Clone` (кроме уникальных ресурсов и ключевого материала), `Copy` только мелкие bitwise-copyable, `PartialEq`/`Eq`, `PartialOrd`/`Ord` (не поставлять `PartialOrd` без `Ord` при тотальном порядке), `Hash` согласован с `Eq`, `Default`. `Display` — для того, что читают. `#[must_use]` на чистых функциях и на типах, чьё отбрасывание — баг.
- Ручной `Ord` → руками же `PartialEq`, `PartialOrd`, `Hash` по тем же полям; derived `PartialEq` рядом с custom `Ord` ломает контракт и портит `BTreeMap`/`sort`/`dedup`. В доках — какие поля равенство игнорирует.
- `From`/`TryFrom`, никогда `Into`/`TryInto` напрямую. `FromStr` вместо ad-hoc `from_str`. `FromIterator`/`Extend` на коллекциях, `IntoIterator` для owned и обеих ссылочных форм. Реализовал `len()` — реализуй `is_empty()`. Операторы — только с математическим смыслом.
- Конструкторы: `new` (primary; есть даже при `Default` и согласован с ним), `with_capacity`/`new_with_foo`, `try_new`, `from_foo`. I/O — доменные глаголы (`File::open`, `TcpStream::connect`). До двух опциональных параметров — `new`/`with_a`/`with_b`; дальше или при валидации/сайд-эффектах — builder: `Foo::builder() -> FooBuilder`, сеттеры по имени поля (`timeout(d)`, не `set_timeout`), инfallible, лучше `&mut self -> &mut Self`; `build() -> Result<Foo, Error>` валидирует всё, включая cross-field; builder-методы `#[must_use]`.
- 4+ loose-аргумента — сгруппировать в семантические типы: `Deposit::new(account, amount)`.
- Приватно по умолчанию; поля приватные, кроме passive C-style данных; `pub(crate)`/`pub(super)` до `pub`. Расширить видимость позже — не breaking, сузить — breaking; каждый `pub` — обещание.
- `#[non_exhaustive]` на публичных enum и public-field struct, пересекающих границу крейта, если набор не стабильная онтология; при матчинге — wildcard arm.
- Каждый публичный item — ровно по одному пути. `pub use foo::{A, B};`, без глобов. Не реэкспортировать чужие крейты (кроме umbrella); чужие типы не утекают в API — если тип зависимости обязан появиться, реэкспортировать, чтобы вызывающий назвал ту же версию; `serde`-impl — за фичей `serde`.
- `const fn` — только если функция останется `const`. Не выставлять `ErrorKind`-enum и прочие внутренности, фиксирующие failure modes.
- Библиотека возвращает iterator, не собранный только ради возврата `Vec`: внутренний API — `impl Iterator<Item = T>`, публичный — newtype для стабильности.
- Naming: `UpperCamelCase` типы/трейты/variants, `snake_case` функции/модули, `SCREAMING_SNAKE_CASE` константы, акронимы как слово (`HttpServer`, `Uuid`). Без `get_` (кроме одного очевидного, `Cell::get`); `as_` — free borrow→borrow, `to_` — дорого/аллоцирует, `into_` — consumes; `mut` в порядке типа (`as_mut_slice`). `is_`/`has_`/`can_`/`should_` для bool. `iter`/`iter_mut`/`into_iter` → `Iter`/`IterMut`/`IntoIter`. Ошибки — verb-object-error: `ParseBoolError`, не `BoolParseError`.
- Weasel-суффиксы `Service`/`Manager`/`Factory`/`Helper`/`Util` — заменить конкретным существительным; не повторять имя модуля в типе (`foo::Id`, не `foo::FooId`); фичи — bare-имена (`std`, `serde`, `alloc`, `test-util`), не `use-std`/`no-std`.
- `impl Into<T>`/`impl AsRef<T>` — для гибкости, но не в приложении и не на редко вызываемой библиотечной функции, где это копия на каждый тип аргумента.
- Числа: widening — `From`/`into()`, narrowing — `TryFrom`/`try_into()`, `as` только для проверенного диапазона/указателей; `NaN` в float→int даёт 0, negatives — 0, переполнение saturate. Overflow явный: `checked_`/`saturating_`/`wrapping_`/`overflowing_`. Float сравнивать с допуском, упорядочивать `total_cmp` (не `==`); границы — `clamp`; инвариант ненулевости — `NonZero*`.
- Коллекции: `BTreeMap` для сортировки/диапазонов, `IndexMap` для порядка вставки, `HashMap` для скорости без порядка (его iteration order не должен утекать в вывод/тесты); `VecDeque` для очереди, `LinkedList` не брать; `BinaryHeap` — приоритетная очередь; `HashSet`/`BTreeSet` для membership вместо `Vec::contains`.
- `#[repr(transparent)]` — newtype на FFI-границе; `PhantomData` — тип-отношения без runtime cost; `!` — для функций, которые не возвращаются.

## 5. Clippy-rubric и tooling

- Группы clippy: `correctness` = deny; `suspicious`, `style`, `complexity`, `perf` = warn. Писать один раз в `[lints.clippy]` / `[workspace.lints.clippy]` с `priority = -1` (иначе `lint_groups_priority` и отдельный lint не переопределит группу). CI падает на их warnings; `cargo build` в CI недостаточно.
- `pedantic`, `nursery`, `restriction`, `cargo` по умолчанию выключены и шумны — включать отдельные lint'ы, не группы. Blanket `#![allow(clippy::all)]`/`clippy::correctness` — нет.
- Suppression: `#[expect(clippy::name, reason = "...")]` на самом узком item; `#[allow]` только в generated-коде и выводе макросов. `expect` предупреждает, когда lint перестал срабатывать, — протухшие suppression чистятся.
- `#![deny(warnings)]` в исходниках — никогда: новый тулчейн добавляет warnings и ломает сборку. Deny в CI: `cargo clippy --all-targets --all-features -- -D warnings` или `CARGO_BUILD_WARNINGS=deny` / `build.warnings`.
- `unexpected_cfgs` + объявленный список cfgs — ловит опечатки в feature-gates. `cargo fmt --check` в CI. `cargo doc --no-deps` для библиотек — битые intra-doc links и missing docs.
- `cargo miri test` в CI для каждого крейта с `unsafe`. MSRV: `rust-version` + тест в CI. Feature-комбинации: `cargo hack check --feature-powerset --no-dev-deps`.
- Аудит: `cargo tree --duplicates`, `cargo deny`, `cargo audit`, `cargo udeps`/`cargo machete`; `clippy::cargo` для публикуемых крейтов.
- Dependency cooldown (Rust 1.100, RFC 3923): `[registry] global-min-publish-age = "7 days"` + `[resolver] incompatible-publish-age = "deny"` в `.cargo/config.toml`; обход для security-фикса — `cargo update --config resolver.incompatible-publish-age='"allow"' -p crate` или `--precise`. `Cargo.lock` коммитить для бинарей, `--locked` в CI.
- Документация: `///` на каждом публичном item, `//!` в начале каждого публичного модуля и крейта; первое предложение — одна строка ~15 слов. Секции по порядку: `# Examples`, `# Errors`, `# Panics`, `# Safety`; примеры с `?`, не `unwrap()`, setup скрыт `# `; параметры — прозой, не таблицей. Документировать то, чего не говорит сигнатура (preconditions, side effects, ownership, complexity, why), не пересказывать имя. Связи — ``[`Type`]``; `From<PrivateError> for PublicError` — `#[doc(hidden)]`. `//`-комментарии объясняют why: `// SAFETY:`, `// TODO(issue-123):`, неочевидные константы; никаких design-journal эссе.
- Магическое число → `const` с доком: откуда взято и что затронет изменение.

## 6. Ревью: чеклист и формат отчёта

- Сначала прогнать `cargo fmt --check`, `cargo clippy --all-targets --all-features -- -W clippy::pedantic`, `cargo test`; сверить `edition` и MSRV в `Cargo.toml`. Сырой clippy-вывод не вставлять: повторяющиеся warnings — один finding, неважные pedantic пропустить. Нет тулчейна — сказать это и ревьюить чтением.
- Приоритет проверок: correctness/soundness → ошибки → API (строго для библиотек) → идиомы → доки/тесты.
- Soundness: `unsafe` без `// SAFETY:`, `transmute` для enum/лайфтаймов, `unsafe impl Send/Sync` ради затыкания компилятора, safe-функция, из которой безопасными вызовами достижим UB (unsound).
- Panic на достижимом пути: `unwrap`, `expect`, индексация, `as`-каст с wrap, integer overflow — везде, куда доходит внешний ввод.
- Контракты трейтов: ручной `Ord` + derived `PartialEq`; `Hash`, не согласованный с `Eq` — тихо портит `BTreeMap`/`HashMap`/`sort`/`dedup`.
- Lock hazards: `MutexGuard` через `.await` или возвращённый наружу; пользовательский колбэк под локом; poisoned lock, восстановленный через `into_inner`. Деструкторы, которые падают, паникуют или блокируют.
- Ошибки: `()`/`String`/`Box<dyn Error>` как публичный тип ошибки библиотеки, enum без `Display`/`std::error::Error`, `anyhow::Error` в публичном API; `map_err(|_| ...)`, отсутствие `source()`, сообщение без пути/строки/значения; panic для ожидаемой ошибки; `catch_unwind` как control flow.
- API: `&String`/`&Vec<T>`/`&Box<T>` в параметрах, `bool`-параметр, ownership взят и потом клонирован (или заём склонирован для получения ownership), `impl Into<T>` в приложении, `Rc`/`RefCell`/`Arc` в подписях, чужие типы в API, публичные поля, отсутствие `Default` рядом с `new()`, отсутствие `FromStr` вместо `from_str`, `Debug`/`Display` не там, где нужно, enum/struct без `#[non_exhaustive]`, незапечатанный trait.
- Идиомы: клон ради borrow checker, `match`/комбинаторы не по делу, `+` для сборки строк, `HashMap`-порядок в выводе/тестах, `#![deny(warnings)]`, `#[allow]` без причины, glob-импорт чужих крейтов (prelude фреймворка — можно), `get_`-геттеры, `Manager`/`Service`/`Util`.
- Формат отчёта: `# Rust review: <what>`; абзац — что делает код, library/application, вердикт, главный фикс, запускались ли clippy/тесты; затем `## Must fix`, `## Should fix`, `## Consider`, `## What's already good` (2–4 конкретных пункта, обязателен).
- Finding: `### N. <Short title> (\`src/file.rs:42\`)`, `**Rule:**` с проверяемым источником (`C-GOOD-ERR`, номер Effective Rust, `M-PANIC-ON-BUG`, имя clippy lint, Google Rust Style Guide), `**Problem:**` — что не так и последствие, `**Fix:**` — минимальный код только по изменённым строкам.
- Сортировка: Must fix = баг, дыра soundness, достижимая паника или API-ошибка, которая станет breaking после публикации; Should fix = работает, но нарушение с реальной ценой (хуже сообщения, сложнее тесты, непонятный API); Consider = стиль, имена, полировка.
- Повторы группировать: один finding на «восемь `unwrap()` на parse» со списком строк. Локация `file:line` в каждом finding, `whole file` — если места нет.
- Уважать намерение: описанное в доке/README или комментарии поведение — Consider с trade-off, не Must fix. Пропорционально: 5–10 findings на короткий файл, не прятать настоящий баг среди стилевых придирок. Ревью — не переписывание: код правится, только если попросили.
- Нет `[lints]`-таблицы в проекте — предложить `lints/lints.toml` + `lints/clippy.toml` (BeautifulRust; suppression-линты требуют `rust-version` 1.81+) и назвать 2–3 finding'а, которые она поймала бы.

## 7. Портирование и миграция

- Цель — Rust, который написал бы rust-разработчик для той же задачи, с тем же наблюдаемым поведением. Построчная транслитерация (C в Rust-синтаксисе, Python с `Box<dyn Any>`) компилируется, но тянет все проблемы оригинала плюс borrow checker. Портировать поведение, не структуру.
- До кода: прочитать код, тесты и вызывающих; выписать наблюдаемое поведение — публичные функции, входы, выходы, все способы упасть. Тихие места, где порты ломаются: порядок результатов, разрешение равенств, пустой вход, пробелы и регистр, пределы int, что ошибка, а что допустимый краевой случай.
- Отметить incidental — то, что существует только из-за языка: ручное управление памятью, out-параметры, `NULL`-возвраты, глобальное состояние, фиксированные буферы, класс-группировка функций, `isinstance`-проверки. В Rust это не переносится.
- Баг или неоднозначность оригинала: сохранить поведение, отметить в porting notes, решает пользователь. Порт — не место для тихого исправления.
- Сначала портировать тесты: один Rust-тест на оригинальный, имя маппится обратно. Тесты — определение «того же поведения». Тестов нет — characterization-тесты по списку поведения.
- Публичные типы и сигнатуры проектировать из списка поведения, не из формы оригинала, и реализовывать против портированных тестов.
- C/C++: `malloc/free`, `new/delete`, `create/destroy` → owned types (`String`, `Vec`, `Box`) + `Drop`; `NULL` → `Option`; коды ошибок/`errno` → `Result<T, E>` с enum, одна variant на код, `Display` + `std::error::Error`; out-параметры → значения (`Ok` или variant); флаговые битмаски → options-struct с `Default` или `bitflags`, не raw `u32`; `char *` + длина, `strcmp`/`strcasecmp` → `&str`/`String`, `==`, `eq_ignore_ascii_case`; указатель + count → slices/итераторы; фиксированные буферы и их усечение → growable (лимит дропать, если он не является поведением); `#define`/макросы → `const`/enum/функции; глобальный mutable state → struct у вызывающего; `strtol` → `str::parse` с маппингом ошибки. `unsafe` и сырые указатели — только для FFI.
- Python: иерархия исключений → один error enum (или по области), variant на класс, атрибуты исключения → поля variant; `None` → `Option`; строки как закрытое множество → enum с `FromStr`/`Display`; dict/классы-записи → structs с именованными полями; гарантированный порядок `dict` → `Vec`/ordered map, если порядок наблюдаем (обычный `HashMap` молча меняет вывод); duck typing/`isinstance` → traits/enums; неограниченный `int` → размерный int + `checked_*`; `sorted(key=)` → `sort_by_key`/`sort_by` (оба стабильны); `splitlines`/`strip`/`isalnum` → `lines`/`trim`/`char::is_alphanumeric` с проверкой `\r\n`, Unicode, пустых строк.
- Go: `(value, error)` → `Result`, `nil` → `Option`, интерфейсы → traits, горутины/каналы → потоки + `std::sync::mpsc` или async-задачи, по потребности оригинала. JS/TS: `null`/`undefined` → `Option`, throw → `Result`, plain objects → structs, числа → размерный int или `f64` осознанно.
- Не переписывать рантайм исходного языка: `str::lines`, `str::trim`, `str::parse`, `char`-методы, а не копии `splitlines`/`strip`/`int()`/`repr()` или `isspace`/`strtol`. Различия только на экзотике (Unicode-цифры, не-ASCII пробелы, неограниченные int) — в porting notes, не в коде; compatibility-shim — только если пользователь сказал, что такие входы бывают.
- Не растить API: только публичная поверхность оригинала плюс ожидаемые std-трейты (`Debug`, `Clone`, `Display`, `Error`, `FromStr`, `Default`, `IntoIterator` для коллекций). Builders, `Index`, `FromIterator`, `Extend`, свои iterator-типы — только если это нужно вызывающим оригинала.
- Алгоритм не менять, если он не сломан; заменить только под реальную проблему (квадратичность на реалистичном входе) и сказать в notes.
- Размер порта: считать строки кода без тестов, комментариев и доков. C/C++ ≈ размер оригинала; Python/JS ≈ 2–3× (типы, error enums, их impls). Сильно больше — сработали привычки выше.
- Дифференциальное тестирование: несколько десятков реалистичных и краевых входов; fuzz на миллионы находит экзотические расхождения, которым место в notes.
- Verify: `cargo build`, `cargo test`, `cargo clippy --all-targets -- -D warnings`; все портированные тесты зелёные; если тесты оригинала запускаемы — прогнать и сравнить на тех же входах.
- `PORTING.md` рядом с кодом: API mapping (таблица оригинал → Rust), test mapping, deliberate differences (что теперь ведёт себя иначе и почему: исчез OOM, снят лимит буфера, экзотика std), preserved quirks (чтобы никто не «починил» случайно), verification (команды и результат либо «не смог запустить»).
- Рефакторинг/миграция чужого кода: чинить все запахи, о которых просьба, а не только дешёвые (clone ради borrow checker, `&String`/`&Vec<T>`, `unwrap` на fallible, `Rc<RefCell<_>>` в подписях, `get_`, `bool`-параметр, `+` со строками, `#![deny(warnings)]`, ошибка без `Error`, недетерминированный `HashMap`-порядок в выводе). Публичное поведение сохранять, если это не цель: panic → `Err` — то, что ждут вызывающие; удалить variant/derive или сменить аргументы конструктора — нет (показать before/after и почему). Непонятные квирки сохранять и помечать. Нет тестов — сначала характеристические тесты.
- Semver breaking: удаление/переименование публичного item, новая variant у не-`#[non_exhaustive]` enum, новое поле у публично конструируемой struct, новый trait bound, потеря object-safety. Депрекейт в minor до удаления в major; аддитивные изменения не breaking.

## 8. Async и конкурентность — уточнения

- Публичные типы и их futures — `Send` (и обычно `Sync`); фиксировать compile-time проверкой `const _: () = { const fn assert_send<T: Send>() {} assert_send::<MyClient>(); };`. `Rc` или заём `RefCell` через `.await` делают future `!Send`.
- Lok: держать данные со связанными инвариантами под одним локом; секция — несколько строк; под локом не вызывать пользовательские колбэки; не возвращать `MutexGuard` из публичного метода; паттерн — взять нужное, отпустить, сделать async-работу, коротко взять снова.
- Message passing (каналы) предпочтительнее shared state; `Arc<Mutex<_>>` — не дефолт.
- Писать `async fn`, не `fn -> impl Future` (исключения: трейты; hot path, где setup должен пройти вне async-блока). Native `async fn` в трейтах (1.75) вместо `async_trait`; `AsyncFn`/`AsyncFnMut`/`AsyncFnOnce` вместо `F: Fn() -> Fut, Fut: Future`.
- Долгий CPU в async: `yield_now().await` каждые десятки микросекунд или `spawn_blocking`; CPU-цикл без yield-точек голодает другие задачи.
- Библиотека не спавнит сырые потоки и не предполагает runtime: принимает executor/spawn-функцию/`impl AsyncRead`/`impl Read` от вызывающего.
- `tokio::fs` вместо `std::fs` в async; `JoinSet` для динамических наборов задач; `CancellationToken` для graceful shutdown; `join!`/`try_join!` для независимых futures; `select!` только с cancellation-safe ветками (`recv` vs `read_exact`); `Arc`-хендл клонировать до `move` в задачу, не содержимое.
- Каналы: bounded для backpressure; `mpsc` — очереди между задачами, `broadcast` — pub/sub всем подписчикам, `watch` — последнее значение, `oneshot` — request-response.
- Размер futures на hot path отслеживать; крупные значения убирать из state machine.
- Атомики: weakest correct ordering; `thread_local!` с `Cell`/`RefCell` вместо `static mut`; `std::thread::scope` для займа стековых данных между потоками; rayon `par_iter()` — только CPU-bound.
- Real-time/FFI-callback (аудио-колбэк Makepad и подобное): только атомики (`Relaxed` для скалярной метрики), без локов и аллокаций; наружу — через атомик/канал в обычный поток.

## 9. Крейты, модули, тесты, архитектура

- Маленькие одноцелевые крейты в плоском `crates/`-workspace; крейт не вкладывать в `src/` другого. Версии и линты — `[workspace.dependencies]` / `[workspace.lints]`.
- Leaf-модуль по главному item (`Foo` → `foo.rs`); не-leaf — только `mod` и реэкспорты. Essential items — в корне крейта, остальное по use-case (`account`, `network`), не по виду (`traits`, `errors`). Свой prelude: BeautifulRust — не делать, leonardo (`proj-prelude-module`) — делать для крейтов с кучей общих импортов; выбрать позицию на проект.
- `main.rs` минимален, логика в `lib.rs`; несколько бинарей — `src/bin/`. Никакого кода до `main()` (`ctor`-крейты). Unstable-фичи на stable не использовать.
- Каждая зависимость стоит compile time, размера бинаря и supply-chain риска (включая `build.rs` и proc-macro). Версии-диапазоны `"1"`, `"1.4"`, не `"*"` и не ненужный `"="`.
- Фичи аддитивные, bare-именами; не гейтить поля struct и trait-методы; фича не может удалять или менять публичный item. Моки и фейки — за `test-util`.
- `build.rs` минимальный, детерминированный, идемпотентный.
- Unit-тесты — `#[cfg(test)] mod tests { use super::*; }` для приватных внутренностей; integration — в `tests/` для публичного API (предпочитать это место, если годится и то и другое). Doc-примеры — тоже тесты.
- Тестировать наблюдаемое поведение и свойства (монотонность, round-trip, идемпотентность), не пересказ констант и не зеркальные ветки кода.
- Багфикс — сначала падающий тест. Покрывать комбинации фич и платформенные ветки. Assertions с контекстом: `assert_eq!(got, want, "input {input:?}")`.
- Всё, что делает I/O, время, случайность, сеть, должно мокаться: `new_mocked() -> (Self, MockCtrl)` за `test-util`, а не `Default`, который ходит в I/O. Traits для зависимостей — шов для `mockall`; RAII-фикстуры через `Drop`; `#[should_panic]` для проверяемой паники; snapshot (`insta`) для сложного/сериализованного вывода.
- Fuzz парсеров недоверенного ввода (`cargo fuzz`); benchmark `criterion`/`divan` + `std::hint::black_box`; Miri по `unsafe`; Loom по lock-free; trybuild для ошибок макросов.
- Архитектура: выбрать модель владения состоянием до именования модулей. Core без IO, OS-хендлов, клиентов провайдеров и чтения env. Lifecycle, scheduling, backpressure, cancellation, shutdown — видимы. Ошибки конвертируются только на явных границах; warn + тихий fallback для видимого пользователю поведения — нет. Наблюдаемость — часть архитектуры (метрики, логи, глубина очередей читаемы снаружи). Тесты должны прогонять ядро без полного platform stack.
- Крейт делить, только когда граница стабильна, переиспользуема, независимо тестируема или изолирует дорогую зависимость/сайд-эффект. Trait-протоколы проектировать до derive-макросов: макрос — слой адопции, не архитектура.
- Сериализация: маленький trait-протокол между структурами данных и форматами; derive — адопция, ручные impl остаются возможны; тестировать через format-independent токены/фейковые адаптеры.
- Observability: `tracing` вместо `println!`/`log`; библиотека эмитит spans/events и никогда не ставит subscriber; структурированные поля вместо интерполяции в строку сообщения; `#[tracing::instrument]` (секреты — `skip(...)`); фильтр через `EnvFilter`/`RUST_LOG`; ошибку логировать с полной цепочкой и ровно один раз; секреты и PII — не в лог; на hot path без аллокации на событие и без события на каждый элемент внутреннего цикла.
- CLI: схема, парсинг, форматирование ошибок и бизнес-операция раздельны; команда парсит флаги, грузит конфиг, зовёт core, отчитывается; integration-тесты гоняют реальный бинарь, когда важно поведение CLI.
- Perf по порядку: `Vec::with_capacity`/`collect` вместо push-циклов; переиспользование буфера вызывающего (`read_into`); `Box<[T]>`/`Box<str>`/`Arc<str>` для долгоживущих иммутабельных; `shrink_to_fit`; быстрый хешер (`foldhash`, `FxHash`) только для доверенных ключей; батчинг вместо лока на элемент; `#[global_allocator]` (`mimalloc`) — если бенчмарк улучшился. `#[cold] #[inline(never)]` на error/panic/fallback-пути, `#[inline(always)]` — только для доказанного профилем hot path. LTO, `codegen-units = 1`, PGO, `target-cpu=native` — в релиз-профиле; сначала профиль на реалистичной нагрузке, потом оптимизация измеренного места.
