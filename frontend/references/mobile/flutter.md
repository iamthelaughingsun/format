# Flutter: правила проекта, состояние, тесты, сборка

Источник: evanca/flutter-ai-rules.

Репозиторий — набор из 36 скиллов (`SKILL.md` в `skills/<name>/`), которые агент подгружает по описанию задачи; лицензия MIT, правила выведены из официальных доков Flutter/Dart/Firebase и материалов LeanCode. Покрытие: `flutter-best-practices`, `flutter-app-architecture`, `architecture-feature-first`, `bloc`, `riverpod`, `provider`, `flutter-change-notifier`, `effective-dart`, `dart-3-updates`, `testing`, `mocktail`, `mockito`, `patrol-e2e-testing`, `flutter-use-column-row-first`, `flutter-errors`, `flutter-pre-caching`, `accessibility`, `inclusive-design`, `code-review`, `flutter-for-iphone-duo` + 10 Firebase-скиллов и `revenuecat-testing`.
Чего в источнике нет: роутинга как отдельной темы, тем/`ThemeData` как скилла, Bloc/Cubit-специфики сборки и релиза. Эти места ниже помечены явно; канон по ним — в `impulse/mobile/flutter.md`, не переписываю.

## Версии и структура проекта

- Минимальный SDK в `pubspec.yaml`: `sdk: ">=3.13.7 <4.0.0"`, `flutter: ">=3.47.8"` — эти релизы отзывают скомпрометированные промежуточные CA eMudhra (GHSA-frr6-h895-5pxp, TLS MITM). Правка вкомпилирована в движок: одного апгрейда SDK мало, Android/Windows/Linux-сборки надо **пересобрать и передеплоить**; iOS/macOS/web не затронуты.
- Язык — Dart 3: `sealed`/`final`/`interface`/`base`/`mixin` для контроля наследования, паттерны, `switch`-выражения, records, dot shorthands (Dart 3.10+: `padding: .all(16)`, `case .dark`).
- Организация — **feature-first**: `lib/features/<feature>/{bloc,ui,data,widgets}/`, входной виджет `<feature>.dart`. Слои по типам (`lib/blocs/`, `lib/widgets/`, `lib/models/`) — антипаттерн: он размазывает фичу по дереву и блокирует параллельную работу.
- Направление зависимостей: `View → ViewModel/Cubit → Repository → Service`; нижние слои не импортируют верхние, репозитории не зависят друг от друга, UI не ходит в Service напрямую.
- Слои добавляются по мере окупаемости: старт — `view-model → typed API client`; репозиторий — когда нужны кэш, offline или слияние источников; use case — только при слиянии нескольких репозиториев, реальной сложности или переиспользовании. Доменный слой для простого CRUD не делают; полное `data/domain/presentation` для маленького приложения — overkill (это признают и авторы паттерна).
- Фича самодостаточна: общее (дизайн-система, утилиты, доменные модели) — в `lib/common/` или отдельный пакет; фича A не лезет во внутренности фичи B, связь — через события или поднятие кода в shared.
- DI — `provider`, привязанный к поддереву: глобальные зависимости (`ApiClient`, сессия) на корне, фичевые — в entrypoint фичи и в конструктор Cubit. Известный предел: глубокое дерево глобальных `Provider` ловит `StackOverflowError` (flutter#85026) — глобальных держать мало.
- Масштаб (несколько команд/доменов): один **Melos**-монорепо, пакеты по бизнес-доменам вертикально (loans, payments), локальные пакеты по path, владение на уровне команды + технический сквад на общие пакеты и app-пакет; кросс-домен — фасады со стримами (синхронно) или события-уведомления (асинхронно), не event sourcing.
- `flutter_hooks` — для сокращения бойлерплейта `StatefulWidget`; `freezed` — для union-состояний и copyWith; `bloc_presentation` — для one-off событий.

## State management

- База: **Cubit** по умолчанию; `Bloc` — когда нужна трассируемость событий или трансформеры (debounce/throttle). Provider — для мелких приложений и наследия; Riverpod — безопасный дефолт вне Bloc-школы. Сравнение с impulse совпадает, детали ниже — то, чего там нет.
- Состояние — immutable union: либо `sealed class` с `Initial/InProgress/Success/Failure`, либо один класс + enum статуса (когда общих полей много и надо сохранять прошлые данные после ошибки). UI разбирает `switch(state)` исчерпывающе, с деструктуризацией `case LoginSuccess(:final user)`.
- Именование: события Bloc — прошедшее время (`LoginButtonPressed`, `AuthenticationStarted`), состояния — существительные (`LoginInitial`, `LoginSuccess`), база — `BlocSubjectEvent`/`BlocSubjectState`.
- В Cubit/Bloc **никогда** нет `BuildContext`; зависимости только через конструктор — логика тестируется как обычный Dart.
- Одноразовые эффекты (снэкбар, диалог, переход) — не состояние: `bloc_presentation`, иначе ребилд покажет снэкбар дважды.
- Riverpod: `ProviderScope` прямо в `runApp` (не внутри `MyApp`); провайдеры — `final` top-level; `ConsumerWidget`/`ConsumerStatefulWidget`; `ref.watch` только в build, `ref.read` в колбэках, `ref.listen` — по нужде, `ref.onDispose` — очистка. Никогда `ref.watch` в колбэках/методах Notifier.
- Riverpod: `ref.watch(asyncProvider.future)` для ожидания, `ref.read(x.notifier).method()` для вызова методов, `context.mounted` перед `ref` после `await`; параметризованные провайдеры — `autoDispose`; параметры — records или классы с `==`, не `List`/`Map`; кодоген с em `keepAlive: true` для отказа от авто-диспоуза; `ref.refresh` — использовать возвращённое значение; линт `provider_parameters` из `riverpod_lint`.
- Provider/ChangeNotifier: приватные поля + `UnmodifiableListView` наружу, `notifyListeners()` на каждое изменение; `context.watch` в build, `context.read` в колбэках, `context.select` для части состояния; `Consumer`/`Selector` для точечной пересборки; `ProxyProvider`/`ChangeNotifierProxyProvider` для зависимостей; не создавать объект провайдера из переменной, которая меняется; не читать провайдеры в `initState`/конструкторе; `ValueListenableProvider` устарел → `Provider` + `ValueListenableBuilder`.
- 150+ провайдеров на старте — монтировать порциями (например, на splash), а не все сразу.

## Роутинг

- Отдельного скилла по роутингу в источнике нет; выбор библиотеки (auto_route/go_router) — смотри `impulse/mobile/flutter.md`.
- Что есть в источнике: на масштабе — разделять страницу на публичную **target** и приватный **builder** для пакета; все target'ы в одном навигационном пакете, чтобы любой домен мог перейти куда угодно, не завися от пакета-назначения; навигационный API не зависит от Flutter, чтобы Cubit/Bloc могли навигировать без `BuildContext`.
- Адаптив: destinations/selection/draft/scroll держать стабильными при изменении позы/размера; `NavigationRail` на трейлинг-краю вместо нижнего бара для Duo; `MediaQuery.sizeOf(context)` — окно целиком, `LayoutBuilder` — выделенная родителем область; проверять высоту, а не только ширину.
- Flavor'ы/глубокие ссылки завязаны на платформу — см. multi-flavor в `flutterfire-configure` (ниже).

## Виджеты и дерево

- Вместо `Container` — намеренные виджеты (они `const`-able и читаются сразу): `Padding`, `SizedBox`, `ColoredBox`, `DecoratedBox`, `Center`. `Container` — только при реальном комбинировании свойств; осторожно: `Container` кладёт отступы внутрь рамки, ручная связка `DecoratedBox`+`Padding` — нет.
- Виджеты, возвращающие sliver, — с префиксом `Sliver` (`SliverDashboardAppBar`): ошибка «sliver как box» — рантайм, имя — единственная защита; линт `prefix_widgets_returning_slivers` из `leancode_lint`.
- Layout — от констрейнтов наружу: вертикальное — `Column`, горизонтальное — `Row`; `Expanded` (заполнить долю) vs `Flexible` (может взять меньше) vs `Spacer`; `flex: 2` — ровно вдвое от свободного места; `SizedBox` — фиксированные зазоры; `Wrap` — перенос; `ListView` — когда не влезает (Column не скроллится).
- `Expanded`/`Flexible` — только под `Row`/`Column`/`Flex`; ненулевой flex на неограниченной главной оси запрещён (внутри скролла — убрать); вложенной колонке на остаток высоты — `Expanded`; overflow лечится констрейнтами и содержимым, а не `clip`/уменьшением шрифта; контент, который законно не влезает, — скроллить.
- Не жёсткая вёрстка: `Stack` с хардкод-`Positioned`, размеры «как на макете», `transform`/margin вместо потока — только для наложения/бейджей/якорей/минимальных touch-target/ограничения ширины чтения/aspect ratio; намерение — в коде или комментарии.
- Тексты и переменный контент в `Row` — в `Expanded`/`Flexible`; `SafeArea` — от системных вырезов; `MediaQuery.textScalerOf` и длинные/локализованные строки — обязательная проверка.
- `StatelessWidget` по умолчанию; build — только рендер; `const`-конструкторы; шрифты/иконки/брейкпоинты — из темы/констант, не хардкод цветов (исключение — с обоснованием в `// ignore:`).
- Частые рантайм-ошибки: `RenderFlex overflowed` → `Expanded`/`Flexible`; `Vertical viewport was given unbounded height` → `Expanded`/`SizedBox` вокруг `ListView`; `InputDecorator ... unbounded width` → ограничить ширину; `setState() or markNeedsBuild() called during build` → `addPostFrameCallback` или вызов из действия; `ScrollController attached to multiple scroll views` → свой контроллер на скролл; `RenderBox was not laid out` → искать пропавшие констрейнты. Диагностика — Flutter Inspector, «Show guidelines», `debugPaintSizeEnabled = true`.
- A11y: WCAG POUR (Perceivable/Operable/Understandable/Robust); быстрый аудит — клавиатура/фокус-порядок, семантика и озвучка, контраст 4.5:1 (3:1 для крупного), текст-альтернативы, подписи и ошибки форм текстом, размеры целей, отсутствие таймеров без нужды, reduced-motion (не выключать анимацию целиком), reflow на 200% и системном крупном шрифте, ничего чаще ~3 вспышек/сек. Автопроверки (axe/Lighthouse/Accessibility Scanner) ловят около трети — ручной прогон обязателен. Инклюзивность (язык/культура/устройство/цена) — отдельный скилл `inclusive-design`, не смешивать с a11y.

## Dart-код: что требовать в ревью

- Стиль: `dart format .`; фигурные скобки везде; `final`/`const`; строка ≤ 80; относительные импорты внутри пакета; не импортировать `src` чужого пакета и не выходить `/../` из `lib`; приватность по умолчанию; файл — одна ответственность.
- Именование: `UpperCamelCase` для типов, `lowercase_with_underscores` для файлов/пакетов/префиксов, `lowerCamelCase` для переменных; аббревиатуры длиннее двух букв — как слово (`HttpRequest`); не начинать функции с `get`; булевы — положительная форма; `Future<void>` для async без значения.
- Типы: аннотации на полях/возвратах/параметрах, где тип не очевиден; `class`-модификаторы (`final`, `sealed`); generics с явными аргументами; `dynamic` — только осознанно.
- Null-safety через паттерны: `if (userData case final user?)` вместо `!= null` + `!`; деструктуризация `final Point(:x, :y) = point`, `final (lat, lng) = coords`, `final [first, ...] = items`.
- Коллекции декларативно: collection `if`/`for`, spreads, null-aware элементы (`?optionalMessage`), а не `.add()` в цикле.
- `switch`-выражения вместо `if/else`-цепочек; исчерпывающе на `sealed`; guard `when`; `if-case`; в switch не нужен `break`.
- Async: pass-through функции — выражением (`Future<User> getUser() => repo.getUserDetails();`), `async/await` только когда результат реально обрабатывается.
- Логи: структурные параметры (`logger.warning('Failed to sync', error, stackTrace)`), не интерполяция; каждый `// ignore:` — с причиной в той же или предыдущей строке.
- Линты — сразу при старте проекта (`leancode_lint`: `use_padding`, `use_colored_box`, `prefix_widgets_returning_slivers`); повторяемое замечание ревью переводить в линт/анализатор-плагин, а не в комментарий ревьюера.

## Тесты

- Критерий валидности: «может ли этот тест упасть, если реальный код сломан?». Тесты, подтверждающие поведение мока или гарантии языка, — выбросить.
- Структура: `group('<ИмяКласса>', ...)`; `setUp` — создание, `tearDown` — закрытие стримов/контроллеров; один тест — одно поведение; имена через «should …» (`should emit updated list when item is added`).
- Файлы: `test/` зеркалит `lib/`, один файл на источник, `<source_file>_test.dart`.
- Уровни: юнит (`test`, `bloc_test`, `mocktail`) — логика, репозитории, cubit/bloc; виджет-тесты (`flutter_test`, `WidgetTester`) — рендер, жесты, навигация. Бизнес-логику тестировать вне дерева виджетов; по умолчанию — юнит.
- Widget-тесты: оборачивать в `MaterialApp` (нужны `MediaQuery`/`Directionality`); `pump()` vs `pumpAndSettle()`; искать по `Key` (`find.byKey`), а не по локализованному тексту; состояние подсовывать через `whenListen`.
- Моки: `mocktail` без кодогена; `Mock` — только для `verify`/стабов, иначе `Fake` или реальный объект; в `Mock`-класс не добавлять `@override`-реализации; `registerFallbackValue` в `setUpAll` для кастомных типов в `any()`; асинхронные стабы — `thenAnswer`; мокать на границе репозитория, не HTTP/БД. `mockito` — когда нужен кодоген (`dart run build_runner build`) и `verify` с аргументами.
- Матчеры выразительные: `isEmpty`, `startsWith`, `throwsA(isA<FormatException>())`, `completion(equals(42))`; в фикстурах — `Text`/`SizedBox` вместо виджетов дизайн-системы, если тестируется не дизайн-система.
- E2E — **Patrol 4.x**: `patrol_test/`, `patrolTest` вместо `testWidgets`, `$` как тестер, `$(#key)` по ключу, `$('text')`/`$(TextField)`/`$(Icons.x)`, `waitUntilVisible` вместо `Future.delayed`; нативный слой — `$.native.isPermissionDialogVisible()`, `grantPermission()`, `openNotifications()`, `tapOnNotificationBySelector(Selector(textContains: ...))`; секреты через `String.fromEnvironment`; `settleTimeout` в `PatrolTesterConfig` для медленного CI; гонять `patrol test --target ...` до коммита, `--device chrome --web-headless true` для CI.
- E2E — критерии приёмки внутри стори, пишутся вместе с фичей; на каждом билде — минимальный набор, полный — периодически.
- Golden имеет смысл для геометрии/клиппинга/прозрачных ассетов на брейкпоинтах (рендер кадра или golden), но фиксирует принятое решение, а не находит новое.

## Сборка, flavor'ы, релиз

- Источник по сборке/релизу тонок (сам признаёт: flavoring, monitoring, CI/CD — «нужны собственные решения»). Что есть:
- Multi-flavor: `flutterfire configure --ios-out=ios/flavors/dev/GoogleService-Info.plist ...`, инициализация Firebase по flavor через `String.fromEnvironment('FLUTTER_APP_FLAVOR')`/`DefaultFirebaseOptions` с `throw UnsupportedError` на неизвестный flavor; импорты конфигов — с namespace-алиасами (`as dev`); проверять обе сборки, debug и release.
- Релизное доказательство по платежам: физические устройства по каждой платформе, sandbox/лицензионный тестер, SDK-лог до конфигурации, запись платформы, версии SDK, offering и политики restore; Purchase Tester для изоляции SDK/каталога.
- Monorepo: задачи через Melos (bootstrap/test/format/lint, версии, changelog); часть команд Flutter берёт file lock — параллелить осторожно.
- CI: обязательный шаг — пересборка при подъёме SDK (см. версии), иначе фикс TLS-уязвимости не уедет (iOS/macOS/web не затронуты).

## Хранилище: shared_preferences, Drift, SQLite

- KV (`shared_preferences`) — конфигурация и пользовательские настройки.
- Реляционное — `drift` или `sqflite`; доступ только из репозитория, который отвечает за кэш, ошибки и refresh.
- Offline-first: репозиторий комбинирует локальный и удалённый источник; типовой паттерн — remote → записать в кэш → вернуть, при ошибке отдать кэш; оптимистичные обновления — сначала UI, потом подтверждение сервера (и откат/перезагрузка при отказе).
- **Isar** в источнике не упоминается вовсе — правила по нему брать неоткуда, не выдумывать; для него действуют те же границы: репозиторий как SSOT, никаких запросов из виджетов.

## Сеть

- Сервис обёртывает эндпоинты, парсит типизированный ответ, состояния не держит; ошибки — исключением (`HttpException` при не-200), не `bool`-флагом.
- Предпочтителен backend-for-frontend: типизированный эндпоинт на экран (`GetCommentSection(postId: ...)`), а не общий REST с перезабором лишнего.
- Cubit может звать типизированный API-клиент напрямую; репозиторий появляется как решение фичи, когда нужны кэш, offline или слияние источников.
- Контракты — генерация клиента из строго типизированного описания, владелец — бэкенд; несовпадение типа ловится компилятором, а не QA; версионирование схемы — git-теги/коммиты.

## Локализация

- По умолчанию — `flutter_localizations` + `intl`, gen-l10n: `l10n.yaml`, `.arb` в app-пакете, хелпер `context.l10n`.
- Строки в переиспользуемые UI-пакеты передаются конструктором (`SettingsPageStrings.fromL10n(context.l10n)`), а не импортом локализации приложения: пакет владеет вёрсткой и взаимодействием, приложение — локализацией, роутингом, состоянием.
- Свой `.arb` пакету — только если это публикуемый пакет со стабильными строками, переводимыми независимо; фичевым пакетам в монорепо — строки от хоста.
- Пикер языка не показывать при одном поддерживаемом locale (`showLanguageSelector: AppLocalizations.supportedLocales.length > 1`); сначала второй `.arb`, потом UI выбора; locale хранить в settings-cubit и прокидывать в `MaterialApp`.
- Альтернатива с типизированными ключами (slang/easy_localization) — см. `impulse/mobile/flutter.md`.
- На масштабе: TMS (например, Phrase) на `.arb`, экспорт/импорт в VCS, теги по релизам, глоссарии; владелец текста — продукт, разработчик только подключает.

## Темы

- Отдельного скилла по темам/`ThemeData` в источнике нет. Что следует из правил: цвета/шрифты/иконки и геометрия — из темы и констант, не из хардкода; `ThemeExtension`/«тема как контракт» — не описано; исключение по цвету — только через `// ignore:` с причиной (пример: брендовый чёрный).
- Контраст и смысл не только цветом (ошибка = красный + иконка/текст) — требования a11y, а не темы.
- Пикер темы/локали живёт в settings-cubit и прокидывается в `MaterialApp`.

## Производительность (что именно тут)

- Кэш протухал: `const`-конструкторы, локальные зоны пересборки и `use_build_context_synchronously` — в `impulse/mobile/flutter.md`, не дублирую.
- Pre-cache только то, что пользователь вот-вот увидит (следующие 1–2 экрана): логотип, hero первого экрана, аватар, первый список, основные варианты шрифта, мелкий локальный конфиг, переводы первого кадра, первый API-запрос, Lottie/Rive, который виден сразу. Не precache'ить: все картинки/галереи/ленты, все иконки, все маршруты, крупные анимации не на первом плане — это замедляет старт и жрёт память.
- Шрифты: `GoogleFonts.pendingFonts([...])` до первого текста (или бандл критичных шрифтов); на web — HTML-`preload` для критичных загрузок, `precacheImage` для кэша Flutter, бандл критичных шрифтов, отложенные эмодзи (иначе fallback-шрифт на первом кадре).
- `ShaderWarmUp` (`PaintingBinding.instance.shaderWarmUp`) — только если профайлинг показывает shader-compilation jank и есть тяжёлая custom-отрисовка; «на всякий случай» не ставить (общий взгляд на Impeller — в impulse).
- Flutter Web: мысленный сдвиг — старт определяется браузерной загрузкой; важны preload критичных файлов, порядок рендер-файлов, отказ от эмодзи на первом кадре, `index.html`-preload блок.
- Инструменты, которые источник упоминает для перфа: DevTools/Flutter Inspector, `debugPaintSizeEnabled`; ревью-чеклист — «нет лишних пересборок и O(n²) на больших списках».

## Чеклист ревью (порядок важности)

1. Логика в правильном слое? `BuildContext` в бизнес-логике? UI не ходит в Service?
2. Состояние — immutable union, все случаи обработаны, one-off эффекты — не состояние?
3. Фича самодостаточна, не залезает во внутренности соседних фич?
4. Виджеты намеренные (не `Container`-свалка), sliver'ы с префиксом, современный Dart, констрейнты не сломаны?
5. Тесты на логику есть, они читаемые и малозависящие (не тестируют мок)?
6. `// ignore:` без причины, интерполяция в логах, расползающиеся deprecated-паттерны?
7. Файл в правильном каталоге/с правильным именем/одной ответственностью; `.g.dart`/`.freezed.dart` не правились руками и актуальны; `typedef`/абстракции без преждевременного бойлерплейта.
8. Перед ревью: ветка не основная, не отстала от target, конфликты закрыты; по каждому изменению понятно «зачем» — если нет, дочитать связанные методы и сказать, какие файлы/методы разобраны, а что осталось неясным (это фиксируется в отчёте, догадки не выдаются за понимание).

## Команды из источника

- Форматирование: `dart format .`.
- Кодоген: `dart run build_runner build` (mockito; freezed/кодоген Riverpod — по проекту).
- E2E: `patrol test`, `patrol test --target patrol_test/login_test.dart`, `patrol develop -t patrol_test/x_test.dart` (живой режим), `patrol test --device chrome`, `--web-headless true`, `--tags android`.
- Монорепо: задачи Melos (bootstrap / test / format / lint, релизные версии и changelog) — одна каноническая точка входа для локали и CI.
- Мульти-flavor Firebase: `flutterfire configure` с `--ios-out`/`--android-out` на flavor (см. `flutterfire-configure`).
- Запуск шейдер-вармапа — не команда, а присваивание `PaintingBinding.instance.shaderWarmUp` до `runApp` (только по профайлингу).

## Быстрая карта: где что лежит в источнике

- Архитектура и слои — `flutter-best-practices/references/architecture-layers.md`, `flutter-app-architecture`, `architecture-feature-first`.
- Фича и DI — `flutter-best-practices/references/feature-structure.md`.
- Стиль и линты — `dart-coding-practices.md`, `effective-dart`, `leancode_lint`.
- Состояние — `bloc`, `riverpod`, `provider`, `flutter-change-notifier`.
- Тесты — `testing`, `mocktail`, `mockito`, `patrol-e2e-testing`.
- Вёрстка/адаптив — `flutter-use-column-row-first`, `flutter-for-iphone-duo`, `flutter-errors`.
- Старт и перф — `flutter-pre-caching`.
- Доступность — `accessibility`, `inclusive-design`.
- Ревью — `code-review`.
- Масштаб/монорепо — `enterprise-scale.md`, `localization-package-boundaries.md`.

## Ограничения источника

- Нет: выбора роутера и его API, `ThemeData`/тёмной темы как темы, ISAR, flavor-менеджмента вне Firebase, CI-пайплайна, регламента версионирования API. Не оставлять впечатления, что эти вопросы решены этим файлом.
- Спорные/зависящие от школы места: `provider` vs `riverpod` vs `bloc` — источник не выбирает единственного победителя; полное слоение признано overkill для малого; `freezed`/`hooks` — рекомендация, а не догма.
- Числа и версии (SDK ≥3.13.7/≥3.47.8, Patrol 4.x, Dart 3.10+ для dot shorthands) — как в источнике; перед применением сверять с актуальными доками.
