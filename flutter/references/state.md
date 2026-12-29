# Состояние во Flutter
Источник: evanca/flutter-ai-rules (riverpod, flutter-change-notifier, MIT); MADTeacher/mad-agents-skills (flutter-architecture, MIT).

## Выбор

- Один дефолт на проект, не меню: **Cubit** — база; `Bloc` — когда нужна трассируемость событий или трансформеры (debounce/throttle); `Provider`/`ChangeNotifier` — мелкие приложения и наследие; Riverpod — безопасный дефолт вне Bloc-школы.
- Слой состояния фичи — `ViewModel`/`Cubit`: `View → ViewModel/Cubit → Repository → Service`, низ не импортирует верх, UI не ходит в Service.
- DI — `provider`, привязанный к поддереву: глобальные (`ApiClient`, сессия) на корне, фичевые — в entrypoint фичи и в конструктор Cubit; глобальных держать мало (глубокое дерево ловит `StackOverflowError`, flutter#85026).
- Состояние живёт в фиче (`lib/features/<feature>/bloc/`), не в общих `lib/blocs/`: фича самодостаточна, соседние фичи используют только её entrypoint-виджет.

## Riverpod

- `ProviderScope` оборачивает приложение прямо в `runApp`, не внутри `MyApp`:
  ```dart
  runApp(const ProviderScope(child: MyApp()));
  ```
- Все провайдеры — `final` top-level переменные; вид по типу возврата: `Provider`, `FutureProvider`, `StreamProvider` (кодоген: `@riverpod`, `Ref ref`).
- Для доступа к провайдерам — `ConsumerWidget`/`ConsumerStatefulWidget` вместо `StatelessWidget`/`StatefulWidget`; `ref` приходит в `build(BuildContext context, WidgetRef ref)`.
- `ref.watch` — реактивно, только в build; `ref.read` — разово, в колбэках и методах Notifier (не в build); `ref.listen` — императивная подписка, предпочитать `watch`; `ref.onDispose` — очистка состояния.
- **Нельзя** `ref.watch` в колбэках, слушателях, `Timer`, `State.initState` и методах Notifier, кроме `build` — там `ref.read`.
- `ref.watch` после `await` внутри async-провайдера — допустимо: провайдер всё ещё строится.
- Методы Notifier из UI — `ref.read(yourNotifierProvider.notifier).method()`; после `await` в async-колбэке проверить `context.mounted` до обращения к `ref`.
- Ожидание async-провайдера — `ref.watch(asyncProvider.future)`; провайдер вычисляется один раз, результат кэшируется и делится между всеми слушателями.
- Параметризованные (families): `autoDispose` обязателен; несколько параметров — records (`(String id, int page)`) или кодоген; `List`/`Map` не передавать (нет `==`) — `const`-коллекции, records или классы с правильным равенством; линт `provider_parameters` из `riverpod_lint`.
- Автодиспоуз: с кодогеном состояние уничтожается по умолчанию, отказ — `keepAlive: true`; без кодогена — наоборот, хранится, включить — `.autoDispose`. Состояние всегда уничтожается при пересчёте провайдера.
- Временное удержание — `ref.onCancel` + `final link = ref.keepAlive(); Timer(..., link.close);`; в `ref.onDispose` не побочные эффекты и не мутация других провайдеров.
- `ref.invalidate(provider)` / `ref.invalidateSelf()` для сброса; `ref.refresh(provider)` — всегда использовать возвращённое значение.
- Провайдеры ленивы; eager-инициализация — `ref.watch` в `Consumer` под `ProviderScope` в публичном виджете (не в `main()`), чтобы тесты вели себя так же.
- Побочные эффекты — не в конструкторах/build провайдеров; в Notifier: `state = const AsyncLoading()`, затем `state = await AsyncValue.guard(() async { ... })`; UI обязан обрабатывать loading и error; `AsyncValue.requireValue` для прямого чтения.
- 150+ провайдеров на старте монтировать порциями (например, на splash), а не все сразу.
- Тесты: новый `ProviderContainer`/`ProviderScope` на каждый тест, `addTearDown(container.dispose)`, `container.listen` (не `read`) для `autoDispose`, `overrides` с fakes; мокать зависимости (репозитории), а не Notifier; Notifier-мок — только наследованием; контейнер в виджет-тесте — `ProviderScope.containerOf(tester.element(...))`.

## ChangeNotifier / Provider

- Модель наследует `ChangeNotifier`, состояние приватное, наружу — `UnmodifiableListView`:
  ```dart
  final List<Item> _items = [];
  UnmodifiableListView<Item> get items => UnmodifiableListView(_items);
  ```
- `notifyListeners()` на каждое изменение; виджеты не мутировать напрямую — перестраивать с новыми данными.
- Общее состояние — выше в дереве, чем виджеты-потребители; `ChangeNotifierProvider(create: (context) => CartModel())` сам диспозит модель; несколько — `MultiProvider`.
- `context.watch` в build; `context.read` и `Provider.of<T>(context, listen: false)` в колбэках (`onPressed`) для вызова методов; `context.select` для части состояния; `Consumer<T>` с явным типом и `child` для независимых поддеревьев; `Selector` — точечная пересборка.
- `Consumer` ставить как можно глубже и не оборачивать большое поддерево, если зависит малая часть; `child` строится один раз.
- `ProxyProvider`/`ChangeNotifierProxyProvider` — зависимости одного провайдера от другого.
- Чего не делать: читать провайдеры в `initState`/конструкторе; создавать объект провайдера из переменной, которая меняется; `ValueListenableProvider` устарел → `Provider` + `ValueListenableBuilder`.
- Тест модели — юнит: подписаться `addListener`, изменить состояние, проверить данные и факт нотификации.

## Cubit / Bloc

- Состояние — immutable union: `sealed class` (или `freezed`) с `Initial/InProgress/Ready/Failure`; либо один класс + enum статуса, когда общих полей много и надо сохранять прошлые данные после ошибки.
- UI разбирает `switch (state)` исчерпывающе, с деструктуризацией: `case CommentSectionStateFailure(:final reason)`. `freezed` даёт `==` и `copyWith`, `sealed`-иерархия работает и без него.
- Именование: события Bloc — прошедшее время (`LoginButtonPressed`, `AuthenticationStarted`), состояния — существительные (`LoginInitial`, `LoginSuccess`); база — `BlocSubjectEvent`/`BlocSubjectState`.
- В Cubit/Bloc **никогда** нет `BuildContext`; зависимости (API-клиент, репозитории) — через конструктор, логика тестируется как обычный Dart.
- Cubit владеет данными и функциями их изменения, UI ведёт себя по эмитированным состояниям; entrypoint-виджет — `StatelessWidget`, создающий `BlocProvider(create: (context) => CommentSectionCubit(client: context.read<ApiClient>(), postId: postId)..fetch(), child: ...)`.
- Одноразовые эффекты (снэкбар, диалог, переход) — не состояние: `bloc_presentation` (one-off events, подписка в виджете, `flutter_hooks` убирает бойлерплейт `StatefulWidget`). Правило: если повтор значения при ребилде неверен (снэкбар дважды) — это presentation event.
- Cubit может звать типизированный API-клиент напрямую; репозиторий — решение фичи, когда нужны кэш, offline или слияние источников.

## Общее

- Одна immutable-модель состояния на фичу; мутации — только через методы владельца (Notifier/Cubit), наружу — неизменяемые срезы.
- Исчерпывающий `switch` по `sealed`/union, без `default`; новые варианты состояния должны ломать компиляцию, а не молчаливый рендер.
- `build` — только рендер; бизнес-логика и побочные эффекты вне дерева виджетов.
- Тесты состояния — по умолчанию юнит (`bloc_test`, `mocktail`) на cubit/notifier и репозитории, вне дерева виджетов; критерий — упал бы тест при сломанном коде, а не подтверждал бы мок.
- Виджеты проверяют сборку состояний: `ProviderScope`/`BlocProvider` с `overrides` или `whenListen`, поиск по `Key`, а не по локализованному тексту.
