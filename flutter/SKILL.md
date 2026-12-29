---
name: flutter
description: "Use when building or changing a Flutter/Dart app — экран, виджет, состояние (Riverpod/ChangeNotifier/Cubit), go_router, сеть/Dio, адаптив под десктоп, анимации, тесты, Dart-код, ревью Flutter-диффа — even if the task doesn't mention Flutter by name (pubspec, widget, hot reload). Композит mad-agents-skills, dash_skills, flutter-ai-rules. Not for web React/Vue (frontend) и не для нативного SwiftUI/Compose (frontend → references/mobile/)."
license: MIT
metadata:
  hermes:
    category: format
    tags: [format, flutter, dart]
  compatibility:
    hermes: true
    claude_code: true
    opencode: true
    gemini_cli: true
    antigravity: true
---

# flutter

## TL;DR — если прочитано только начало

- YAGNI: слои и пакеты добавляй только когда окупаются; старт — view-model → typed API client.
- Логика — в view model / cubit (без `BuildContext`), виджет только рендерит; состояние — immutable union.
- Финиш — `flutter analyze` + `dart format --output=none --set-exit-if-changed` + `flutter test`; claim без вывода не принимается.

Flutter/Dart-скилл по YAGNI: существующий код проекта и пакеты Flutter SDK первыми,
новые зависимости и слои — только под реальную задачу. Композит из `MADTeacher/mad-agents-skills`,
`kevmoo/dash_skills`, `evanca/flutter-ai-rules`; глубина — в `references/`.

## YAGNI-лестница Flutter-решения

1. Нужно ли это вообще? Не добавлять пакет/слой/фичу, пока задача не требует.
2. Виджет уже есть в Flutter SDK/Material (`Padding`, `SizedBox`, `ColoredBox`, `Expanded`, `Wrap`, `ListView`) → взять его, не писать свой.
3. Уже есть в проекте (компонент, тема, сервис, провайдер) → использовать как окружающий код.
4. Одна установленная зависимость из проекта → использовать её; новую не тащить.
5. Навигация: локальный push — `Navigator.push`; адресуемые экраны, deep link, guards, web — `go_router`.
6. Состояние: проект уже на X (Riverpod/Cubit/ChangeNotifier) → X; новый проект — `ChangeNotifier`/Riverpod без кодогена.
7. Слои: старт `View → ViewModel → typed API client`; `Repository` — когда нужен кэш/offline/слияние источников; use case — только при слиянии нескольких репозиториев.
8. Абстракция — после второй реальной реализации.

## Всегда-включённые правила

1. **Слои в одну сторону:** `View → ViewModel/Cubit → Repository → Service`. Нижние не импортируют верхние, репозитории не зависят друг от друга, UI не ходит в Service/HTTP напрямую.
2. **Виджет — только рендер.** Никакой бизнес-логики, парсинга и решений по данным в `build`; в виджете нет `http`/файлов/обращений к сервисам.
3. **`BuildContext` не живёт в бизнес-логике.** ViewModel/Cubit не принимают `BuildContext`; зависимости — конструктором. После `await` в UI проверять `context.mounted`.
4. **Состояние — immutable union** (`sealed class` или класс + enum статуса): `Initial/InProgress/Success/Failure`; UI разбирает `switch` исчерпывающе. One-off эффекты (snackbar, переход) — события, не состояние.
5. **Фича самодостаточна:** `lib/features/<feature>/{ui,view_models,data,widgets}` (или `bloc/data/ui` как в проекте); общее — в `shared/`/`common`. Топ-level `blocs/`, `widgets/`, `models/` — антипаттерн. Фича A не импортирует внутренности B.
6. **Ресурсы закрываются:** `http.Client`, WebSocket-каналы, подписки, таймеры, контроллеры — `dispose`/`close` у владельца. У запросов есть таймаут; ретраи — только идемпотентных и транзиентных ошибок.
7. **Типы на границах:** JSON декодируется в типизированные модели в сервисе/репозитории; `200..299` — успех только по контракту (`204` — пусто); без `dynamic` без причины.
8. **Секреты — в `flutter_secure_storage`** (или существующее хранилище), не в `shared_preferences`, логах и исходниках.
9. **Современный Dart 3:** pattern matching (`if (x case final v?)`), `switch`-выражения, records/деструктуризация, collection `if`/`for`/spread; `final`/`const` по умолчанию; `class`-модификаторы (`sealed`, `final`, `interface`).
10. **Виджеты намеренные:** вместо `Container`-свалки — `Padding`, `SizedBox`, `ColoredBox`, `DecoratedBox`, `Center`; виджеты, возвращающие sliver, — с префиксом `Sliver`; `const`-конструкторы; цвета/шрифты/отступы — из темы/констант.
11. **A11y — floor:** keyboard/focus-order, accessible name у icon-only кнопок, контраст 4.5:1 (3:1 крупный), текст-альтернативы, reduced-motion (не выключать анимацию целиком), reflow при 200% и системном крупном шрифте.
12. **`// ignore:` — с причиной** в той же или предыдущей строке; ошибки логировать `error`/`stackTrace`, а не интерполяцией строки.
13. **Каждый фикс — с тестом**, который падает без правки (юнит на логику, widget-тест на рендер/жест/навигацию).

## Validation loop

После каждой правки: `flutter analyze` → `dart format --output=none --set-exit-if-changed .` →
`flutter test` (затронутые suites; при UI — widget-тест или реальный рендер) → упало: чини причину и повторяй → стоп по зелёному.
Для настольной сборки — `flutter build linux` (или `flutter run -d linux` для проверки окна). Не заявлять `works` без вывода.

## Baseline каждой фичи

- loading / empty / error / success — все четыре состояния;
- узкая и широкая ширина (адаптив), длинный и локализованный текст;
- клавиатура/мышь (десктоп) или touch (мобилка), focus-order;
- утечки: контроллеры/подписки/клиенты закрыты;
- тест на ветвящуюся логику; для UI — рендер увиден (скриншот/тест), а не только код.

## Версии (из источников)

- Минимальный floor: `sdk: ">=3.13.7 <4.0.0"`, `flutter: ">=3.47.8"` в `pubspec.yaml` (фикс TLS-ревокации CA eMudhra, GHSA-frr6-h895-5pxp; фикс вкомпилирован в движок — Android/Windows/Linux пересобрать).
- Dart 3.10+ — dot shorthands (`.all(16)`, `case .dark`).

## Gotchas

- `RenderFlex overflowed` → обернуть в `Expanded`/`Flexible`, не уменьшать шрифт и не `clip`; overflow лечится констрейнтами и содержимым, а не масштабом.
- `Vertical viewport was given unbounded height` → `ListView` внутри `Column` обернуть в `Expanded`/`SizedBox`.
- `setState() or markNeedsBuild() called during build` → перенести в `addPostFrameCallback`/действие пользователя.
- `ScrollController attached to multiple scroll views` → свой контроллер на каждый скролл.
- `InputDecorator ... unbounded width` → ограничить ширину поля.
- `Expanded`/`Flexible` только под `Row`/`Column`/`Flex`; ненулевой `flex` на неограниченной оси запрещён (внутри скролла — убрать).
- `MediaQuery.sizeOf(context)` — окно целиком, `LayoutBuilder` — выделенная родителем область; проверять ещё и высоту, не только ширину.
- Отдельный импорт `pumpAndSettle` не сработает на бесконечной анимации (`CircularProgressIndicator`) — использовать `pump`.
- `flutter test` без `MaterialApp`-обёртки падает на `Directionality`/`MediaQuery`.
- Дебаг-билды и `flutter test` не ловят реальный отклик — проверять рендером/профилированным запуском; `debugPaintSizeEnabled` и Flutter Inspector для вёрстки.

## Когда что читать

- Архитектура, слои, MVVM, фича-структура, DI, Result/Command, масштаб → `references/architecture.md`.
- Состояние: Riverpod, ChangeNotifier/Provider, Cubit/Bloc, union-состояния → `references/state.md`.
- Сеть: http/Dio, ошибки, таймауты, ретраи, авторизация/токены, WebSocket, кэш → `references/networking.md`.
- Навигация: Navigator vs go_router, guards, ShellRoute, deep links, web URL → `references/navigation.md`.
- Адаптив и десктоп: брейкпоинты, `LayoutBuilder`, окно/клавиатура/мышь, adaptive-паттерны → `references/adaptive-desktop.md`.
- Виджеты, вёрстка, констрейнты, частые ошибки лэйаута, формы → `references/widgets-and-errors.md`.
- Анимации: implicit/explicit, Hero, staggered, physics, reduced motion → `references/animations.md`.
- Тесты: юнит/widget/integration, mocktail/mockito, Patrol, golden → `references/testing.md`.
- Dart-язык: best practices, Dart 3 фичи, sealed-иерархии, тест-основы → `references/dart.md`.
- Доступность: WCAG-чеклист, focus, semantics, контраст, motion → `references/accessibility.md`.
- Ревью Flutter/Dart-диффа → `references/review.md` (+ `frontend-review` для UI-части).
- Производительность: `const`, пересборки, изображения/precache, списки, isolates → `references/performance.md`.

## Границы

- Веб-фронтенд (React/Vue/Nuxt) — скилл `frontend`; ревью веб-диффа — `frontend-review`.
- Нативные SwiftUI/Compose/React Native — `frontend` → `references/mobile/`.
- Дизайн/вкус, anti-AI-UI, Figma-контракт — `frontend`; этот скилл ими не занимается.
