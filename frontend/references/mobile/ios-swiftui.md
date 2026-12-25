# iOS / SwiftUI: правила по Swift 6, SwiftUI, данным и тестам

Источник: dpearson2699/swift-ios-skills, twostraws/*, AvdLee/SwiftUI-Agent-Skill, FloWritesCode/fwc-swiftui-skills.

Срез — 2026: Xcode 27, Swift 6.4, SDK iOS 26/27. Всё «iOS 27+» и «iOS 27.1+» гейтится `#available`; деплой-таргет проекта не поднимается без спроса. `iOS 26` — граница Liquid Glass, `iOS 17` — граница `@Observable`/`NavigationStack`.

Границы: platform-choice, day-one baseline, dispose discipline, Universal Links/APNs-инфраструктура, submission-требования и Keychain accessibility class живут в `references/impulse/mobile/` (`native.md`, `cross-cutting.md`, `hardening-mobile.md`, `app-store.md`). Ниже — Swift/SwiftUI-специфика и то, что там только намечено.

## 1. Swift 6 · конкурентность

- Swift 6 language mode = complete checking: диагностика изоляции — ошибки, не предупреждения. Чинится изоляцией/Sendable-границами, а не `@unchecked Sendable`.
- **Default MainActor isolation (SE-0466):** `-default-isolation MainActor`, SwiftPM `.defaultIsolation(MainActor.self)` или Xcode Build Setting «Default Actor Isolation» → непомеченные объявления модуля выводятся как `@MainActor`. Рекомендуется app/script-таргетам (почти всё UI-bound), не библиотекам (должны оставаться actor-agnostic). Отдельная настройка от Approachable Concurrency: та включает пакет upcoming-feature флагов.
- **SE-0461:** `nonisolated` async-функция в Swift 6.2+ остаётся на акторе вызывающего, а не прыгает на глобальный executor. Следствие: тяжёлая работа в такой функции, вызванная с `@MainActor`, теперь блокирует main. Уводить в `@concurrent` (явный off-load); `Task.detached` — last resort (теряет приоритет, task-local, наследование отмены).
- `@MainActor` — только на то, что трогает UI. Сеть, парсинг, доменные модели — без него. Предпочитать `@MainActor func` вместо `await MainActor.run { }`.
- Split isolation (часть типа `@MainActor`, часть `nonisolated`) — дефект; изолировать тип целиком.
- **Акторы:** нужны при реальном мутабельном состоянии. Immutable → `Sendable`-структура, stateless → структура/функция.
- **Actor reentrancy:** check-then-act через `await` — состояние могло измениться за время suspension. Захватывать async-результат в локальную переменную до записи; дедупликация «в полёте» — хранить `Task`-хендлы.
- **Continuations:** только `withCheckedThrowingContinuation`; каждая ветка обязана resume'ить ровно один раз. Если API может молча не вызвать callback — таймаут/реструктуризация; двойной resume — трап на `Checked`, UB на `Unsafe`.
- **Структурная конкурентность:** `withTaskGroup`/`withThrowingTaskGroup` вместо `for … { Task { } }` (иначе нет отмены, сбора ошибок и ожидания завершения).
- Ошибки внутри `Task {}` не терять: обрабатывать в замыкании (алерт, `@State private var error`), `try?` — только осознанно.
- Отмена: `.task` отменяется при исчезновении view; `Task` из кнопки — решить, кто и когда отменяет; в циклах пагинации/ретраев/стримов `try Task.checkCancellation()`.
- `[weak self]` в долгоживущих stored `Task`.
- Никаких `DispatchSemaphore.wait()` в async — блокирует поток cooperative-пула и может задедлочить; использовать async-примитивы.
- GCD не для новой оркестрации; `DispatchQueue.concurrentPerform` оправдан только для измеренного синхронного CPU-bound parallel-for и требует аудита захватов (не-Sendable буферы).
- Очистка при отмене — через `async defer`/cancellation shields (Swift 6.4), а не «best effort» в `catch`.

## 2. Архитектура и владение состоянием

- **Дефолт для новой фичи — MV:** транзиентное состояние в view, общие модели/сервисы — через `environment` или `init`, политика (валидация, загрузка, персистентность) — в тестируемых моделях. Существующий view model с реальным поведением сохраняется.
- **Лестница эскалации:** MVVM — нужна тестируемая трансформация presentation без рендера; MVI — фича про state/intent/reducer и эффекты; TCA — композиция фич + dependency override + детерминированные тесты эффектов повторяются; Clean — независимые доменные правила и направление зависимостей на нескольких слоях; Coordinator — навигация из UIKit/гибрида, сложные флоу; VIPER — только legacy.
- Длинный `body` — не повод менять архитектуру: сначала вынести subviews, сервисы и узкие `@Observable`-модели.
- **Владение `@Observable`:** view-владелец → `@State private var model = X()`; view-читатель → `let store`; нужны двусторонние биндинги → `@Bindable var store`; из окружения → `@Environment(Store.self) private var store` (в `body` можно `@Bindable var s = store`). UI-bound классы — `@MainActor`, если нет Default Actor Isolation = MainActor.
- **`@State` всегда `private`:** в Xcode 27 `@State` — макрос, и однократная отложенная инициализация работает только для `private`/`fileprivate`; с более широким доступом `Store()` пересоздаётся на каждой инициализации родителя и теряет состояние. В чужом коде — рекомендовать, но не менять без запроса (ломает вызовы с инициализатором).
- **Инициализация ровно в одном месте:** либо inline-дефолт, либо `init` (тогда объявление без выражения). Оба сразу — use-before-init или побеждает значение из объявления.
- Custom value-типы внутри `@Observable` — `Equatable`: Observation пропускает нотификацию при присваивании равного значения (массивы — только если элементы Equatable).
- **Гранулярность:** подписка идёт по прочитанным stored-свойствам. Computed property зависимости не сужает (читает в геттере — подписывает на всё). Stored-struct — одна зависимость: `library.book.title` подписывает и на `library.book.pageCount`. Для точечной подписки — разделять поля на stored-свойства или делать вложенную модель наблюдаемой.
- `@AppStorage` внутри `@Observable` не работает (даже с `@ObservationIgnored`) — изменения не вызовут обновление view.
- **DI:** обязательное — через `init` с `let`-свойством; разделяемое в поддереве — `.environment()`; кастомные значения — `@Entry` (`@Environment(\.theme)`), а не ручной `EnvironmentKey`, для iOS 17+. В Xcode 27 `@Entry` предупреждает, если дефолт — класс или замыкание: value-type дефолт либо optional, инжектируемый на уровне сцены.
- **Биндинги:** предпочитать проекции `$model.field`, key-path и labeled subscript; `Binding(get:set:)` в `body` добавляет аллокации и сравнения → лишние обновления. Setter и `.onChange` не взаимозаменяемы: setter ловит и равные присваивания, `onChange` — и программные изменения.
- Окно-специфичное состояние (активная вкладка, навигационный path, открытая запись) — в scene-root `@State`/`@SceneStorage`: второй экран на iPad/iPhone Duo должен навигироваться независимо, а `@AppStorage` и синглтоны окна склеивают.
- `ObservableObject`/`@StateObject`/`@ObservedObject`/`@EnvironmentObject` в новом коде не использовать; при миграции менять пару «владелец/потребитель» целиком.
- Дорогой не-наблюдаемый объект (`CIContext`) можно держать в `@State` как кэш — переживает ре-рендеры, change tracking не нужен.
- **Композиция:** один тип — один файл; подвью — отдельные `View`-структуры, а не `some View` computed properties (особенно при ветвлении, своём состоянии, своей async-жизни, независимом preview). `@ViewBuilder private func` — для мелкого `switch` без состояния.
- Порядок членов view: `@Environment` → `let` → `@State`/stored → computed → `init` → `body` → builders → async-функции.
- Preview: `#Preview` с детерминированными фикстурами (все состояния: loaded/loading/empty/error); нехватка зависимости в preview не должна ослаблять прод-требование.

## 3. Layout: когда что

- `VStack`/`HStack`/`ZStack` — маленький фиксированный контент: рендерят всех детей сразу.
- `LazyVStack`/`LazyHStack` внутри `ScrollView` — большие/неизвестные коллекции (ленты, чаты): создают view по мере появления.
- `LazyVGrid` — иконки, галереи, плотный выбор; `.adaptive(minimum:maximum:)` — число колонок по доступной ширине, `.flexible(minimum:)` — фиксированное число колонок; размер ячейки — `.aspectRatio(..., contentMode: .fit)`.
- `List` — фиды, настройки, где нужны переиспользование строк, selection, swipe, refresh и системная a11y; `.listStyle(.plain)` для лент, `.insetGrouped` для настроек; `.scrollContentBackground(.hidden)` для своей подложки; `.listRowInsets`/`.listRowSeparator(.hidden)` для ритма. Тяжёлые или растущие кастомные строки — в `ScrollView` + `LazyVStack`, не в `List`.
- `Form` — структурные настройки и ввод: `Section`-группы, `.formStyle(.grouped)`; `@FocusState` для клавиатурного фокуса.
- **`GeometryReader`:**
  - нужен, когда реально требуется геометрия: кастомный `Layout`, anchor/coordinate-space вычисления, зависимая от размеров анимация;
  - не нужен для «размера экрана» — там `containerRelativeFrame` (учитывает safe area и multitasking) или `.onGeometryChange` (iOS 16+) для чтения размеров;
  - **никогда внутри lazy-контейнеров** — форсит eager-измерение и убивает ленивость;
  - запись геометрии, влияющая на тот же layout, даёт цикл «layout → update»: пороги, а не непрерывная обратная связь.
- `ViewThatFits` — переключение вариантов по доступной ширине; на resizable iPhone/iPad (iOS 27) `horizontalSizeClass` — грубая семантика хоста, а не ширина окна: ширину брать из доступного пространства.
- `safeAreaInset(edge:)` — панель ввода/бар поверх контента без сдвига scroll-геометрии; `.safeAreaBar(edge:)` (iOS 26+) — бар, интегрированный в scroll-эффекты; `@State private var scrollPosition = ScrollPosition(edge: .bottom)` + `.scrollTargetLayout()` + `.scrollPosition($scrollPosition)` — декларативная позиция и `scrollTo(edge:)`.
- `.scrollEdgeEffectStyle(.soft, for: .top)` (iOS 26+) — современный край скролла; `.backgroundExtensionEffect()` — зеркальный blur под safe area, не больше одного на экран.
- `spacing:` у стеков и гридов опускать, если не нужен явный зазор: `nil` даёт платформенный адаптивный интервал.
- `ArrangementView` (iOS 27.1+) — primary/secondary пара под складку и ресайз: `.arrangementViewStyle(.split/.overlay)`; не вкладывать в `ScrollView`/`List`/`NavigationSplitView`/гриды и не класть `NavigationSplitView`/`TabView` внутрь; для iOS 26 — fallback на адаптивные стеки/`ViewThatFits`.
- `LazyHStack`: идеальная высота берётся от первого subview — фиксировать cross-axis высоту, иначе текст обрежется.
- Вложенные скроллы по одной оси — конфликт жестов; reveal-анимацию вести от одного нормализованного progress, а не от параллельных булевых.
- Sheet-размеры и `ContentUnavailableView` как стандартные пустые состояния — см. `impulse/mobile/references/native.md` §4.

## 4. Навигация и deep links

- `NavigationStack(path: $path)` с типизированным `[Route]`, где `Route: Hashable` (обычно enum), и одним `.navigationDestination(for: Route.self)` со `switch` — компилятор проверяет полноту. `NavigationPath` — только если один стек держит разнотипные значения.
- Router: объект владеет path и sheet-состоянием, по инстансу на вкладку через `.environment()`; маппинг destination — в одном месте (`navigationDestination` или общий модификатор).
- Программно: `path.append(.item(id:))`, `path.removeLast()`, `path = []`.
- `NavigationSplitView` — sidebar/detail на iPad/Mac, на iPhone деградирует в stack; кастомная вторая колонка — ручной `HStack` + `horizontalSizeClass` (и проверка доступного пространства).
- **Sheet:** `.sheet(item:)`, когда состояние — выбранная модель (Boolean-флаг и selection расходятся); `.sheet(isPresented:)` — только для не-модельных флагов. Закрытие — внутри sheet через `@Environment(\.dismiss)`. Размеры — `.presentationSizing(.form/.page/.fitted/.automatic)` (iOS 18+, тонко — `.fitted(horizontal:vertical:)`, `.sticky(...)`).
- Защита от случайного закрытия: `.interactiveDismissDisabled(hasUnsavedChanges)` + явные Save/Discard внутри; все программные закрытия — через тот же гейт (модификатор защищает только интерактивное закрытие). На macOS 15+ — `.dismissalConfirmationDialog`.
- Alert/confirmation: `alert(error:)`/`alert(item:)`/`confirmationDialog(item:)`; один binding на одну презентацию; текст ошибки — `LocalizedError` (`errorDescription` + `recoverySuggestion`), plain `Error`-биндинг — iOS 27+.
- Вкладки: `TabView(selection:)` с binding к enum, `Tab("Home", systemImage: "house", value: .home)`; на iOS 27 — сайдбар-таб.
- **Deep links:** URL/`userActivity` маппить в `Route` и собирать `path` (декларативно), а не пушить side-эффектами; cold start и warm open идут через один и тот же маппер. Universal Links/associated domains — `impulse/mobile/references/cross-cutting.md`, здесь только маршрутизация внутри SwiftUI.
- Многослойный stack (3+ уровня): `.onChange`/`.task(id:)` среднего слоя могут не срабатывать, пока он перекрыт; back-swipe и dismiss обновляют bound-состояние только после анимации — для программного закрытия или быстрых переходов мутировать path/item напрямую.

## 5. Анимации

- Категории: state-driven (`withAnimation`, `.animation(_:value:)`), multi-phase (`PhaseAnimator`), keyframe (`KeyframeAnimator`), shared element (`matchedGeometryEffect`), navigation (`matchedTransitionSource` + `.navigationTransition(.zoom)` или `.crossFade`), lifecycle (`.transition`), текст (`.contentTransition`), символы (`.symbolEffect`), custom (`CustomAnimation`), Core Animation bridge (`CALayer`/`CADisplayLink` — через Coordinator, invalidate display link).
- Кривые: `.smooth` (без отскока), `.snappy` (быстро, малый отскок), `.bouncy`, `.spring(duration:bounce:)` — перцептивная форма; физические response/damping — только когда пресеты не выражают задуманное.
- Владение мутацией — `withAnimation`; точечно по модификаторам — `.animation(_:body:)`; по значению — `.animation(_:value:)`. Вариант без `value` не использовать никогда.
- Цепочки анимаций и пост-действия — через `withAnimation(...) { } completion: { }` (и `completionCriteria: .logicallyComplete`), а не через `sleep`/`DispatchQueue.asyncAfter`.
- `PhaseAnimator` — дискретные фазы со своей кривой на фазу, плюс `trigger:` для продвижения по изменению; `KeyframeAnimator` — несколько свойств по независимым таймлайнам (`KeyframeTrack`, `SpringKeyframe`/`CubicKeyframe`/`LinearKeyframe`/`MoveKeyframe`, `repeating: true`). Keyframe-замыкания `@Sendable` — захватывать состояние до модификатора.
- `@Animatable` (макрос) вместо ручного `animatableData`/`AnimatableModifier`; неанимируемые поля — `@AnimatableIgnored`; `AnimatableValues` (iOS 26+) вместо `AnimatablePair`.
- Transitions теряют identity при top-level ветвлении: оставлять ветки видимыми через `@ViewBuilder`/`Group`/generics; `AnyView` — только для реального стирания типов.
- Reduce Motion: `@Environment(\.accessibilityReduceMotion)` → отключать или заменять движение; прогон с включённым Reduce Motion — часть проверки.
- Никакой дорогой работы в замыканиях-контентах анимации.

## 6. Жесты

- Дискретные (`TapGesture`, `LongPressGesture`, `SpatialTapGesture`) — `.onEnded`; непрерывные (`DragGesture`, `MagnifyGesture`, `RotateGesture`) — `.onChanged`/`.onEnded`/`.updating`.
- iOS 17+: `MagnifyGesture`/`RotateGesture` вместо deprecated `MagnificationGesture`/`RotationGesture`; `DragGesture.Value` даёт `translation`, `velocity`, `predictedEndTranslation`.
- `@GestureState` — транзиентное состояние жеста: автосбрасывается при отмене/завершении; `updating($state) { value, state, _ in state = value }`.
- Композиция: `.simultaneously(with:)`, `.sequenced(before:)`, `.exclusively(before:)`; конфликты parent/child — `highPriorityGesture`/`simultaneousGesture`.
- iOS 27+: `inputKinds:` (`GestureInputKinds`: `.directTouch`, `.indirectTouch`, `.pencil`, `.pointer`, `.all`) — например, рисование пером при панорамировании пальцем; до iOS 27 — `#available` или `UIGestureRecognizerRepresentable` с `allowedTouchTypes`.
- Жест не может быть единственным путём к действию: дублировать кнопкой/меню/контекстным меню для VoiceOver и Switch Control.

## 7. Liquid Glass (iOS 26+)

- Стандартные бары и презентации получают стекло автоматически при сборке текущим SDK. Кастомный glass — для функциональных контролов и навигационных поверхностей, **не** для фонов контента.
- Порядок применения: layout и типографика сначала, `.glassEffect()` последним. Всегда `if #available(iOS 26, *)` + fallback (`.bordered` и т.п.).
- `glassEffect(_:in:)`: дефолт `.regular` в `Capsule`; варианты `.regular`, `.clear` (нужна подложка/контраст), `.identity`; `.tint(_:)` для акцента, `.interactive()` — только на нажимаемых/фокусируемых.
- `GlassEffectContainer(spacing:)` — обязателен для соседних glass-элементов (общий рендер, blend и морфинг); `spacing` ≥ внутреннего шага layout, чтобы формы слипались при анимации и оставались раздельными в покое.
- Морфинг: `glassEffectID(_:in:)` со стабильным id и `glassEffectTransition(_:)` на вставляемом/удаляемом child (не на постоянном контейнере). `.matchedGeometry` — для соседних в пределах `spacing`, `.materialize` — для далёких появлений/исчезновений, `.identity` — без анимации.
- Кнопки: `.buttonStyle(.glass)` (нейтральные), `.buttonStyle(.glassProminent)` (акцентные; `.tint()` принимает только цвет, не градиент), `.glass(.clear)` для варианта; форму задаёт `.buttonBorderShape()`, а не ручной клиппинг лейбла. Внутри уже ~13pt паддинга — учитывать в макете.
- Не собирать glass из стопок material/blur/shadow — только нативные API.
- Внутри `ScrollView`/`List`/`Form` glass не использовать (скроллящийся контент) — material или солидная подложка.
- Нижний бар — `.safeAreaBar(.bottom)`, а не `VStack` + `.overlay()`.
- Toolbar: на iOS 26 пункты получают общую glass-капсулу; чтобы её не было у простых иконок, статуса, логотипа — `.sharedBackgroundVisibility(.hidden)` на **`ToolbarItem`**, не на внутреннем view.
- SF Symbols: не использовать «заключённые» варианты (`plus.circle`, `xmark.circle.fill`, `trash.circle`) внутри glass — двойное обрамление; базовые `plus`/`xmark`/`trash`.
- iOS 27: `ToolbarSpacer`, `ToolbarOverflowMenu`/`.visibilityPriority(_:)`, `.toolbarMinimizationBehavior(_:for:)` вместо бета-имени; `GeometryProxy.concentricCornerRadii` для концентрических радиусов вложенных форм.

## 8. UIKit ↔ SwiftUI

- `UIViewRepresentable`: `makeUIView` — один раз (создание и настройка), `updateUIView` — на каждое релевантное изменение состояния, идемпотентно и с guard по равенству (сохранять состояние UIKit: selection, first responder, scroll offset); `dismantleUIView` — снять observers, таймеры, подписки.
- `makeCoordinator()` вызывается до `makeUIView`, один раз на representable: delegate/datasource — во внешнем reference-типе (Coordinator), а не в замыканиях, пересоздаваемых на каждый рендер.
- `sizeThatFits(_:uiView:context:)` (iOS 16+) — кастомный размер; `nil` → `intrinsicContentSize`.
- `UIViewControllerRepresentable` — то же; не дублировать жизненный цикл контроллера из `updateUIViewController`.
- SwiftUI внутрь UIKit: `UIHostingController` — для экрана, `UIHostingConfiguration` — для ячеек `UICollectionView`/`UITableView` (без hosting controller на ячейку).
- Один владелец состояния: `@Observable`-модель не копировать и не пересобирать в `updateUIView`; не создавать `@StateObject`/модель внутри representable.
- Sendable: UIKit-типы `@MainActor`-изолированы — не тащить не-Sendable объекты через async-границу из delegate-колбэков.
- iOS 27: `UIScene`-based lifecycle обязателен для новых/обновляемых приложений (см. `app-store-review`); миграция с AppDelegate-окна — часть подготовки к релизу.
- Правило выбора: нативный SwiftUI предпочтительнее моста, если API есть; UIKit — когда нужного контрола нет или это legacy-интеграция.

## 9. Производительность и Instruments

- Порядок работы: ревью кода → гипотезы с привязкой к строкам; профилировать **Release на устройстве**; без трейса не начинать широкий рефакторинг.
- SwiftUI-шаблон Instruments: lanes `Update Groups`, `Long View Body Updates`, `Long Representable Updates`, `Other Long Updates`, `Cause & Effect Graph`; в Xcode 27 — View Hierarchy → «Summary of Updates» (per-view активность, layout-pass и non-cached layout диагностики). Коррелировать с Time Profiler и Hangs/Hitches. На симуляторе SwiftUI-lane может быть пустой — брать Time Profiler.
- `Self._printChanges()` под `#if DEBUG` — какой вход вызвал обновление (`MyView: @self, _count changed`).
- Типовые причины: форматтер/сортировка/фильтр/декод в `body`; `UUID()` или нестабильный `id`; top-level `if/else`, сбрасывающий состояние; широкое чтение модели (обновляется полэкрана); запись геометрии в layout.
- Фиксы: узкие зависимости и `@State`/`@Observable` ближе к листу; стабильная идентичность `ForEach`; тяжёлое — в модель/предвычисление/фон, `@State` — не универсальный кэш; `equatable()` — только если сравнение дешевле пересчёта поддерева и входы — стабильные value-типы; downsample картинок до рендера.
- Утечки: `.memgraph` + `leaks`/`vmmap`/`malloc_history`. Сначала определить ожидаемое время жизни и событие-границу, затем baseline → флоу → пересечение границы → post-flow граф. Различать: недостижимый цикл, достижимое-но-брошенное состояние, легитимный кэш, фрагментацию кучи. `leaks` = 0 не доказывает отсутствие ошибки владения.
- ETTrace — для узкого повторяемого флоу (launch, первый экран, открытие документа): фиксировать commit, конфиг сборки, архитектуру, dSYM UUID, устройство/симулятор, число повторов; sampled-время не выдавать за wall-clock и не сравнивать с другим профайлером. Для широкой картины — Instruments.
- LLDB: `v` вместо `po` (не исполняет код), `bt all`, watchpoint на неожиданную запись, условные брейкпоинты; Xcode 27 — `language swift task tree` для дерева задач.
- Результат: таблица метрик до/после, топ-проблемы по влиянию, оценка усилий.

## 10. Данные: SwiftData / Core Data / CloudKit

**SwiftData**
- `@Model` — только класс (reference semantics); `Observable` генерируется, `ObservableObject`/`@Published` с `@Model` несовместимы.
- `@Query` — только внутри SwiftUI-view; без `.modelContainer` в иерархии он пуст.
- `ModelContext` и модели **не пересекают** границу актора: передавать `persistentModelID` и перезапрашивать в целевом контексте. Фон — `@ModelActor`, в нём обязателен явный `try modelContext.save()`.
- Autosave непредсказуем: `save()` вызывать явно; `hasChanges` перед этим проверять не нужно.
- До первого сохранения `persistentModelID` временный (начинается с `t`) — не полагаться на id до `save()`.
- `#Predicate`: только поддержанные выражения — без `uppercased()`/произвольных методов (есть `localizedStandardContains`), без `for` (есть `contains { }`).
- `@Transient` — с дефолтом, только для дорогого к вычислению; производное — computed property.
- `@Relationship` — на одной стороне (иначе цикл), с явным `inverse:`; `deleteRule` задавать явно (`.cascade`), дефолт `.nullify` оставляет сирот и падает на non-optional свойствах.
- Один `#Unique` на модель, внутри класса; несколько ограничений — массивы key-path в одном `#Unique`; с CloudKit `.unique` запрещён.
- Enum-свойства — `Codable` (ассоциированные значения поддерживаются); имя `description` запрещено; property observers молча игнорируются; `.externalStorage` — подсказка для `Data`, не гарантия.
- Миграция: `VersionedSchema` + `SchemaMigrationPlan` заводить всегда, даже для lightweight.
- `FetchDescriptor`: `relationshipKeyPathsForPrefetching`, `propertiesToFetch`; `fetchCount()` не live-update.
- SwiftData + CloudKit: без `@Attribute(.unique)`, все свойства с дефолтом или optional, все связи optional, без `.deny`; capabilities (iCloud + CloudKit, remote notifications) проверять отдельным вердиктом; development-схему инициализировать только в non-prod, промотировать до релиза, prod-изменения — аддитивные.

**Core Data** (для неперешедших на SwiftData)
- Стек грузить один раз, ошибки показывать до UI.
- `viewContext` — main queue, только чтение и мелкие записи; запись/батчи — background context (`perform`); `NSManagedObject` между потоками не передавать — только `NSManagedObjectID`.
- `NSFetchedResultsController` — для таблиц/коллекций с секциями; `batchDelete`/`batchUpdate` обходят change-notifications → нужен merge.
- Persistent history tracking — когда пишут несколько таргетов/процессов (widget, extension): мержить историю, а не делать полный refetch.
- Сложные изменения схемы — staged migration (`NSStagedMigrationManager`).

**CloudKit**
- Всегда `accountStatus()` и явное состояние `.noAccount`; личные данные — только private DB, public — общий контент приложения.
- Не поллить таймером: `CKDatabaseSubscription` или `CKSyncEngine` (iOS 17+); сохранять change tokens/состояние движка, не начинать каждую выборку с nil-token.
- `CKError`: уважать `retryAfterSeconds`; конфликты — three-way merge `failedRecordSaves` (движок сам их не решает); после частичного успеха не перезапускать полный sync.
- `NSUbiquitousKeyValueStore` — только мелкие настройки, не пользовательские данные.

## 11. Сеть

- `URLSession` с async/await — дефолт; фоновые/durable-трансферы — task/delegate API (система доставляет после suspend/relaunch); Network.framework — для низкоуровневых протоколов, WebSocket/QUIC.
- Всегда проверять `HTTPURLResponse` и код: `URLSession` не бросает на 4xx/5xx, только на транспортных ошибках.
- Конфиг: `timeoutInterval`, `cachePolicy`, `waitsForConnectivity`, `URLSessionConfiguration`; ATS не ослаблять (`NSAllowsArbitraryLoads` — только с обоснованием и исключением по домену).
- Классифицировать ошибки: transport/timeout/отмена, 401 → один refresh, 429/5xx → ограниченный retry с backoff, 4xx — non-retryable. Ретраить только safe/idempotent/явно replayable; refresh-токен не в цикле.
- Отмена: `Task.isCancelled`/`try Task.checkCancellation()` в пагинации, стримах, ретраях; в SwiftUI — `.task`/`.task(id:)`, никаких запросов из `body` и `init`.
- Декодирование — вне main (контекст URLSession по умолчанию не main); на `@MainActor` только публикация состояния.
- Тесты: `URLProtocol`-фикстуры (валидный 2xx, битый 2xx, одноразовый 401, 429/5xx с retry, timeout/offline, отмена, non-retryable 4xx) или протокол-клиент с test double; `URLSession` напрямую не мокать.
- Alamofire/Moya поверх async/await не нужны — эргономического разрыва больше нет; третья сторона только под реально отсутствующую фичу (кэш картинок).
- Codable: `CodingKeys` для переименований/snake_case, `dateDecodingStrategy` явно; разбор ошибок — `DecodingError` + `codingPath` + сырой payload; lossy-декодирование только осознанно, не чтобы прятать нарушение контракта. `URL(string:)` force-unwrap — только для compile-time констант.

## 12. Push и виджеты

- Разрешение: `UNUserNotificationCenter.requestAuthorization(options:)` — системный промпт показывается один раз, повторный вызов возвращает сохранённое решение. Регистрация в APNs (`registerForRemoteNotifications()`) — отдельно от разрешения на алерты; для silent-обновлений нужен background mode `remote-notification`.
- Delegate для foreground-презентации ставить до завершения launch; `willPresent` возвращает опции показа. Иначе алерты в форграунде «исчезают».
- Токен: hex-кодировать все байты; topic, environment и provisioning profile должны совпадать.
- Payload: `aps` + custom-поля; `mutable-content` → Notification Service Extension (вложения, расшифровка); категории/действия — для кнопок.
- Background push — discretionary и throttled (Low Power Mode), это не канал доставки: догонять на входе в foreground.
- WidgetKit: `AppIntentTimelineProvider` (legacy `IntentTimelineProvider` не использовать); `placeholder(in:)` синхронен и с sample-данными; async-работа — в `getTimeline`/`timeline(for:in:)`.
- App Groups обязательны для данных app↔widget (`UserDefaults(suiteName:)` или общий контейнер) — расширение это отдельный процесс.
- Бюджет refresh: `WidgetCenter.shared.reloadTimelines(ofKind:)` батчить, не на каждое изменение; учитывать `TimelineReloadPolicy`.
- Widget-push — сигнал перезагрузки, а не состояние: состояние в shared storage или refetch в провайдере; токены приходят из WidgetKit, не из `UNUserNotificationCenter`.
- Тяжёлая логика — в провайдере, view рендерит готовые значения (процесс с жёстким лимитом памяти).
- Lock Screen рендерит в `.vibrant`/`.accented`, не `.fullColor` — тестировать оба режима.

**StoreKit 2** (если в приложении есть IAP)
- Только `Product`/`Transaction`/`SubscriptionStoreView`/`StoreView`; `SKProduct`/`SKPaymentQueue` — лишь для legacy-OS и по необходимости.
- Слушатель `Transaction.updates` создавать в `App.init` — иначе транзакции, пришедшие до появления пейволла, теряются. Не использовать `verification.unsafePayloadValue`: сначала `checkVerified(verification)`, затем доставка права.
- `transaction.finish()` — только после того, как доставка записана надёжно: недоконченная транзакция вечно всплывает в очереди, а «finish до доставки» теряет покупку.

**App Store / приватность** (детали и чеклисты — `impulse/mobile/references/app-store.md`)
- `PrivacyInfo.xcprivacy` (required-reason API, tracking, собираемые данные), privacy label, политика, ATT и фактическое поведение сети/SDK должны совпадать; манифесты сторонних SDK — тоже часть архива.
- Сборка на SDK 27 обязана иметь launch screen и сценовый жизненный цикл; usage-description должны называть конкретную фичу, а не «для улучшения сервиса».

## 13. Доступность

- Порядок чтения VoiceOver фиксирован: Label → Value → Trait → Hint. Не дублировать тип контрола в label — трейт озвучит роль.
- Тач-таргет ≥ 44×44 pt; смысл не передавать только цветом, жестом или движением — дублировать текстом, формой, иконкой.
- `.accessibilityLabel`, `.accessibilityValue`, `.accessibilityHint`, `.accessibilityAddTraits`/`RemoveTraits`, `.accessibilityElement(children:)`; декоративное — `.accessibilityHidden(true)`.
- Dynamic Type: системные стили (`.body`, `.headline`, `.title`), не фиксированные размеры; на accessibility-размерах менять ориентацию/раскладку (`@Environment(\.dynamicTypeSize)`).
- Focus: после dismissal возвращать фокус на триггер; модальные overlay — с модальной семантикой и escape-действием.
- Реагировать на `accessibilityReduceMotion`, `accessibilityReduceTransparency`, `accessibilityDifferentiateWithoutColor`, `accessibilityContrast`.
- Кастомные кнопки на `.buttonStyle(.plain)` теряют роль — `.accessibilityAddTraits(.isButton)`; сложные списки — custom rotors; Full Keyboard Access — focusable-элементы.
- UI-тесты — по accessibility identifiers; App Store Accessibility Nutrition Labels — подтверждаемые заявления, не «где-то поддержали».

## 14. Локализация и форматирование

- String Catalogs (`.xcstrings`) — дефолт Xcode 15+: `Text("…")`, `Button`, `Toggle`, `Label` дают `LocalizedStringKey` и извлекаются; программные строки — `String(localized:)` / `LocalizedStringResource`. Обычный `String` не извлекается и не локализуется.
- Generated symbols (Xcode 26, catalog v1.1): `Text(.roomAvailable)`; для API-строк — стабильные ручные ключи, не derived-from-copy, иначе правка текста переименовывает идентификаторы и ломает call-sites.
- Плюрализация — вариациями в каталоге, не `if count == 1`; интерполяция в локализуемых строках — через плейсхолдеры каталога.
- Никаких фиксированных ширин: немецкий ~+30% длины, арабский — RTL; `fixedSize(horizontal: false, vertical: true)`; тестировать минимум `de` (длинный) и `ar` (RTL), переключая язык схемой, а не локалью устройства; псевдолокализация — в CI.
- RTL: `leading`/`trailing`, не `left`/`right`; зеркалировать иконки с направлением; проверять `.layoutDirection`.
- Форматирование — `FormatStyle` (`.number`, `.currency(code:)` — ISO-код, не символ, `.percent`, `.dateTime`/`.relative`, `.measurement`), а не legacy `Formatter`; дефолт — локаль пользователя; для ввода/вывода — `ParseableFormatStyle`. Форматирование требует проверки локалей даже там, где перевода нет.

## 15. SwiftLint

- Дефолт — build tool plugin `SimplyDanny/SwiftLintPlugins` (быстрее run-script phase и не мешает инкрементальным сборкам); вариант для больших репо — отдельная CI-джоба.
- Старт с default-правил; конфликтующее с конвенциями команды отключать, opt-in правила включать по одному, просматривая нарушения; `only_rules` — только с причиной.
- Analyzer-правила (нужен build log) — в `analyzer_rules`, гонять в CI.
- Legacy-код: `swiftlint baseline` + запрет роста baseline; гасить порциями.
- Suppressions: `// swiftlint:disable:next <rule>` с причиной рядом; файловый `disable all` — нет.
- CI: strict, тот же конфиг и та же версия тула, что локально; SARIF — для code scanning.
- SwiftLint — про стиль, не про архитектуру; нейминг — из Swift API Design Guidelines.

## 16. Безопасность

- Секреты (токены, refresh, API-ключи, signing) — только Keychain; не `UserDefaults`, не `Info.plist`, не `.xcconfig`, не исходники, не логи; серверные ключи — на сервере. Accessibility class и биометрический гейт — `native.md` §5 и `hardening-mobile.md` §9–10.
- Каждый `SecItemAdd`/`CopyMatching`/`Update`/`Delete` проверяет `OSStatus`; обрабатывать `errSecDuplicateItem` (add-or-update для заменяемого значения), `errSecItemNotFound`, `errSecInteractionNotAllowed` (отложить, не стирать).
- При добавлении всегда задавать `kSecAttrAccessible` или `kSecAttrAccessControl`; секрет, закрытый биометрией, биндится к item через `SecAccessControl`, а не `LAContext.evaluatePolicy()` как единственный гейт (Bool можно перехватить/подменить).
- `SecItem*` — блокирующие: уводить с main actor.
- Logout удаляет только сессионный item, матча class/service/account/access group; `kSecAttrSynchronizable` — false, если синхронизация между устройствами не нужна.
- Предметы Keychain переживают удаление приложения: чистить при первом запуске по маркеру установки; отсутствие флага «вошли» — не разрешение стирать.
- CryptoKit: не переиспользовать AES-GCM nonce с тем же ключом; raw ECDH `SharedSecret` не использовать как ключ (HKDF/X9.63); не `Insecure.MD5`/`Insecure.SHA1`. До кода описать владение ключом, деривацию, хранение, ротацию/восстановление.
- Pinning — через актуальные `SecTrust` API с проверкой hostname/policy; SPKI/CA-pinning с планом ротации.
- Тесты: успех, дубликат, отсутствующий item, заблокированное устройство, симулятор vs устройство, миграция.

## 17. Тесты (Swift Testing)

- Swift Testing — дефолт для unit/integration. XCTest остаётся для performance-измерений, ObjC-исключений и UI-тестов (`XCUIAutomation`; Swift Testing в UI-таргете — с Xcode 27.3).
- `@Test("User can update their display name")`, без `test`-префикса; имя описывает поведение (`fetchUserReturnsNilOnNetworkError`).
- `#expect(...)` — проверки; `#require(...)` — когда дальнейший код зависит от значения (разворачивает optional, бросает). Не писать `#expect(!flag)` — ломает разворачивание макроса; `#expect(flag == false)`. Тест без `#expect` считается пройденным.
- Сьюты — структуры; `@Suite` нужен только чтобы назвать или повесить traits (`@Suite(.tags(.networking))`). `init()` вместо `setUp()`/`tearDown()`; свойства — с дефолтами или своим `init()` без параметров.
- Параметризация: `@Test(arguments: [...])`; две коллекции дают декартово произведение, не zip — для pairwise передавать `zip(a, b)`.
- Параллельность по умолчанию: каждый тест независим от порядка и времени. `.serialized` — только для реально эксклюзивного состояния, не для «последовательности шагов».
- Асинхронность: `confirmation()` и инъекция часов вместо `Task.sleep`; тесты отмены для отменяемых операций; отдельные тесты на throw-пути.
- `withKnownIssue` — для известного бага (тест падает, если баг исчез); `isIntermittent: true` — для флаков в расследовании.
- `@available` — на отдельный тест, не на сьют. `@MainActor` на тест, если тестируется UI-изолированный код; общие хелперы — `Sendable`; моки — через протоколы, не наследование.
- Тестировать поведение, а не реализацию; тесты сети — по фикстурам из §11.

## 18. Swift-язык и API: современные API вместо AI-дефолтов

- `foregroundStyle()` вместо `foregroundColor()`; семантические цвета и системные шрифты для light/dark и Dynamic Type.
- `Button("Add User", systemImage: "plus", action:)` вместо иконки без label; действие — методом, не замыканием с логикой в `body`.
- `ImageRenderer` вместо `UIGraphicsImageRenderer` для рендера view в изображение.
- `TextField("…", axis: .vertical)` вместо `TextEditor`, если не нужен полноэкранный редактор (есть placeholder; минимальная высота — `lineLimit(5...)`).
- Числовой ввод: `TextField("Score", value: $score, format: .number)` + `.keyboardType(.decimalPad)` — одного `keyboardType` мало.
- `Group`, оборачивающий один view, удалять (лишний тип в цепочке модификаторов); в строке `List` ветвление оборачивать в `VStack`, чтобы форма строки не зависела от ветки.
- Идентичность: `Identifiable` у элемента; не `ForEach(books.indices, id: \.self)` и не `enumerated()` по `\.offset`; `ForEach(books.enumerated(), id: \.element.id)` на iOS 26+. Id выделять при сохранении элемента, не в `body` (`Bookmark()` с `UUID()` внутри `ForEach` пересоздаёт строки). `id: \.self` на большой структуре хэширует все поля на строку; id не выводить из редактируемых полей.
- API-дизайн: метки так, чтобы call-site читался фразой (`addSubview(y)`, `fade(from:)`); пары mutating/non-mutating — `sort`/`sorted`, `form…`-префикс; default-аргументы вместо семейства перегрузок; doc-комментарии с `- Parameter`/`- Returns`/`- Throws`.
- `if`/`switch` как выражения; typed throws (`throws(MyError)`); `some` для непрозрачных типов, `any` для экзистенциалов; Regex builder вместо `NSScanner`.
- `TabView` — `Tab(...)` со значением-enum; `NavigationLink(value:)` вместо `NavigationLink(destination:)` в стеках.

## 19. Чеклист перед PR

- [ ] Нет новых `@unchecked Sendable`, `Task.detached`, `DispatchSemaphore` в async-коде; `@MainActor` только на UI-bound типы; тяжёлая работа не на main.
- [ ] `@State` — `private`, инициализация в одном месте; владелец/читатель/биндер/окружение выбраны по таблице §2.
- [ ] В `body` нет форматирования, сортировки, декодирования, создания identity и сетевых вызовов.
- [ ] Все `ForEach`/`List` — стабильные `Identifiable` id; lazy-контейнеры для больших коллекций; `GeometryReader` не внутри них.
- [ ] Навигация — типизированный path + один `navigationDestination`; sheet/alert — item-based; deep link идёт через тот же маппер, что и тап.
- [ ] Glass только на контролах/барах, не в скроллах; `#available(iOS 26, *)` и fallback на месте.
- [ ] Анимации с `value:`; цепочки — через `completion:`; Reduce Motion учтён.
- [ ] A11y: label/value/traits у кастомных контролов, 44×44, Dynamic Type, фокус после dismissal.
- [ ] Строки — через String Catalog; фиксированных ширин нет; проверено на `de` и `ar`.
- [ ] Секреты — в Keychain, `OSStatus` проверяется, `SecItem*` вне main; в логах и `Info.plist` секретов нет.
- [ ] SwiftData/CloudKit: нет `ModelContext` через актор, `save()` явный, CloudKit-схема без `.unique` и императивных связей.
- [ ] Тесты: Swift Testing, `#expect`/`#require` без `!`, error-пути, отмена, без `Task.sleep`; сеть — на `URLProtocol`.
- [ ] Сборка Release на устройстве + SwiftUI-трейс до/после для любого performance-фикса.
