# Навигация во Flutter
Источник: MADTeacher/mad-agents-skills (flutter-navigation, MIT).

## Модель: что выбрать

- `Navigator` + `MaterialPageRoute<T>` — локальные переходы, не адресуемые по URL: детальный экран из списка, выбор значения с возвратом, модальные сценарии, которые не обязаны переживать refresh или внешнюю ссылку.
- `go_router` — deep links, web-URL и browser history, auth/onboarding redirects, вложенная навигация с постоянным shell, несколько `Navigator`-веток, растущая таблица маршрутов и генерация locations.
- `MaterialApp.routes` (legacy named routes) новым не добавлять: входящий deep link всегда пушит новый маршрут, browser forward ограничен. Оставлять, только если поддерживается небольшое приложение без своих deep-link и history-требований.
- Навигация — пользовательское состояние. До правок смотреть `MaterialApp`, `Router`/`Navigator`, state-management, auth, платформы, `pubspec.yaml` и тесты. Не менять модель целиком: сначала минимальный обратимый фикс, потом поэтапная миграция.
- Не смешивать модели. Если основная — `go_router`, для основных экранов `context.go`/`context.push`/`context.goNamed`/`context.pushNamed`; императивный `Navigator` — только для локальных оверлеев и потоков, сознательно не deep-link-абельных. Страницы, положенные через `Navigator`, не deep-link-абельны и могут исчезнуть при смене родительской Router-страницы.

| Задача | Решение |
|---|---|
| Один экран деталей и назад | `Navigator.push<T>` + `MaterialPageRoute<T>` |
| Ссылка, закладка, браузерная история | `go_router` с URL-location |
| Обязательная идентичность ресурса | path-параметр, `/users/:userId` |
| Фильтры, табы, поиск | query-параметры через `Uri(...).toString()` |
| Auth/онбординг gate | `go_router` `redirect` или `onEnter` от auth-состояния |
| Постоянный chrome навигации | `ShellRoute`; независимые стеки — `StatefulShellRoute` |
| Пути в web | `usePathUrlStrategy()` + SPA-rewrite на `index.html` |
| Нативные верифицированные ссылки | Android App Links / iOS Universal Links + association-файлы |

## Данные маршрута

- Локальный push — constructor args: `MaterialPageRoute<void>(builder: (context) => DetailScreen(item: item))`.
- Обязательная адресуемая идентичность — path-параметр: `GoRoute(path: '/users/:userId', ...)` → `state.pathParameters['userId']!`.
- Опциональное URL-состояние (фильтры, табы, поиск, страница) — query-параметры; читать из `state.uri.queryParameters`, не из `state.queryParameters`.
- `extra` — только для не-адресуемых in-memory данных: `context.push('/details', extra: item)`, `state.extra as Item?`. Не использовать там, где данные должны пережить refresh, restore, шаринг или native deep link; на web сложный `extra` теряется при сериализации браузером без подходящего codec.
- Location с query собирать строкой: `Uri(path: '/search', queryParameters: {'q': query, 'page': '$page'}).toString()`. Аргумента `queryParameters` у `context.go`/`context.push` нет — второй аргумент только `extra`.
- Named-API — альтернатива ручной сборке: `context.goNamed('user', pathParameters: {'userId': '42'}, queryParameters: {'tab': 'activity'})`, `context.pushNamed<bool>('editUser', pathParameters: {'userId': '42'})`.
- Возврат значения: `final result = await context.push<String>('/selection')` или `await Navigator.push<String>(...)`; отдать — `context.pop('selected-value')` / `Navigator.pop(context, value)`. После `await` — `if (!context.mounted) return;`, `null` и отмена обрабатываются явно.
- Route-строки и параметры парсить и валидировать: `int.tryParse(state.uri.queryParameters['page'] ?? '1') ?? 1`. Отсутствие/мусор → redirect, error screen, fallback UI или 404; падение на `int.parse`, форсированном касте и `!` — дефект.

## go_router: база и API

- `GoRoute(path: '/', builder: (context, state) => ...)`, имя маршрута — `name:`; подключение — `MaterialApp.router(routerConfig: router)`. Инстанс `GoRouter` держать вне `build` (top-level/финальное поле), а не пересоздавать на ребилде.
- Версию `go_router` в `pubspec.yaml` проверить до новых API (в рефе — `^17.2.2`).
- `context.go(location)` — заменяет отображаемый стек, канонический URL-стейт для web. `context.push<T>(location)` — добавляет страницу в стек и возвращает результат. `context.pop(value)` — назад с результатом.
- `context.goNamed`/`context.pushNamed` — те же семантика и возврат, но путь строится из `name` + `pathParameters`/`queryParameters`.
- 404 и битый URL: `GoRouter(errorBuilder: (context, state) => NotFoundScreen(error: state.error), routes: [...])` — обязателен для публичных web-URL.
- Auth/онбординг-состояние держать в провайдере приложения и читать в `redirect`; выбранный таб/ветку не дублировать отдельным состоянием — он производная от текущего маршрута.

## Guards: redirect и onEnter

- `GoRouter(redirect: (context, state) { ... })`: `null` — пропустить, строка — адрес редиректа. Использовать для login, onboarding, feature gates и миграции legacy-URL.
- Условие брать из auth-состояния: `final signedIn = AuthScope.of(context).isSignedIn;`.
- Редирект детерминированный и без петель: `final loggingIn = state.matchedLocation == '/login';` — ветки «не залогинен и не на /login» → на `/login`, «залогинен и на /login» → дальше; `/login` не должен редиректить на `/login`.
- Intended destination сохранять в query: `final from = Uri.encodeComponent(state.uri.toString()); return '/login?from=$from';`, после логина — `return state.uri.queryParameters['from'] ?? '/';`.
- `onEnter` в новых версиях может заблокировать переход до `redirect`; применять, только если установленная версия и архитектура оправдывают этот контроль.
- `state.matchedLocation` — для сравнения с конкретным маршрутом, `state.uri` — полный URI с query.

## Shell и вложенные навигаторы

- `ShellRoute(builder: (context, state, child) => Scaffold(body: child, bottomNavigationBar: ...))` — постоянный chrome вокруг дочерних `GoRoute`.
- Выбранный пункт выводить из `state.uri.path`, а не из отдельного счётчика: `switch (state.uri.path) { final path when path.startsWith('/settings') => 1, _ => 0 }`; переход — `context.go(index == 0 ? '/home' : '/settings')`.
- `StatefulShellRoute` — когда каждой ветке/табу нужен собственный независимый стек и сохранение состояния; `StatefulShellRoute.indexedStack` держит ветки в `IndexedStack`, переключение — `navigationShell.goBranch(index)`.
- Не хранить duplicated selected-index рядом с `StatefulShellRoute`: переключение идёт через ветку, текущая ветка — из маршрута.

## Deep links

- Публичные ссылки — верифицированный `https` (Android App Links / iOS Universal Links); custom scheme — для app-only потоков, с компромиссом: нет доменной верификации, возможны конфликты схем.
- Android, `AndroidManifest.xml`: intent-filter на `MainActivity` с `android:exported="true"`, `android:autoVerify="true"`, action `VIEW`, категории `DEFAULT` + `BROWSABLE`, `<data android:scheme="https" android:host="example.com"/>`; для custom scheme — `<data android:scheme="myapp"/>`.
- Android association: `https://example.com/.well-known/assetlinks.json` с `relation: ["delegate_permission/common.handle_all_urls"]`, `package_name`, `sha256_cert_fingerprints` — release-fingerprint для прода, debug-отпечаток только для отладки.
- iOS: Associated Domains в Xcode-способности или `ios/Runner/Runner.entitlements` (`applinks:example.com`), не в `Info.plist`. Personal development team может не поддерживать Associated Domains — до проверки на устройстве Universal Links не считать готовыми.
- iOS association: `https://example.com/.well-known/apple-app-site-association` без расширения `.json`, `appIDs: ["TEAMID.com.example.app"]`, `paths`/`components`. Apple CDN может задерживать валидацию.
- iOS custom scheme — `Info.plist`, `CFBundleURLTypes` / `CFBundleURLSchemes`.
- Входящий URL должен раскладываться в предсказуемый стек: в таблице есть тот же путь, path-параметры берутся из `state.pathParameters`, query — из `state.uri.queryParameters`, невалидные значения дают error/redirect/fallback.
- Сторонний deep-link плагин: проверить, не конфликтует ли он с дефолтным обработчиком Flutter (в новых версиях включён по умолчанию; плагин обычно требует отключить его в платформенном конфиге).
- Тесты: `adb shell am start -W -a android.intent.action.VIEW -d "https://example.com/products/42"`, то же с `"myapp://products/42"`; `xcrun simctl openurl booted "https://example.com/products/42"`; Flutter DevTools Deep Links validation.

## Web: URL, история, хостинг

- Hash-стратегия — `https://example.com/#/details/42`, правок сервера не требует; path — `https://example.com/details/42`, чище, но нужны rewrites.
- `usePathUrlStrategy()` из `package:flutter_web_plugins/url_strategy.dart` вызвать до `runApp()`; зависимость `flutter_web_plugins: sdk: flutter`.
- Path-стратегия опирается на History API: сервер отдаёт `index.html` на app-маршруты — nginx `try_files $uri $uri/ /index.html;`, Firebase Hosting `{"source": "**", "destination": "/index.html"}`, Vercel `{"source": "/(.*)", "destination": "/index.html"}`, Netlify `/* /index.html 200`.
- Dev server отдаёт fallback сам, production — только при настроенных rewrites; проверять и после деплоя.
- Для браузера предпочтителен `context.go(location)`: `context.push` — стековый поток, но императив хуже ложится на browser history.
- Хостинг не в корне (`https://example.com/myapp/`): `<base href="/myapp/">` в `web/index.html` и rewrites под `/myapp/...`. `GoRoute.path` остаются app-relative (`/`, `/details/:id`) — префикс деплоя в каждый путь не вшивать, если проект уже не использует такую конвенцию.
- Проверка в Chrome: прямой заход на `/` и каждый изменённый маршрут, refresh, back/forward, сохранение query-параметров, неизвестный URL, невалидный параметр, non-root путь.
- Смена маршрута влияет на фокус, анонсы и клавиатуру: проверить, что основные действия достижимы с клавиатуры, а заголовки/семантика называют экран.

## Тесты и валидация

- Покрывать изменённое поведение: парсинг маршрутов, редиректы и возврат на intended destination, выбор ветки/таба в shell, независимость стеков `StatefulShellRoute`, возврат результата, not-found/error.
- `dart format` по правленым файлам → `flutter analyze` → точечный `flutter test`.
- Web-URL: запуск в Chrome (см. выше). Deep links: точные целевые URL через `adb`, `xcrun simctl` или DevTools Deep Links.
- Если рантайм/устройство/сервер недоступны — явно сообщить команду, блокер и какое поведение осталось непроверенным; не выдавать навигацию или deep links за проверенные по чтению кода.

## Сводка футганов (скан дифа)

- `context.push` для канонического URL вместо `context.go`; смешение `Navigator.push` с основными `go_router`-маршрутами.
- `state.queryParameters` (не существует) вместо `state.uri.queryParameters`; `state.pathParameters['id']` без проверки.
- `context.push('/search', queryParameters: {...})` — такого аргумента нет: query через `Uri` или named-API.
- `extra` для данных, которые должны пережить refresh/шаринг/deep link; на web — без codec.
- Guard с петлёй «логин → логин» и без сохранения intended destination; auth-флаг локально в экране вместо провайдера.
- Нет `errorBuilder` на публичном web; падение на `int.parse`/`as`/`!` для битого URL.
- `StatefulShellRoute` без теста выбранного таба, back-поведения и стеков веток; дублирование selected-index.
- Ассеты скилла копировать не вслепую: адаптировать импорты, имена маршрутов, ключи, оболочку, версии пакетов, null-safety, линты и тесты.
