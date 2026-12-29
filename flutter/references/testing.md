# Тесты во Flutter
Источник: MADTeacher/mad-agents-skills (flutter-testing, MIT); kevmoo/dash_skills (dart-test-fundamentals, Apache-2.0); evanca/flutter-ai-rules (MIT).

## Критерий и уровни

- Критерий валидности: «может ли этот тест упасть, если реальный код сломан?». Тесты, подтверждающие поведение мока или гарантии языка, — выбросить; тест, повторяющий константу/литерал конфига (change-detector), — удалять при изменении конфига, а не обновлять.
- Сломанный или флакующий тест хуже отсутствующего: он даёт ложную уверенность и тормозит изменения. Не писать тесты «по памяти» — сначала `pubspec.yaml`, существующий `test/`, `integration_test/`, `test_driver/`, сгенерированные моки, способ state management, абстракции платформы, команды CI.
- Пирамида: **юнит** (`test`, `bloc_test`, `mocktail`) — функции, репозитории, сервисы, редьюсеры, view-model; **widget** (`flutter_test`, `WidgetTester`) — рендер одного виджета, формы, жесты, навигационные шеллы, семантика, адаптив; **integration/E2E** — сквозные сценарии на устройстве/эмуляторе, нативный слой, перф, скриншоты, браузер; **golden** — геометрия/клиппинг/прозрачные ассеты на брейкпоинтах.
- По умолчанию — юнит. Бизнес-логику тестировать вне дерева виджетов; виджет-тест — только рендер/жесты/навигация; E2E — только то, что нельзя проверить ниже (реальное устройство, плагин, перф).
- Приёмка: критерии внутри стори, тесты пишутся вместе с фичей; на каждом билде — минимальный набор E2E, полный — периодически.
- Тестировать пользовательское поведение и публичные контракты: не проверять приватные методы, внутренности виджета и число пересборок (исключение — перф-задача).

## Файлы, группы, жизненный цикл

- Файлы: `test/` зеркалит `lib/`, один файл на источник, `<source_file>_test.dart`; тестгруппы по функциональности (`test/counter/counter_test.dart`, `counter_operations_test.dart`). Обязательный суффикс `_test.dart` — иначе раннер не подхватит.
- Порядок в файле: импорты → `void main()` → `group`/`test` в порядке вызова → приватные фейки, моки, константы, хелперы внизу (Dart разрешает forward references).
- `group('Counter', ...)` — `PascalCase` по имени класса; вложенные группы допустимы, описания склеиваются (`Group Test`). Одиночный `group` на весь файл не обязателен; существующие группы в чужом коде не переформатировать без просьбы.
- Имена: «should …», ожидаемый результат в описании (`should emit updated list when item is added`, `throws StateError`, `adds API key to URL`), без префикса `test`. Имя должно читаться вместе с именем группы.
- Именованные параметры (`testOn`, `timeout`, `skip`) — сразу после описания, до колбэка: `test('description', testOn: 'vm', () { ... })`.
- `setUp` — перед каждым `test` в группе и вложенных группах (создание/сброс состояния), `tearDown` — после каждого (закрыть стримы, диспозить контроллеры, снять мок-хендлеры), `setUpAll`/`tearDownAll` — один раз на группу. Мутабельное состояние между тестами не шарить без сброса; тесты независимы друг от друга.
- Ресурсы, созданные внутри теста (`File`, `Directory`, контроллер), — `addTearDown(() => ...)` сразу после создания, вместо `try-finally`; для `setSurfaceSize(null)` в виджет-тестах — тоже `addTearDown`.
- Arrange-Act-Assert, один тест — одно поведение (по возможности одна проверка), тесты быстрые и детерминированные; граничные случаи — пустые списки, `null`, ошибки, таймауты.
- Общее: крупные фейки/моки — в `test/src/`; в фикстурах, если тестируется не дизайн-система, — `Text`/`SizedBox`, а не виджеты дизайн-системы.

## `dart_test.yaml` и запуск

```yaml
platforms: [vm, chrome]
tags:
  integration:
    timeout: 2x
timeouts: 2x
```
- Теги: в коде `@Tags(['integration'])` перед импортом; запуск `dart test --tags integration`. Платформы — vm, chrome, node.
- Запуск: `flutter test`, `flutter test test/counter/counter_test.dart`, `flutter test --coverage`, `flutter test --verbose`, `flutter test --name "value increments"` / `--plain-name "subtree"`; чисто Dart-пакеты — `dart test`, `dart test --name "substring"`.
- После правки кода/тестов — сначала самая узкая команда (`flutter test test/my_widget_test.dart`, `flutter test --plain-name "..."`); после флаки-фикса — прогнать тот же тест повторно/с рандомизацией, если есть.
- Устаревшее, не использовать: `--no-sound-null-safety`, `flutter test --platform ...`, `tester.trace`, `tester.takeScreenshot`, `captureNamed`, `flutter pub run build_runner build` (только `dart run build_runner build`).
- Если валидация не запускается (нет устройства/браузера/сети/кодогена) — сообщить точную команду, что не проверено и какой риск остался, а не выдавать правку за проверенную.

## `package:test`: матчеры, исключения, стримы

- Импорт: `package:flutter_test/flutter_test.dart` для widget/integration (биндинги включены), `package:test/test.dart` — только для чистого Dart без Flutter bindings.
- Базовое: `test('description', () { ... })`, `expect(result, expectedValue)`; паттерн — Arrange / Act / Assert.
- Матчеры: `equals`, `isNot`, `isNull`/`isNotNull`, `greaterThan`/`lessThan`/`greaterThanOrEqualTo`/`lessThanOrEqualTo`, `isA<String>()`, `contains`, `startsWith`, `endsWith`, `matches(RegExp(r'\d+'))`, `isEmpty`/`isNotEmpty`, `hasLength(3)`, `orderedEquals([1, 2, 3])`, `unorderedEquals`, `completion(equals(42))`. Свой матчер — наследник `Matcher` с `matches(item, matchState)` и `describe(Description)`.
- Исключения: `expect(() => calculator.divide(10, 0), throwsArgumentError)`; с деталями — `throwsA(isA<ArgumentError>().having((e) => e.message, 'message', contains('zero')))`; вместо `expect(x == y, isTrue)` и ручного `try { ...; fail(...) } catch (e) {}`.
- Асинхронность: `test('...', () async { ... await fetchData(); expect(...); })`; не использовать реальный `Future.delayed` как ожидание — `package:fake_async` (`fakeAsync`), управляемые `Completer`, инжектируемые clock/runner; контролируемое время — `withClock(Clock(() => DateTime(2024, 1, 1)), ...)` из `package:clock`.
- Стримы: `expectLater(stream, emitsInOrder([1, 1, 1]))` до добавления значений, затем закрыть контроллер; не оставлять `stream.listen(expectAsync1(...))` без распространения ошибок.
- Запрещённые в юнит-тестах «спящие» проверки времени: `Stopwatch` и `lessThan(100)` — тест таймингов хрупкий; проверять завершение операции.
- Проверять поведение, а не реализацию: `expect(counter.value, 1)` вместо `verify(counter._update())`.
- Реальные зависимости, чтобы тест умел падать: `package:test_descriptor` (`d.sandbox`, `d.dir`, `d.file`) или `Directory.systemTemp.createTempSync()` (удаление через `addTearDown`), in-memory БД, loopback `HttpServer`, `package:http/testing.dart` (`MockClient`), `@TestOn('browser')` для DOM/JS/Wasm.
- Контракты пакета проверять через публичный entrypoint (`package:<pkg>/<pkg>.dart`); внутренние deep-модули (`lib/src/`) — прямым импортом для edge case'ов. Тонкие одно-вызывающие хелперы — через владеющий модуль.

## Widget-тесты

- Каркас: `testWidgets('...', (tester) async { await tester.pumpWidget(const MyWidget()); expect(find.text('Hello'), findsOneWidget); });`.
- Всегда оборачивать в `MaterialApp` (нужны `MediaQuery`/`Directionality`/тема): `pumpWidget(MaterialApp(home: Scaffold(body: MyWidget())))` — иначе `WidgetTester.pumpWidget() called with a widget that doesn't include a MaterialApp`. Для виджетов с роутами — `MaterialApp(initialRoute: '/', routes: {...})`.
- `await tester.pump()` — один кадр (и после `tap`/`enterText`); `await tester.pump(const Duration(milliseconds: 100))` — кадр через время (анимации по шагам); `await tester.pumpAndSettle()` — ждать, пока все анимации/таймеры утихнут. При бесконечной анимации (лоадер, пульс) `pumpAndSettle` даёт `TimeoutException` — использовать `pump()`.
- Finders: `find.text`, `find.textContaining`, `find.textRegExp`, `find.byType`, `find.byKey(const Key('my-button'))`/`ValueKey('counter')`, `find.byIcon(Icons.add)`, `find.byWidget(instance)`, `find.ancestor(of: ..., matching: find.byType(Column))`. Ключи — основной способ поиска: не привязываться к локализованному тексту. Ожидания: `findsOneWidget`, `findsWidgets`, `findsNothing`, `findsNWidgets(3)`.
- Действия: `tester.tap(finder)`, `tester.longPress(finder)`, `tester.drag(finder, const Offset(0, -300))`, `tester.fling(finder, Offset(0, -5000), 10000)` (плюс `pumpAndSettle`), `tester.enterText(finder, 'text')`, `tester.scrollUntilVisible(find.byKey(...), 500.0)`.
- Состояние читать типизированно: `tester.widget<Opacity>(find.byType(Opacity)).opacity`, `tester.getSemantics(find.byType(ElevatedButton))` — `semantics.label`, `semantics.hasAction(SemanticsAction.tap)`; не `find.byType(...).evaluate().first.widget as Text`.
- Формы: `GlobalKey<FormState>()`, `TextFormField(key: const Key('email'), validator: ...)`, после `tap` — `pump()` и проверка текста ошибки; успешная валидация — ошибка исчезает.
- Навигация: `pumpWidget(MaterialApp(routes: ...))` → `tap` → `pumpAndSettle` → старый экран `findsNothing`, новый `findsOneWidget`.
- Размеры/ориентация: `await tester.binding.setSurfaceSize(const Size(400, 800))`, в конце `addTearDown(tester.binding.setSurfaceSize(null))`.
- Состояние/провайдеры: подсовывать состояние явно — через `BlocProvider`/`ProviderScope(overrides: ...)`/инъекцию готового стейта; для стримов/Bloc — `whenListen(states, ...)` из `mocktail`/стаб стрима, а не реальный таймер. Не ре-пумпить приложение со скрытым состоянием, чтобы «симулировать» сеть/права/персистентность, и не менять surface size ради этого — `Fake`/хук/реальная цель.
- Ре-пумп `pumpWidget(const SizedBox.shrink())` + `pumpWidget(MyApp(sameStore))` — способ проверить персистентность на инжектированном фейке.
- Отладка: `debugDumpApp()`, `debugPrint(tester.widgetList(...))`, `flutter test --verbose`.

## Моки и тест-дубли

- Мокать на границе: внешние зависимости, репозиторий, платформа/плагин — не внутреннюю логику и не HTTP-клиент/БД «через слой». Мокать только необходимое; сложные моки — признак плохого дизайна.
- `mocktail` — без кодогена: `class MockRepo extends Mock implements Repo {}`; `Mock` — только для `verify`/стабов, иначе `Fake`/реальный объект; в `Mock`-класс не добавлять `@override`-реализации. Стаб — `when(mock.get(any())).thenAnswer((_) async => user)` (асинхронное — всегда `thenAnswer`, не `thenReturn`); `registerFallbackValue` в `setUpAll` для кастомных типов, попадающих в `any()`.
- `mockito` — когда нужен кодоген: `dev_dependencies: build_runner`, `mockito`; `@GenerateMocks([ApiClient, UserRepository])` → `import 'user_repository_test.mocks.dart'` → `dart run build_runner build`. После добавления/изменения моков — `build_runner` до прогона тестов. `verify(mock.getUser('123')).called(1)`.
- Стабы/верификация (mockito): `thenReturn`, `thenThrow(Exception(...))`, `thenAnswer((_) async => ...)`, цепочки `thenReturn('first').thenReturn('second').thenThrow(...)`, `argThat(allOf(isA<String>(), contains('@')))`, `captureAny`, `verify(...).called(n)`, `verifyNever(...)`, `verifyInOrder([...])`, `verifyNoMoreInteractions(mock)`, `verifyNoInteractions(other)`.
- Выбор матчера: конкретные значения вместо `any`, где возможно; `verify` — по контракту, не по каждому взаимодействию.
- Платформенные каналы: `TestWidgetsFlutterBinding.ensureInitialized()`, затем `TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler(const MethodChannel('...'), (call) async {...})` в `setUp`, и `setMockMethodCallHandler(channel, null)` в `tearDown`; в дефолтной ветке — `throw MissingPluginException()`. Аргументы — `call.arguments as Map`. Это же лечение `MissingPluginException`.
- State management: Bloc тестировать по `expectLater(bloc, emitsInOrder([Initial(), Incremented()]))` + `bloc.add(...)`; `ChangeNotifier` — подписка `addListener` и проверка вызова; лучше — `bloc_test`/реальные Cubit'ы, а не мок состояния.

## Интеграционные тесты и E2E

- `integration_test`: `dev_dependencies: integration_test (sdk: flutter)`, `flutter_test (sdk: flutter)`; `IntegrationTestWidgetsFlutterBinding.ensureInitialized()` в `main`, дальше обычные `testWidgets`. Драйвер для `flutter drive`/браузера/скриншотов/перф-репортов: `test_driver/integration_test.dart` с `Future<void> main() => integrationDriver();`.
- Запуск: `flutter test integration_test/`, `flutter test integration_test/my_test.dart`, `flutter test -d <device-id> integration_test/my_test.dart`; браузер/драйвер — `flutter drive --driver=test_driver/integration_test.dart --target=integration_test/my_test.dart -d chrome`. Отчёты: `--reporter expanded`, `--reporter json > test-results.json`.
- Перф: `binding.watchPerformance(() async { ... }, reportKey: 'scrolling_performance')`, `binding.traceAction(...)` (таймлайн анимации), счётчик сборок через `Builder` (проверка, что не пересобирается), память — `ProcessInfo.currentRss` на нативных целях. Скриншоты: `convertFlutterSurfaceToImage()` + `pump()` (Android) → `takeScreenshot('name')`.
- Патруль 4.x: `patrol_test/`, `patrolTest` вместо `testWidgets`, `$` — тестер, `$(#key)` по ключу, `$('text')`/`$(TextField)`/`$(Icons.x)`; ожидания — `waitUntilVisible`, не `Future.delayed`; нативный слой — `$.native.isPermissionDialogVisible()`, `grantPermission()`, `openNotifications()`, `tapOnNotificationBySelector(Selector(textContains: ...))`.
- Patrol настройки: секреты — `String.fromEnvironment`; в CI — `settleTimeout` в `PatrolTesterConfig` для медленного раннера; команды: `patrol test`, `patrol test --target patrol_test/login_test.dart`, `patrol develop -t patrol_test/x_test.dart` (живой режим), `patrol test --device chrome --web-headless true`, `--tags android`.
- CI обязателен для интеграционных (устройство/эмулятор); локально гонять `patrol test --target ...` до коммита. Сеть/права/платежи/глубокие ссылки проверять на реальном устройстве, на фейках — только контрактные ветки.

## Golden

- Golden уместен для геометрии, клиппинга и прозрачных ассетов на брейкпоинтах (рендер кадра или golden-снимок); фиксирует уже принятое решение, а не находит новое.
- Golden не заменяет поведенческий виджет-тест: семантику/текст/состояния проверять обычными `expect` по finder'ам — иначе изменение пикселей не объясняет поведение.

## Частые ошибки и фикс

- `A RenderFlex overflowed by N pixels`: ребёнок Row/Column шире родителя → обернуть в `Expanded`/`Flexible` (текст в Row — всегда в `Expanded`/`Flexible`).
- `Vertical viewport was given unbounded height`: `ListView` в `Column` без высоты → `Expanded` вокруг списка или `shrinkWrap: true`.
- `An InputDecorator ... cannot have an unbounded width`: `TextField`/`TextFormField` в `Row` → `Expanded` или `SizedBox(width: 200, ...)`.
- `setState() or markNeedsBuild() called during build`: `setState`/`showDialog` прямо в `build` → `WidgetsBinding.instance.addPostFrameCallback` или вызов из действия/`onPressed`.
- `Incorrect use of ParentDataWidget`: `Expanded`/`Flexible` — только под `Row`/`Column`/`Flex`, `Positioned` — под `Stack`, `TableCell` — под `Table`.
- `pumpWidget called with a widget that doesn't include a MaterialApp`: обернуть в `MaterialApp` (см. выше).
- `No Finder found`/`Test failed: no elements found matching the finder`: неверный текст/тип (`TextButton` vs `ElevatedButton`) → правильный finder; контент не успел собраться → `pumpAndSettle()` (или `pump` при бесконечной анимации); проверить `button.evaluate().isNotEmpty`, иначе `fail('Button not found')`.
- `MissingPluginException`: плагин не зарегистрирован в тесте → мок-хендлер `MethodChannel` в `setUp`, сброс `null` в `tearDown`.
- `TimeoutException after 0:00:05`: `pumpAndSettle()` ждёт бесконечно или операция не завершилась → `pump()` вместо settle, `timeout: const Timeout(Duration(minutes: 1))` у `testWidgets`, убрать бесконечный цикл.
- `RangeError: Index out of range`: тест лезет за границу списка → проверять длину/пустой случай, тестировать обработку пустоты.
- Флак: не гонять реальные таймеры/сеть/ОС-диалоги; фиксировать `whenAnswer`/`Fake`; повторный прогон теста обязателен после починки.

## Не делать

- Не проверять приватные методы, внутренности виджета, число ребилдов без перф-задачи; не тестировать мок (`verify` на собственном стабе).
- Не мокать то, что должно ломать тест: реальные контракты (парсеры, репозитории) и first-party fakes — иначе тест зелёный при сломанном продукте.
- Не «лечить» флак `Future.delayed`, увеличением таймаута или `sleep`; не подменять сеть/права/персистентность через размер поверхности и ре-пумп со скрытым состоянием.
- Не тащить кодоген ради мока там, где хватает `mocktail`/`Fake`; не оставлять `Mock`-класс с `@override`-реализациями.
- Не использовать устаревшие API/команды (`tester.trace`, `tester.takeScreenshot`, `captureNamed`, `flutter pub run build_runner build`, `--no-sound-null-safety`, `flutter test --platform`).
- Не путать `package:test` и `package:flutter_test`: первое — только для чистого Dart без биндингов; виджет-тесты — только на `flutter_test`.
