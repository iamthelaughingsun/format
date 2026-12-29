# Сеть во Flutter
Источник: MADTeacher/mad-agents-skills (flutter-networking, MIT); evanca/flutter-ai-rules (flutter-best-practices, MIT).

## Дефолты и границы слоёв

- `http: ^1.6.0` и `web_socket_channel: ^3.0.3` — только для новых простых клиентов. В проекте уже есть Dio, Retrofit, Chopper, generated или свой клиент — следовать ему: примеры на `http` переносить на него, второй параллельный клиент не заводить.
- Слои: виджеты триггерят команды и наблюдают состояние; **service** владеет вызовами эндпоинтов и разбором типизированного ответа (состояние не держит); **repository** — политикой данных (кэш, offline, слияние источников); **ViewModel/Cubit** — переходами состояния. Сырой HTTP/WebSocket в UI не живёт.
- Ошибка сервиса — исключение (`ApiHttpException` при не-2xx), не `bool`-флаг и не `null`-как-ошибка.
- Предпочтителен backend-for-frontend: типизированный эндпоинт на экран (`GetCommentSection(postId: ...)`), а не общий REST с перезабором лишнего.
- Клиент генерировать из строго типизированного описания (владелец — бэкенд): несовпадение типа ловится компилятором, а не QA; версионирование схемы — git-теги/коммиты.
- Клиенты инжектить, не создавать глубоко в сервисах: `ApiService({required String baseUrl, http.Client? client, Duration timeout = const Duration(seconds: 15), HeadersProvider? headersProvider})`; внутри `_ownsClient = client == null`, `dispose()` закрывает только собственный клиент.
- Закрывать всё, что код создал: `http.Client`, `WebSocketChannel`, `StreamSubscription`, `Timer`, `TextEditingController` — «leaked clients or subscriptions» ревью возвращает.
- Асинхронный стаб в тестах — `thenAnswer`, негатив — `throwsA(isA<ApiTimeoutException>())`; мокать на границе репозитория, не HTTP.

## Запросы и ответы

- `200..299` — успех, только если контракт эндпоинта это разрешает. `204` — пустое тело: метод возвращает `T?`/`void`, кастовать нельзя (`204` в `switch` → `JsonParseException('Expected album body, got empty response')`).
- В `ApiService._handleResponse`: вне 200..299 → `throw ApiHttpException.fromResponse(response)`; пустое тело → `null`; `decode == null` при непустом теле → `ApiDecodeException`.
- JSON разбирать в типизированные модели на границе сервиса/репозитория; в `fromJson` — паттерн-`switch` с `FormatException` в `_`, а не цепочка `as`:
  ```dart
  return switch (json) {
    {'userId': int userId, 'id': int id, 'title': String title} => Album(...),
    _ => throw const FormatException('Failed to load album.'),
  };
  ```
- `TypeError`/`FormatException` из `fromJson` заворачивать в `JsonParseException`; вложенное — `Address.fromJson(json['address'] as Map<String, dynamic>)`; списки — `data.map(Album.fromJson).toList()`.
- Query — `Uri.parse(base).replace(queryParameters: {...})`, не конкатенацией строк. `Content-Type: application/json` — только при теле и если он ещё не задан; `Accept: application/json` по умолчанию.
- `Accept-Encoding` вручную не ставить: `package:http` и платформенный клиент договариваются о сжатии сами; исключение — измеренная несовместимость на конкретной платформе.
- Таймаут обязателен: `.timeout(const Duration(seconds: 15))` в шаблоне `ApiService` (`10` с в примерах); `onTimeout`/`TimeoutException` → `ApiTimeoutException`.
- Большой ответ — `compute(parsePhotos, response.body)`: ориентиры источника — >10 KB, парсинг >10 ms, заметный jank; не для <1 KB и простых объектов (оверхед изолята). Функция для `compute` — top-level.
- Ретраить только транзиентное: `NetworkException`/`ApiNetworkException`, `ApiTimeoutException`, `ServerException`, `TooManyRequestsException`. `fetchWithRetry(maxRetries: 3, initialDelay: 1s)`: неретраибельное — `rethrow` сразу, на последней попытке — `rethrow`, пауза `initialDelay * (i + 1)`. 400/401/403/404 не ретраятся.
- `POST`/`PUT`/`DELETE` не ретраить, если API не идемпотентен и пользователь не подтвердил политику продукта.
- Джиттера в рефах нет — пауза линейная; jitter под продукт — отдельное решение, не «правило источника».
- Один `http.Client` на приложение (connection pooling), закрывается один раз.

## Ошибки

- База — `abstract class ApiException implements Exception` (`message`, `statusCode?`, `responseBody?`, `cause?`). Подтипы: `ApiHttpException` (+ `BadRequestException` 400, `UnauthorizedException` 401, `ForbiddenException` 403, `NotFoundException` 404, `TooManyRequestsException` 429, `ServerException` 5xx), `ApiNetworkException`, `ApiTimeoutException`, `ApiDecodeException`, `JsonParseException`.
- `ApiHttpException.fromResponse` — `switch (response.statusCode)`: `400/401/403/404/429`, `>= 500 && < 600` → `ServerException`, иначе общий `ApiHttpException(statusCode:, responseBody:)`.
- Транспорт: `on TimeoutException` → `ApiTimeoutException`, `on http.ClientException` → `ApiNetworkException`; `SocketException`/`HttpException`/`FormatException` → `NetworkException`, `catch (e)` → «Unknown network error».
- Голый `Exception('Failed to ...')` в новом коде не кидать (в рефах он остался в ранних примерах) — только типизированные исключения.
- 401/403 — не «повторить молча», а `UnauthorizedException`/`ForbiddenException`; 429 — ретраибельно с паузой; 5xx — `ServerException`.
- UI маппит тип в текст (`NetworkException` → «проверьте соединение», `UnauthorizedException` → «войдите», `NotFoundException` → «не найдено», `ApiTimeoutException` → «таймаут») и предлагает Retry; `FutureBuilder` — `waiting`/`hasError`/`hasData`, без `snapshot.data!` вне ветки.
- Логи: `error` + `stackTrace` (`ErrorLogger.logError(e, stackTrace)` или структурный `logger.warning('Failed to sync', error, stackTrace)`); токены, пароли, `Authorization` в логи, аналитику, crash-репорты и скриншоты не попадают.
- Ревью начинать с этого, а не со стиля: сломанная обработка статуса, утечки клиентов/подписок, небезопасное хранение токена, отсутствие таймаута, общие `Exception`, парсинг большого ответа на UI-потоке, дублирующиеся in-flight запросы, отсутствие тестов.

## Авторизация

- Токены — `flutter_secure_storage: ^10.0.0` (или уже принятое secure-хранилище). `shared_preferences: ^2.5.5` — только нечувствительные флаги/настройки; токены, refresh-токены, пароли и API-ключи туда нельзя.
- `TokenPair{accessToken, refreshToken, expiresAt}`; `isExpired` — `!expiresAt.isAfter(DateTime.now().add(Duration(minutes: 1)))`: обновлять заранее, окно в минуту.
- `TokenStorage` (read/save/clear) + `SecureTokenStorage` на ключах `access_token`, `refresh_token`, `expires_at` (ISO-8601); нераспарсенная дата → `clear()` и `null`.
- Жизненным циклом владеет `AuthManager` (или аутентифицированный клиент): `getAccessToken()` → `read()` → `null` → `UnauthorizedException('Missing auth tokens')`; не истёк → токен; истёк → `refreshAccessToken`.
- `refreshAccessToken`: `POST /auth/refresh`, при `!= 200` — `clear()` и `ApiHttpException.fromResponse`; иначе сохранить новую пару и вернуть `accessToken`. Неудача refresh = очистка хранилища, не «дожить со старым».
- `logout()` = `clear()`. Логин: `401` → `UnauthorizedException('Invalid email or password')`, другой `!= 200` → `ApiHttpException.fromResponse`, `200` → сохранить пару и вернуть `User`.
- 401 на запросе: **не пересылать тот же `BaseRequest`** — стрим мог быть уже финализирован. `typedef RequestFactory = http.BaseRequest Function(String accessToken)`; `AuthenticatedClient.send` берёт токен, шлёт `requestFactory(token)`, при 401 — `response.stream.drain<void>()`, refresh, новый `requestFactory(newToken)`; повтор только если операция безопасна по контракту (`retryOnUnauthorized`, `tokens == null` → вернуть 401).
- Одна попытка обновления на волну 401: параллельные запросы не запускают N refresh — сводить к одному `Future` шаблоном дедупликации (`Map<String, Future<T>>` + `finally` с `remove`) или стековым single-flight. **В рефе `AuthenticatedClient` single-flight нет** — это доп. правило; тестом проверять, что refresh вызван один раз.
- Заголовки: `Authorization: Bearer $token`; Basic — `'Basic ${base64Encode(utf8.encode('$username:$password'))}'`; API-ключ — `X-API-Key`. Токены — только поверх HTTPS/`wss://`.
- OAuth2 — готовый пакет или платформенный browser-flow; client secret в мобильное приложение не встраивается, второй OAuth-хелпер не добавляется.

## WebSocket

- Только `wss://` (в `ws://` не коммитить). `web_socket_channel: ^3.0.3`: `WebSocketChannel.connect(Uri.parse('wss://...'))`, `channel.stream`, `channel.sink.add(...)`, `sink.close()`.
- Ресурсы держать полями: `StreamSubscription<dynamic>? _subscription`, `Timer? _reconnectTimer`, `WebSocketChannel? _channel`; в `dispose` — `_reconnectTimer?.cancel()`, `_subscription?.cancel()`, `_channel?.sink.close()`, затем `super.dispose()`.
- Свои заголовки — только `IOWebSocketChannel.connect(url, headers: {...})` из `package:web_socket_channel/io.dart`, это IO-only. Для web — query-токен (`Uri.replace(queryParameters: {'token': token})`), cookie или auth-сообщение прикладного уровня, по контракту бэкенда.
- Статус — свой enum `SocketConnectionStatus { connecting, connected, disconnected, error }`; в `listen` — `onData`/`onError`/`onDone`; каждый `setState` под `if (!mounted) return;`.
- Сообщения — JSON: `sink.add(jsonEncode(data))`; вход — `jsonDecode(data as String) as Map<String, dynamic>` в `try/catch`; типизация — `WebSocketMessage.fromJson` со `switch (json['type'] as String)` и `FormatException('Unknown message type: $type')` в `default`; `ChatMessage`/`NotificationMessage` — отдельные `fromJson`.
- Реконнект: счётчик `_reconnectAttempts` (сброс в `0` при любом входящем), `_maxReconnectAttempts = 5`, пауза `Duration(seconds: _reconnectAttempts * 2)`, перед новым `Timer` — `_reconnectTimer?.cancel()`; лимит достигнут — остаться в `disconnected`; переподключаться по смене сети.
- `cancelOnError: false`: `onDone`/`onError` доходят до реконнекта, а не убивают подписку.
- Входящее валидировать: размер сообщения ограничивать, `snapshot.data as String` — только после `hasData`.
- Несколько соединений — `WebSocketManager` с `Map<String, WebSocketChannel>`: повторный `connect` закрывает старый `sink`, `close(id)`/`closeAll()` чистят карту.
- Ping/heartbeat в рефах не описан: если контракт требует ping-кадр или ping-таймер, это прикладное решение, и таймер обязан быть в списке отменяемых в `dispose`.

## Кэш, дедупликация, перф

- In-memory `CacheService<T>`: `Map<String, CacheEntry<T>>`, `CacheEntry(value, expiry)`, TTL по умолчанию `Duration(minutes: 5)`; на `get` истёкшую запись удалять и возвращать `null`; `set(key, value, {ttl})`, `clear()`.
- `cache-control` из ответа читать и уважать (`response.headers['cache-control']`), а не игнорировать.
- Репозиторий комбинирует источники: `HybridRepository` (cache-then-network) — кэш → сеть → записать в кэш → вернуть; `Repository<T>` (get/getAll/create/update/delete), `CacheRepository`/`NetworkRepository`, `clearCache()`. Доступ к кэшу — только через репозиторий.
- Оптимистичное обновление: записать в кэш → сеть → при ошибке вернуть прежнее значение и `rethrow`; ответ сервера перезаписывает кэш.
- Дедупликация in-flight: `RequestDeduplicator<T>` — `Map<String, Future<T>> _pendingRequests`; ключ есть → вернуть ожидающий `Future`; иначе создать, положить, в `finally` удалить.
- Батчинг независимых запросов — `Future.wait(ids.map(fetchAlbum))`; пагинация — offset/limit или cursor (`PageResult{items, nextCursor}`, `cursor` в query только при наличии).
- Тайминг — `Stopwatch` + `debugPrint('$name took ${elapsedMilliseconds}ms')`; картинки — свой кэш с лимитом (в примере 100 записей с `clear()` при переполнении) или штатный кэш Flutter.
- Отмена/дебаунс: в рефах `CancelToken`, debounce и интерсепторы **не описаны**. Берутся из принятого стека (Dio: `CancelToken`, `Interceptors`, `connectTimeout`/`receiveTimeout`, `QueuedInterceptor`) без второго клиента; правила источника — «отменяемые/освобождаемые ресурсы, где доступны» и «не допускать дублирующихся in-flight запросов».

## Валидация перед сдачей

1. Вызовы эндпоинтов — за тестируемыми сервисами/репозиториями; UI не владеет сырыми HTTP/WS-деталями.
2. У каждого запроса — обработка статуса, таймаут/обработка ошибок и типизированный разбор либо явно сырой контракт.
3. Секреты хранятся и обновляются по существующим правилам secure storage и жизненного цикла приложения.
4. `Client`, каналы, подписки, контроллеры и таймеры, созданные изменённым кодом, освобождены.
5. Прогнать: `flutter analyze`, точечный `flutter test` по затронутым сеть/auth/репозиторий, `dart format --output=none --set-exit-if-changed` по скопированным Dart-ассетам, `scripts/verify-examples.sh` при правке примеров и шаблонов.
6. В отчёте: запущенные команды, падения, пропущенные проверки и остаточные сетевые риски.

## Чего нет в источнике

- `CancelToken`, дебаунс, интерсепторы, ping/pong-heartbeat WebSocket, джиттер в ретраях, Riverpod-обвязка (`Ref`) — адаптировать к стеку проекта, за правило рефа не выдавать.
- Дисковый кэш (`drift`/`sqflite`) и offline-first здесь не рассматриваются: в рефах только in-memory TTL и cache-then-network в репозитории.
