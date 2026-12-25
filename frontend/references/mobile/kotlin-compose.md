# Kotlin / Android / Compose: правила, производительность, футганы

Источник: chrisbanes/skills, Kotlin/kotlin-agent-skills, maxrave-dev/kotlin-footguns, aldefy/compose-skill, skydoves/compose-performance-skills, new-silvermoon/awesome-android-agent-skills.

## Язык Kotlin: что проверять в ревью

- `val` по умолчанию; `var` — только у реально меняющегося поля. `var` в data class делает тип нестабильным для Compose: компилятор не может доказать неизменность.
- Не-null по проекту: `Objects.requireNonNull` из Java → non-null тип Kotlin; проверка в рантайме заменяется системой типов.
- Модели: `data class` для значений; `sealed interface`/`sealed class` для закрытых иерархий (`UiState.Loading/Success/Error`, `data object`, `data class`), `when (val state = uiState)` — захват в `val` для безопасного smart cast (прямой `is`-check + `as` ломается при смене состояния).
- Generic `sealed interface` не имеет `sealedType()` в Swift-экспорте → делать non-generic или `sealed class`, либо работать через `as?`-касты.
- `value class` для одно-field обёрток (bitmask флагов, id): allocation-free, методы `contains`/`containsAny`, константы флагов держать рядом с типом; в Swift value class — обёртка (`.value`), не сырое значение.
- `inline fun <reified T>` — для удобных API (`mock<Foo>()`, `assertFailsWith<E>()`); в Swift не экспортируется → нужен overload с `KClass<T>`.
- Коллизия erased overloads (extension-функции, различающиеся только type argument) → `@JvmName` на одной; переименование Kotlin-функции не требуется.
- `@RequiresOptIn` (compiler-enforced) и restricted marker (`@RestrictedTo`) — разные вещи; не добавлять `@OptIn`/`@Suppress` на API, который компилируется без него. `@OptIn` нужен только для реально opt-in API.
- `Char`-литерал с combining mark (деванагари и т.п.) — это 2 `Char`, `'x'` не компилируется: такие таблицы ключевать по строке/коду, не по `Char`.
- Строковые ресурсы KMP принимают только позиционные placeholder'ы: флаги, ширина, округление, единицы — в коде; в ресурс попадают уже готовые куски. Названия месяцев не брать из констант date-time библиотеки.
- `expect/actual`: для capability использовать `@Composable expect fun` (измерение, эффект с undo, подписка как state); заглушка обязана возвращать корректное нейтральное значение — no-op actual это баг, а не «предел платформы».
- Делегирование свойств в Compose: `by remember { mutableStateOf(...) }` (нужны импорты `getValue`/`setValue`), `by collectAsStateWithLifecycle()`, `by animate*AsState`, `by remember { derivedStateOf { ... } }`.
- Scope-функции — локальный сахар: `apply` для конфигурации объекта, `let` для nullable/узкой области; не вкладывать `run`/`let`/`also` друг в друга ради «цепочки». Для Modifier правило источника: одна fluent-цепочка, 3+ вызова — по строке, неразветвлённая.
- Коллекции: `List/Set/Map` — нестабильные интерфейсы; для стабильности `kotlinx.collections.immutable` (`ImmutableList`, `persistentListOf()`, `.toImmutableList()`). В 0.5.x copy-методы переименованы по KEEP-0459: `add→adding`, `removeAt→removingAt`, `set→replacingAt`, `put→putting`, `clear→cleared`.
- Пустой sentinel-инстанс (`EMPTY`) на companion — только если с ним едет предикат «пусто» и он не попадает в персистентность и в списки.
- Мультиплатформенные данные: конвертеры timestamp/локального времени — только через тип, который понимает конвертер; арифметику и бакетирование по локальному времени делать в коде, не в SQL.

## Корутины и Flow

- Structured concurrency: никакого `GlobalScope`; для работы вне scope — инжектированный `applicationScope`.
- Диспетчер инжектировать в конструктор (`ioDispatcher: CoroutineDispatcher = Dispatchers.IO`), не хардкодить `Dispatchers.IO` внутри; suspend-функции data/domain — main-safe (`withContext(dispatcher)` внутри).
- Одноразовые вызовы — `suspend`, изменения данных — `Flow`; ViewModel вызывает с Main, не блокируя UI.
- В View: `lifecycleScope.launch { repeatOnLifecycle(Lifecycle.State.STARTED) { ... } }`; `launchWhenStarted` — устаревший и небезопасный. В Compose: `collectAsStateWithLifecycle()` (нужен `androidx.lifecycle:lifecycle-runtime-compose`), при cold `Flow`/`SharedFlow` — с `initialValue`.
- `viewModelScope` — для работы VM; `ViewModel` не отдаёт наружу suspend-функции, только `StateFlow`/`SharedFlow`.
- `MutableStateFlow` наружу не отдавать: `asStateFlow()`. Upcast `val x: StateFlow<T> = _x` отдаёт тот же объект — получатель может кастить обратно и писать. `val x get() = _x` — третья форма, для `var`-поля даёт разные инстансы.
- `StateFlow` — один слот (conflation): если callback пишет его несколько раз за событие, порядок записи становится вопросом корректности, коллектор увидит только последнюю. Писать один раз в конце, значение должно соответствовать аргументу; перечислять всех писателей (`_state.value`/`_state.update`), включая helper'ы вида `stopX`.
- Холодный источник → горячий: `.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), initial)`; не `Eagerly`/без share, если нужна экономия при уходе последнего коллектора.
- Переподписка по ключу: `flatMapLatest`, затем `distinctUntilChangedBy`/`distinctUntilChanged` перед дорогой one-shot работой; смена item — сброс видимого состояния, отмена предыдущей работы и проверка id перед записью результата.
- Периодические/подписные задачи: одна `var xJob: Job?` на concern; `xJob?.cancel()` перед каждым `xJob = scope.launch { ... }` (инвариант, а не привычка); teardown отменяет и обнуляет все поля до отмены scope; поле, которое только cancel-ится и нигде не присваивается, — мёртвый код.
- Несколько условий → `combine` + `distinctUntilChanged` + `collectLatest`; start и teardown идемпотентны, teardown — `NonCancellable`.
- One-shot события: `MutableSharedFlow(replay = 0, extraBufferCapacity = 1)` + `tryEmit`; собирать в `LaunchedEffect(Unit)`; не `collectAsState()`, не `Channel`, не `StateFlow`.
- Ожидание как отдельное состояние: `Pending`/«спросили, ответа нет» отдельным полем, иначе отказ и молчание неразличимы.
- Производные флаги не хранить и не «поправлять» эффектом: `derivedStateOf` от уже собираемого состояния; хранение + `LaunchedEffect` даёт мигание на первом кадре.
- Не глотать `CancellationException` в `catch (e: Exception)`; `runCatching` — только с rethrow; `CoroutineExceptionHandler` работает для top-level `launch`, не для `async`/детей.
- Кооперативная отмена: `ensureActive()`/`yield()` в тяжёлых циклах; `delay`/`withContext` отменяемы сами.
- Callback API → `callbackFlow` + `awaitClose` (снять листенер); `flowOn(dispatcher)` — для upstream.
- Несколько независимых `Flow` на один экран → один неизменяемый снапшот из одного suspend-вызова, если экран должен видеть согласованные числа.
- `snapshotFlow { ... }.distinctUntilChanged()` в `LaunchedEffect` — мост Compose-state → Flow для аналитики/скролла; `state.value` в composition не заменять.
- Repository Flow-конвенции: локальное чтение — cold flow на IO, remote — flow `Resource`-конверта, запись — `withContext`; ошибка эмитится только если ничего не отдано (cache-then-network), иначе заменяет уже показанные данные.

## Архитектура Android

- Слои UI → Domain → Data, зависимости только внутрь; Domain — чистый Kotlin, без `android.*`.
- Модули: `:app`, `:core:model`, `:core:data`, `:core:domain`, `:core:ui`, `:feature:<name>` (фича зависит от `:core:domain` и `:core:ui`).
- Hilt: `@HiltAndroidApp` на Application, `@AndroidEntryPoint` на Activity/Fragment, `@HiltViewModel` + constructor injection; `@Module` + `@InstallIn(SingletonComponent::class)`; `@Binds` в abstract-классе для интерфейсов.
- Repository — Single Source of Truth: локальная БД как источник для UI (`dao` отдаёт `Flow`), remote обновляет БД; stale-while-revalidate на чтении; запись — локально сразу (+ outbox/WorkManager для синхронизации).
- ViewModel: один immutable `UiState` на экран, `StateFlow`; `update { it.copy(...) }` для атомарных изменений; не отдавать `MutableStateFlow`; не держать набор несвязанных `StateFlow` без разных жизненных циклов.
- Kotlin 2.3+ (2.4 стабильно): explicit backing fields — `val uiState: StateFlow<UiState> field = MutableStateFlow(...)`; не дублировать `_state`, если версия позволяет.
- UDF: состояние течёт вниз (immutable state + callbacks), события — вверх (callbacks/intents); экран делится на маленький wiring-слой (app-зависимости, durable data, эффекты) и previewable content-composable (state + callbacks).
- Владение состоянием: локальное `remember` → lowest common owner → plain state holder (UI-механики) → screen holder (ViewModel/component: репозитории, персистентность, бизнес-правила).
- UI-рантайм-объекты (`LazyListState`, `FocusRequester`, `PagerState`, drawer state) живут в composition/plain state holder, не в ViewModel; через границу экрана передавать производные значения, а не эти объекты.
- Frame-clock операции (скролл, анимация drawer) — в composition-scoped корутине, не в `viewModelScope`.
- KMP: база ViewModel может быть container-aware (зависимость достаётся в подклассе), но блокирующий lookup ресурса в базе на main — футган старта.
- Сеть: Ktor/Retrofit с `suspend`, обёртка `Resource`/`Result`, defensive parsing, retry с backoff, явные таймауты; не доверять «OK без данных».
- SQL/данные: `x NOT IN (subquery)` при NULL в подзапросе возвращает 0 строк; экранировать `_`/`%` в `LIKE`; `rawQuery`-DAO работает на read-only соединении (VACUUM/запись падают); миграции объявлять для всех `(from,to)`-путей; удалять зависимые строки при переходе состояния, а не «потом».

## Compose: state, recomposition, stability

- `@Composable` — только композиция; императивная работа и сеть — в эффектах/холдерах.
- Локальное состояние: `remember { mutableStateOf(...) }`/`rememberSaveable`; голый `var` сбрасывается и не инвалидирует UI. Примитивы — `mutableIntStateOf`/`mutableLongStateOf`/`mutableFloatStateOf` (замена `mutableStateOf(0)`).
- Коллекции in-place: `mutableStateListOf`/`mutableStateMapOf`; при `mutableStateOf(List)` список заменять, а не мутировать. Читать snapshot-коллекции в composition; мутации — в событиях/эффектах.
- `remember(keys) { ... }` — для immutable-входов, меняющихся заменой; `remember` без ключей захватывает первое значение навсегда.
- `rememberSaveable` — только Serializable/`Saver`, не рантайм-объекты и не коллбэки; на уровне NavGraph-entry (поиск, вкладка), а не глубоко в дереве.
- `derivedStateOf`: только когда частота входа ≫ частота выхода (скролл → boolean/порог). Обязательно `remember { derivedStateOf { ... } }`; не-State значения из лямбды — ключи `remember(key)`; иначе overhead. Композиции с равной частотой — прямой read или `remember(a, b)`. В 1.13+ есть `computedStateOf`.
- `derivedStateOf` не лечит неправильную фазу чтения и не заменяет `snapshotFlow` для побочных эффектов.
- `rememberUpdatedState` — для свежего коллбэка в долгоживущем эффекте; читать лениво внутри эффекта/коллбэка; не использовать, чтобы «не перезапускать» коллекцию, которая должна следовать ключу.
- `produceState` — свой producer, внутренний `LaunchedEffect` не нужен.
- Три оси стоимости рекомпозиции: (1) стабильность/скиппинг параметров, (2) фаза чтения `State` (composition vs layout/draw), (3) запись snapshot-state назад в более раннюю фазу (layout → composition).
- Strong skipping (Kotlin 2.0.20+, `org.jetbrains.kotlin.plugin.compose`): все restartable-композируемые скипабельны; stable-параметры сравниваются `equals`, unstable — `===`; capturing-лямбды в `@Composable` автооборачиваются в `remember(captures)`; лямбды в `LazyListScope.items {}`, `Modifier.pointerInput {}`, object-expression — НЕ мемоизируются. Выключение: `featureFlags.add(ComposeFeatureFlag.StrongSkipping.disabled())`. Escape-hatches: `@DontMemoize`, `@NonSkippableComposable`.
- `@Immutable` (все поля val и immutable, инстанс не меняется; даёт больше оптимизаций — продвижение чтений и отмену сравнений) vs `@Stable` (equals + изменения уведомляют Compose через snapshot-state). Не аннотировать «чтобы замолчать отчёт»: ложное обещание даёт устаревший UI.
- Порядок стабилизации: (1) переписать тип (`val`, immutable поля), (2) `@Immutable`/`@Stable` если контракт соблюдается, (3) `stabilityConfigurationFiles` для чужих/Java-типов. `@Stable` на data class с `MutableState`-полем — неверно.
- `Flow<T>` в сигнатуре композируемой — нестабильный параметр: собирать выше и передавать значение (или `() -> T`).
- `@ReadOnlyComposable`: только чтение (`CompositionLocal.current`, чистая арифметика); нельзя layout (`Box/Text`), эффекты, `remember`, любые обычные композируемые. Чтение `State.value` само по себе нарушением не является — нарушение это запись в composer.
- Диагностика: `composeCompiler { reportsDestination; metricsDestination }`, `classes.txt`/`composables.txt`/`composables.csv`; смотреть release-отчёт. Layout Inspector — counts и skip counts, Argument Change Reasons (`Static/Unchanged/Changed/Uncertain/Unknown`); здоровое соотношение «skips ≫ recompositions».
- `@TraceRecomposition` (skydoves/compose-stability-analyzer) — release/debug-symbols подтверждение и logcat-диффы; `ComposeStabilityAnalyzer.setEnabled(...)` в `Application.onCreate`.
- Ложные цели: `remember(index) { when(index) }`, identity-кэш производных map, `mutableIntStateOf` на обеих строках, форс `Exactly(1)` в тесте, hoisting без стабилизации лямбд, `list.filter()` без `remember(items, predicate)`.
- `@Suppress("ComposeUnstableCollections")` — осознанный компромисс на конкретной функции, не глобальная политика.
- Не оборачивать всё в `remember`: только mutable state и дорогие вычисления.

## Compose: layout, Modifier, slots, списки

- Сигнатура: `modifier: Modifier = Modifier` после обязательных параметров и применять к root-layout. Внутренняя структура (clip, intrinsic size, форма) — локальна; `fillMaxWidth`, экранные отступы, выравнивание — забота вызывающего.
- Порядок в цепочке: caller `modifier` первым, затем intrinsic-модификаторы. `padding(8.dp).background(Red)` красит только внутри; `background(Red).padding(8.dp)` — на всю внешнюю область. `clickable` — хит-зона = границы в его позиции; `clip` режет всё, что ниже; `graphicsLayer` — область применения; `padding` уменьшает доступное место для всего ниже.
- Цепочка читается сверху вниз как вложенные вызовы; условный сегмент — `.then(if (cond) Modifier.x() else Modifier)`; при `if`-ветках с разными root `modifier` применять к каждому root, не склеивать в общий wrapper.
- Не «оптимизировать» hoisting'ом `Modifier` через `remember`: цепочки дешёвые (структурная дедупликация); профилировать до.
- Slots вместо Boolean-флагов формы и размножения primitive content-параметров; семантические/дизайн-системные ограничения остаются примитивами; у optional-slot продумать, что делает его отсутствие с layout.
- `weight(1f, fill = false)` + `Arrangement.Center`: заполненный weight забирает весь слот (лишнее место не отдаётся arrangement, `SpaceBetween`/`SpaceAround` перестают работать); `fill=false` отпускает `slot − content`. Правка из двух строк: weight и arrangement.
- Lazy-списки: `key = { it.id }` — стабильный id; НЕ index, не `UUID.randomUUID()`, не `hashCode()` мутабельного объекта. `contentType = { it::class }` для heterogeneous-лент; `Modifier.animateItem()` (Foundation 1.7+) требует key, без него молча no-op.
- В `items { }` не создавать painter/color/shape/BorderStroke заново — hoist/remember; item-composable должен быть skippable, иначе key/contentType не спасут.
- `Arrangement.spacedBy` применяется между всеми item'ами и складывается с собственными отступами блоков (видимый зазор = сумма из трёх файлов). Блоки, читающиеся как одно целое, — один `item`; граница item'а = граница отступа. Не дробить всегда видимые верхние блоки «для перфоманса».
- Не вкладывать `verticalScroll`/скроллящийся контейнер в `LazyColumn` (ошибка measure/краш); для сложных случаев — `nestedScroll`. Не использовать `LazyColumn` для маленького фиксированного списка.
- `BoxWithConstraints`/`SubcomposeLayout` — композиция в measure-фазе: не оборачивать item ленты, не nest'ить `Scaffold`/`BoxWithConstraints`; для размера хватает `Modifier.layout { }`/`onSizeChanged`; оправданный `SubcomposeLayout` — `SubcomposeLayoutState(SubcomposeSlotReusePolicy(n))` и `precompose`.
- Prefetch: `LazyLayoutCacheWindow(ahead, behind)` (Foundation 1.9+, `@OptIn(ExperimentalFoundationApi::class)`) передаётся в `rememberLazyListState(cacheWindow = ...)`, не в `LazyColumn`; 1.10+ — pausable composition по умолчанию. Расширять окно только после Macrobenchmark и только при исправленных key/contentType/stability; для вложенных лент — `NestedPrefetchScope`.
- `Canvas` в неограниченном по высоте родителе — явная высота, не `fillMaxSize()`.

## Compose: side effects

| Задача | API |
|---|---|
| Опубликовать состояние после успешной рекомпозиции | `SideEffect` |
| Подписка/ресурс с обязательным teardown | `DisposableEffect(keys) { ... onDispose { } }` |
| Suspend/отложенная/ключевая работа | `LaunchedEffect(keys)` |
| Suspend-работа из пользовательского события | `rememberCoroutineScope()` |
| Snapshot-чтения → Flow | `snapshotFlow { }` в `LaunchedEffect` |

- Ключ эффекта — семантический вход, который должен перезапустить/уничтожить работу; `Unit` не использовать, чтобы спрятать меняющуюся идентичность; ключевать по свойству, а не по всему state-объекту.
- `LaunchedEffect(count)` перезапускается на каждое изменение `count`; чтение `count` внутри `LaunchedEffect(Unit)` видит актуальное значение, но не перезапускает эффект — выбирать по смыслу, не по привычке.
- `DisposableEffect`: каждая регистрация парная с `onDispose`; `SideEffect` — каждый commit, для одноразовой работы не годится.
- `LaunchedEffect(Unit)` не заменяет `remember` для одноразового вычисления.
- Нельзя вызывать `remember` в лямбде/коллбэке — состояние создаётся на уровне композиции.
- One-shot эффект (haptic, «сохранено», burst) запускать из клика, а не из `false→true` edge флага: данные, пришедшие позже, дают тот же edge; переменная `previous` — второй источник истины и врёт после remount. Владелец эффектов — `@Stable`-холдер со scope, который переживает модификатор.
- Hoist флаг, не анимацию: общий boolean + собственный `animateFloatAsState`/`tween` у каждого вида; асимметричная кривая (быстрый вход, медленный выход) вместо смены цвета.
- `requestFocus`/навигация/снекбар/аналитика в теле композиции запрещены — keyed effect или `snapshotFlow`.
- `collectAsStateWithLifecycle` по умолчанию `STARTED`; `RESUMED` — для виджетов, собирающих только при фокусе; `CREATED` — бессмысленно. Частые продюсеры (>1 эмиссии/~100 мс) — `.conflate()` + `.distinctUntilChanged()` (нужен корректный `equals`).
- Не запускать вечный фоновый слушатель из Compose: `Service`/`WorkManager`/`repeatOnLifecycle` в Activity.

## Навигация

- Type-safe routes: `@Serializable` объекты/классы (Navigation Compose 2.8+), один route-объект на файл, area-графы — extension-функции на graph builder, единый набор transition'ов на host.
- Не строковые маршруты; не создавать `NavController` в ViewModel; не вызывать `navigate` в теле композиции; не передавать ViewModel/репозитории/сложные объекты — только id/примитивы (сложное — через `SavedStateHandle`).
- `popUpTo`/`saveState`/`restoreState` для табов и back stack; вложенные графы для фич; shared element transitions — через `SharedTransitionLayout`.
- Navigation 3: immutable serializable keys, back stack — наблюдаемое состояние в Compose, entry decorators для scoping ViewModel и saved state, `rememberSaveable` для восстановления; не смешивать API Nav2 и Nav3 и не пересоздавать back stack на рекомпозиции.
- Таб/бейдж регистрируется во всех поверхностях (bottom bar, rail, stylized bar, graph, gate-флаг) — иначе «в коде есть, не рисуется»; ordinal таба — идентичность, а не позиция.

## Производительность: измерение и инструменты

- Измерять один пользовательский переход; менять одну ось за раз и перемерять. Приоритет осей: back-writing (мутации в composition, cross-row измерение) → phase reads → stability/skipping.
- Debug-сборка врёт: интерпретируемый Compose-runtime, Live Literals (константы становятся геттерами и «нестабильными» параметрами), нет R8/full mode, приблизительные counts Layout Inspector. Цитата: ~75% выигрыша старта и ~60% frame-render при переходе debug → release+R8. Мерить release + R8 + физическое устройство (или Cuttlefish).
- Release-конфиг: `isMinifyEnabled = true`, `isShrinkResources = true`, `proguard-android-optimize.txt`; debug-подпись допустима для замера.
- R8 — единственный поддерживаемый shrinker; consumer rules Compose уже включены, `-keep class androidx.compose.** { *; }` не нужен и вредит. Full mode — дефолт AGP 8.0+. Не держать рефлективные keep'ы «на всякий случай». `-assumenosideeffects class androidx.compose.ui.tooling.preview.** { *; }` для release.
- Baseline Profiles: модуль `:baselineprofile` (`com.android.test`, плагин `androidx.baselineprofile`), `BaselineProfileRule` для генерации и `MacrobenchmarkRule` для замера, `<profileable android:shell="true"/>` в манифесте, release-вариант. Профилировать не только старт, но и scroll-journey (иначе первый скролл не AOT). Заявленные выгоды: ~30% холодного старта и ~40% плавности первого скролла на профилированных сценариях.
- Macrobenchmark: `FrameTimingMetric` (p50/p95/p99 `frameDurationCpuMs`), `StartupTimingMetric`/TTFD, `CompilationMode`; baseline до/после на одном сценарии; нет выигрыша — откатить.
- CI-гейт стабильности: `stabilityDump`/`stabilityCheck` (skydoves/compose-stability-analyzer), baseline в репозитории, diff на PR; для не-Android KMP — `j-roskopf/ComposeGuard`.
- `ReportDrawnWhen { ... }`/`ReportDrawn` для честного старта и метрик.
- Чтение hot-state отложить: `Modifier.offset { IntOffset(...) }`, `Modifier.graphicsLayer { alpha = ... }`, `drawBehind { }`, `drawWithCache { }`, `layout { }` (у `padding` нет лямбда-перегрузки); несколько трансформаций — один `graphicsLayer {}`; передавать `() -> Float`/провайдеры вместо горячих `Float`; читать в layout/draw остаётся правильным и при `mutableIntStateOf` (это не скиппинг, а фаза).
- Обратная запись: `onSizeChanged` (layout) → state, читаемый sibling в composition, даёт лишний проход; для кросс-строчных измерений — `decorateMeasureConstraints`/measure-helper, фиксированный fallback, сравнивать перед записью; мутация map/`putAll` в composition переинвалидирует тот же composition.
- Ограничение по стабильности в CI не отменяет ручной разбор: `Runtime`/`Unknown` в отчёте — не баг, а «проверю в рантайме» (фаза 9/10 12-фазного алгоритма: primitives → type param → nullable → inline class → цикл → аннотации → known-stable registry → config → external `@StabilityInferred`/`$stable` → Java → ...).
- Glance-виджеты: weight всегда 1, нет aspect ratio, corner radius только с API 31, виджет занимает всю ячейку; bitmap в RemoteViews копируется в payload и имеет бюджет — декодировать в размер отрисовки; состояние брать из существующего холдера, не из копии.

## Анимации

- Выбирать минимальный API под задачу: скрыть/показать поддерево — `AnimatedVisibility`; одно значение следует за состоянием — `animate*AsState`; несколько значений от одного boolean/enum/sealed — `updateTransition` + дочерние анимации; от явного `TransitionState` — `rememberTransition`; меняется размер контента — `Modifier.animateContentSize()`; разные деревья в одной области — `AnimatedContent` (`Crossfade` для простого случая); drag/fling/прерывание/императивное управление — `Animatable`.
- Жизненный цикл: анимация `alpha` оставляет контент в композиции; `AnimatedVisibility` удаляет его после exit. Не использовать fade, когда контент должен размонтироваться.
- `AnimatedContent`: рендерить от target-значения лямбды, `contentKey` задавать только когда визуальная идентичность отличается от равенства payload; при свопе разных item'ов ключ — стабильный id, не общий presence/ветка. Тест переходной идентичности проверяет outgoing и incoming в момент перекрытия, а не только итоговый экран.
- `AnimationSpec` — когда дефолт не тот; `label` — когда анимаций несколько и нужна видимость в тулинге.
- Синхронизированные значения — на одном transition, а не набор независимых `animate*AsState`. Бесконечные циклы — `rememberInfiniteTransition`; управляемый/тестируемый прогресс — `SeekableTransitionState`.
- Анимируемая заливка — `drawBehind { drawRect(color.value) }`, не value-form `background`; чтение анимационного state — в layout/draw (см. performance).
- Не hoist'ить саму анимацию: shell владеет boolean/state-машиной (таймер, тап, отмена скроллом), каждый вид — своей кривой; не «пре-анимировать» свойство, которое анимируется само.
- `AnimatedContent`/`AnimatedVisibility` внутри списка требуют стабильных key и не должны пересоздаваться на каждый скролл-тик.

## Фокус, клавиатура, TV/D-pad

- Обычные `Button`/`TextField`/`clickable` уже фокусируемы — ничего не добавлять. Нужен программный/восстановленный фокус — `FocusRequester` + `Modifier.focusRequester`; реакция на фокус — `onFocusChanged`; кастомная поверхность — `Modifier.focusable()` + role/semantics.
- `requestFocus()` не в теле композиции: `LaunchedEffect(key)` по условию появления цели или в обработчике пользовательского события. В lazy-контенте — requester'ы по стабильному id и запрос только после компоновки item; в `AnimatedContent` — target из лямбды для identity, тегов, requester'а и ключа эффекта.
- Spatial search по умолчанию не трогать; `focusProperties` — только для конкретного края/прыжка/ловушки. Обрабатывать клавиши только для нестандартного поведения, потреблять ровно обработанное событие, троттлить быстрый D-pad у дорогого владельца, а не на весь экран.
- Восстановление фокуса — по семантической идентичности: сохранить focused id, если он ещё есть, иначе детерминированный fallback.
- Тест — реальным вводом (key/D-pad) + проверка focused-семантики; не подменять ввод прямым изменением state; скриншот — только для внешнего вида фокуса.

## Доступность (semantics)

- Минимальный touch target — 48×48 dp (`sizeIn(minWidth = 48.dp, minHeight = 48.dp)`), а не `size(32.dp)`.
- Декоративные изображения/разделители — `contentDescription = null`; иконки-действия — осмысленная подпись по назначению («Add to favorites»), не «Icon».
- `clickable` без семантики — дефект: `Modifier.semantics { role = Role.Button; contentDescription = ... }` или готовый компонент с ролью.
- Заголовки экрана/секций — `Modifier.semantics { heading() }`; порядок обхода и `traversalIndex` — только при реальной проблеме порядка; кастомные действия — `customActions`; live-регионы — для динамических сообщений.
- `Modifier.semantics { mergeDescendants = true }` — когда дочерние тексты должны читаться одной нодой; проверять, что не склеились независимые действия.
- Семантику тестировать: `onNodeWithContentDescription`, `assertIsNotEnabled`, `assert` по `SemanticsProperties`; скриншоты — только для визуального контраста/фокуса.

## Аудит производительности: Measure → Diagnose → Fix → Verify

- Фазы по порядку, не пропускать. Phase 1 — baseline до любых правок: release+R8, реальное устройство, ≥10 итераций cold startup (`StartupTimingMetric`), ≥5 итераций скролла (`FrameTimingMetric`, p50/p90/p99), `CompilationMode.Partial(BaselineProfileMode.Require)`.
- Phase 2 — назвать причины: Compiler reports (`<module>-composables.txt` — restartable-not-skippable, `<module>-classes.txt` — unstable-классы), Layout Inspector counts/skips, `@TraceRecomposition` для release; неожиданные `runtime`/`unknown` разбирать по 12-фазному алгоритму.
- Триаж по «частота × стоимость»: рекомпозиция в горячей строке `LazyColumn` важнее 10× рекомпозиции на одноразовом экране настроек; не ранжировать по серьёзности записи в отчёте.
- Phase 3 — одна причина = один минимальный дифф; после каждой правки вернуться к замеру и повторной диагностике. Цель — улучшение `FrameTimingMetric`/`StartupTimingMetric` на устройстве, а не 100% skippable в отчёте.
- Phase 4 — перегенерировать Baseline Profile, закоммитить базовые файлы стабильности и включить CI-гейт, чтобы регрессия не вернулась.
- Не менять несколько осей (stability + phase + prefetch) одним PR: дельта не доказуема.

## Сборка и Gradle

- Baseline: чистая и инкрементальная сборка; `./gradlew assembleDebug --scan` (Build Scan) и `--profile` (отчёт в `build/reports/profile/`); сначала определить фазу — configuration, execution, resolution.
- Одна оптимизация за раз, затем перемер и подтверждение в Build Scan; не пакетировать изменения.
- Configuration cache — первым кандидатом при медленной configuration-фазе; искать задачи, читающие проект на этапе конфигурации, и раннее разрешение зависимостей (`gradle-config-resolved-too-early`).
- kapt → KSP для annotation-процессоров; кэширование/`build-cache`; версии — в version catalog; транзитивные пины осознанно.
- AGP 9 / Kotlin toolchain: миграция DSL/плагинов/модулей и toolchain'а — отдельные механики, проверять по матрице совместимости, а не «заодно» с фичей.

## KMP и мультиплатформа

- `rememberSaveable`, `Bundle`, `@Parcelize` — Android-only: в CMP общее состояние сохранять через `kotlinx.serialization` + кастомный `Saver`/`@Serializable`.
- `collectAsStateWithLifecycle()` живёт в `androidx.lifecycle:lifecycle-runtime-compose`; в CMP `commonMain` без multiplatform-lifecycle (2.10.0+) остаётся `collectAsState()` — сбор идёт и в фоне (батарея/CPU).
- Room в KMP: один `expect/actual` builder на платформу, bundled SQLite-драйвер выбирается в точке инъекции, артефакт драйвера проверять по архитектурам; отсутствие сгенерированной реализации — симптом неверного драйвера/target.
- DataStore в KMP: интерфейс объявлять в domain, store создавать per-platform из пути к файлу; один observe-flow + suspend-setter на ключ; код фичи не импортирует storage-библиотеку.
- `expect/actual` для возможностей: no-op actual — баг; `@Composable expect fun` для измерений/эффектов/подписок; на платформе без capability — нейтральное значение.
- Два вендора с одним package name в разных source set'ах → member-функция резолвится только на одном target: проверять дубликаты координат, для такого случая wildcard import допустим, версии пиновать.
- Koin/ViewModel scoping: singleton для долгоживущих зависимостей, screen-scoped — для VM; не тянуть platform-специфичные зависимости в общий модуль.
- Compose Multiplatform: производительность мерить инструментами каждого target (Android — Macrobenchmark/Perfetto, desktop/JVM — свои профайлеры), не переносить выводы с Android.

## Тесты

- Тестировать наименьший контракт: plain UI-тест с состоянием и коллбэками; интеграция — только когда предмет теста lifecycle/navigation/DI/платформа.
- Семантика: `onNodeWithText`, `contentDescription`, `testTag` при неоднозначности; `assertIsEnabled/Selected/Focused/Toggled`, `assertDoesNotExist`; захват аргументов коллбэка. Для hover/press/focus/drag — `MutableInteractionSource`.
- Синхронизация: `runOnIdle` для snapshot-зависимых проверок, `waitForIdle`, ограниченный `waitUntil` для асинхронщины; `mainClock.autoAdvance = false` — продвинуть ровно нужный кадр; `Thread.sleep` не использовать.
- Скриншоты — для spacing/clip/typography/image composition/focus highlight: фиксировать данные, время, прогресс анимации; для картинок — локальный painter/bitmap или fake loader с проверкой запрошенной модели; при осознанном изменении пресета обновлять baseline; «baseline записан» подтверждается путём файла и diff'ом.
- `ui-test-junit4`, `createAndroidComposeRule<ComponentActivity>()`, `setContent`; Compose-тест — тоже composable-scope (правила `remember` применимы).
- Roborazzi + Robolectric на JVM (быстро, без эмулятора): `@RunWith(AndroidJUnit4::class)`, `@GraphicsMode(GraphicsMode.Mode.NATIVE)`, `@Config(sdk=[33], qualifiers=RobolectricDeviceQualifiers.Pixel5)`, `onRoot().captureRoboImage()`, `recordRoborazziDebug` / `verifyRoborazziDebug`.
- Hilt-тесты: `@HiltAndroidTest`, `HiltAndroidRule`, `hiltRule.inject()`.
- Unit: JUnit4 + MockK + Turbine (Flow); `kotlinx-coroutines-test`: `runTest`, `StandardTestDispatcher(testScheduler)`, `advanceUntilIdle()`, инжектированный диспетчер. Room DAO — in-memory/`MockWebServer` для Retrofit; `HiltAndroidTest` для интеграции.
- Test-only хелперы не тащить в production и не расширять production-API ради теста.

## Сводка футганов (быстрый скан дифа)

- State: запись в `MutableStateFlow` несколько раз за событие; upcast вместо `asStateFlow()`; cold flow без `stateIn`; несколько независимых flow вместо снапшота; флаг хранится и правится эффектом; `previous`-переменная для edge.
- Jobs: запуск без `cancel()`; общий `Job` на несколько concern'ов; teardown после отмены scope; cancel без assign.
- Compose: state в локальном `var`; `remember` без ключей для меняющегося входа; `remember(index)` как «оптимизация»; `derivedStateOf` без `remember` или с захваченным не-State; чтение анимации/скролла в composition; `offset(x = ...)` вместо `offset { }`; запись size из layout в composition; `rememberSaveable` с runtime-объектом; `BoxWithConstraints` в item; `verticalScroll` внутри `LazyColumn`; item без `key`/`contentType`; `items { }` с аллокациями; `Modifier.composed`; порядок `padding/background/clickable/clip`; `weight(fill=true)` + `Arrangement.Center`; `spacedBy` + padding = неизвестный зазор; `@Stable` на мутабельной модели или на data class с `MutableState`; `@ReadOnlyComposable` с layout/эффектом; `Flow<T>`-параметр; форс-стейт через `collectAsState()` вместо lifecycle-aware; `LaunchedEffect(Unit)` для работы, зависящей от ключа; побочная работа в теле композиции.
- Корутины: `GlobalScope`; хардкод диспетчера; `launchWhenStarted`; `catch (Exception)` без rethrow `CancellationException`; `callbackFlow` без `awaitClose`; цикл без `ensureActive()`; suspend-функция в публичном API ViewModel.
- Язык/KMP: erased overloads без `@JvmName`; inline reified в Swift-API; generic sealed в Swift; no-op actual; `Char` с combining mark; форматирование в строковом ресурсе; ожидание platform-локального времени в SQL; `@OptIn` на API без opt-in-маркера.
- Данные: `NOT IN` с NULL; `LIKE` без экранирования `_`/`%`; `rawQuery` для записи; миграция без полного графа `(from,to)`; удаление родителя без зависимых строк; смешение UTC/локального wall-clock.
- UI-футганы: one-shot по edge состояния; `weight(fill=true)` ломает центрирование; `fill=false` без arrangement; отсутствие таба в одной из поверхностей; скрытая настройка не очищает сохранённое значение; текст-поле коммитится только по явному действию; «self-hiding child» не может скрыть свой слот.
- Производительность: замер в debug; `-keep androidx.compose.**`; допущение «R8 всё съест» без baseline profile; включение cacheWindow без Macrobenchmark; `remember` на всё; `derivedStateOf` на равных частотах; правка `rememberSaveable`-сида не лечит тёплый процесс; тест на тёплом процессе не проверен (rotation/background).

## Библиотеки и инструменты

- State/UI: `androidx.lifecycle:lifecycle-runtime-compose` (`collectAsStateWithLifecycle`), `kotlinx.collections.immutable`, `androidx.compose.runtime:runtime-annotation` (или legacy `compose-stable-marker`) для data-модулей без полного runtime.
- Compose perf: `com.github.skydoves.compose.stability.analyzer` (Gradle plugin, `@TraceRecomposition`, `stabilityDump`/`stabilityCheck`, IDE heatmap), `androidx.compose.runtime:runtime-tracing` (Perfetto), `androidx.tracing` 2.0 (in-process tracing), Jetpack Keep (alpha) для keep-правил рядом с рефлексией.
- Эффекты: `com.github.skydoves:compose-effects` (`RememberedEffect`), `compose-effects-viewmodel` (`ViewModelStoreScope` + `hiltViewModel()` для VM на строку ленты), `compose-hotswan` (hot reload; помнить про пределы hot reload и сохранение состояния).
- Тесты/замеры: `ui-test-junit4`, `androidx.test.ext:junit`, Espresso, UiAutomator, Robolectric, Roborazzi, `androidx.benchmark:benchmark-macro-junit4`, плагин `androidx.baselineprofile`; `kotlinx-coroutines-test`, MockK, Turbine; `HiltAndroidTest`.
- Архитектура/данные: Hilt, Room (+ KMP-драйвер по expect/actual), Retrofit/OkHttp или Ktor, DataStore, WorkManager, Paging 3 (offline-режим, continuation-token, тесты MVI), Media3/ExoPlayer для Compose.
- Навигация: Navigation Compose 2.8+ (type-safe `@Serializable`), Navigation 3 (key-based back stack, entry decorators), Material 3 Adaptive.
- Изображения/дизайн: Coil (`coil-compose`), Material 3 theming/Motion, adaptive-layout; семантика и accessibility — отдельные правила (`contentDescription`, `semantics`, touch targets).
- Сборка/KMP: AGP 9 migration (DSL/плагины/модули), Kotlin toolchain (Gradle → Kotlin toolchain), `kotlinx.collections.immutable` 0.5.x, Kotlin/Native Swift-export миграция, Compose Multiplatform resources.
- Футган-скан: `python3 scan.py` из maxrave-dev/kotlin-footguns читает 32 паттерна по добавленным строкам диффа и указывает на trap-файл; каждый hit триажить по условиям трапа, а не считать находкой автоматически.

## Чек-лист ревью (порядок)

- [ ] Каждое состояние имеет одного владельца; эффект имеет ключ и cleanup; work не в теле композиции.
- [ ] Ни один hot-state не читается в composition (или это осознанный branch), нет записи из layout/draw обратно в composition.
- [ ] `Lazy`: key/contentType/animateItem, item skippable, нет аллокаций и `BoxWithConstraints` в item.
- [ ] `Modifier`: параметр на месте, порядок даёт ожидаемые paint/hit/clip bounds; нет `composed`.
- [ ] `StateFlow`: один писатель на событие, `asStateFlow()`, `stateIn` для холодных источников, `update {}`.
- [ ] Coroutines: scope-bound, dispatcher инжектирован, `CancellationException` не проглочен, job'ы отменяются перед relaunch.
- [ ] Perf-замеры: release+R8, один сценарий, до/после; нет blanket keeps; baseline profile покрывает скролл.
- [ ] Тесты: минимальный seam, семантика/скриншоты по контракту, без `Thread.sleep` и лишних integration.
