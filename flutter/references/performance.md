# Производительность Flutter
Источник: evanca/flutter-ai-rules (flutter-pre-caching, MIT); MADTeacher/mad-agents-skills (flutter-networking, perf-часть; flutter-animations, MIT).

## Правило старта

- Pre-cache только то, что пользователь увидит в ближайшие 1–2 экрана; всё приложение не precache'ить — это замедляет старт и жрёт память.
- Хорошие кандидаты: логотип, hero первого экрана, аватар, первый список, основные начертания шрифта, мелкий локальный конфиг, переводы первого кадра, первый API-запрос, Lottie/Rive, видимый сразу.
- Плохие: все картинки/галереи/ленты, все иконки, все маршруты, крупные анимации не на первом плане.
- Ревью-минимум: нет лишних пересборок и нет O(n²) на больших списках.

## Пересборки, const, ключи

- `const`-конструкторы по умолчанию: одинаковые `const`-инстансы канонизируются, поддерево не пересоздаётся.
- `build` — только рендер: без сети, подписок, таймеров и тяжёлых вычислений.
- Локальные зоны пересборки: `context.select`, `Consumer`/`Selector`, `ValueListenableBuilder`, `AnimatedBuilder` — обновлять минимальное поддерево, не весь экран через `setState`.
- `AnimatedBuilder`/`AnimatedWidget`: тяжёлый виджет — в `child`, перестраивается только `builder`; контроллер, `Tween`, `Curve` — в `initState`/поля, не в `build`.
- Ключи — стабильные id (`ValueKey(item.id)`), не индекс: ключ сохраняет state элемента при вставке/удалении/перестановке.
- `RepaintBoundary` вокруг анимируемого/часто перерисовываемого поддерева изолирует repaint.
- Не создавать в `build` горячего пути замыкания, декорации, списки и объекты — hoist в поля или `const`.

## Изображения

- `precacheImage(const AssetImage('assets/images/header.png'), context)` и так же с `NetworkImage` — в `didChangeDependencies`, не в `initState`: нужен `context`.
- `precacheImage` возвращает `Future<void>`: `Future.wait([...])` + `FutureBuilder`/сплэш, если нужно дождаться до показа.
- `precacheImage` греет только in-memory image cache, не диск; для диска — `cached_network_image` (`CachedNetworkImage(imageUrl: ...)`).
- Размеры: декодировать в размер отрисовки (`cacheWidth`/`cacheHeight`, `ResizeImage`), не тянуть в память полноразмерные ассеты.
- Большое декодирование/разбор — не на UI-изоляте: `compute(...)` или `Isolate.run(...)`.
- `compute()` — если JSON > 10 KB, парсинг > 10 мс или заметен jank; не для < 1 KB и не когда важна задержка (оверхед изолята).
- Функция для изолята — top-level/static, возвращает простые данные (`List`/`Map`/примитивы).

## Шрифты и анимации на старте

- `GoogleFonts.pendingFonts([GoogleFonts.poppins(), GoogleFonts.montserrat(fontStyle: FontStyle.italic)])` до первого текста; пока `ConnectionState != done` — пустой `SizedBox`, а не текст с fallback.
- Прод/офлайн: бандлить критичные шрифты (Regular, Bold, при нужде Medium) в `pubspec.yaml` (`flutter: fonts:`) и `ThemeData(fontFamily: 'AppFont')`.
- Flutter Web: `<link rel="preload" as="font" type="font/ttf" crossorigin>` на Regular/Bold; все веса и italic не грузить.
- Эмодзи на первом кадре — лишняя загрузка, fallback-шрифт, пустые квадраты: декоративные убрать/отложить; если эмодзи — суть продукта, бандл `NotoColorEmoji` + preload.
- Lottie/Rive первого экрана: `AssetLottie('assets/animations/success.json').load()`, `RiveFile.import(await rootBundle.load('...'))` → `RiveAnimation.direct(riveFile)`; не в `build`.

## Списки и ленивая застройка

- Длинные/динамические списки — `ListView.builder`, `GridView.builder`, sliver'ы: строится только видимое; не `Column` с сотнями `children`.
- `ListView` в `Column` — через `Expanded`/ограничение высоты, иначе `Vertical viewport was given unbounded height`.
- Стабильные ключи (`ValueKey(id)`) в item'ах; item — `const`-able, без аллокаций и тяжёлых вычислений в `itemBuilder`.
- Картинки ленты целиком не precache'ить; превью и декод под размер ячейки.
- Преобразования списка (фильтр, сортировка, маппинг) — один раз вне `itemBuilder`; вложенные проходы по списку в `itemBuilder` дают O(n²).
- `FutureBuilder` — на экран/секцию, не на каждую строку; `future` не пересоздавать в `build`.

## Шейдеры

- Свой `ShaderWarmUp` с `warmUpOnCanvas(Canvas canvas)` и присваивание `PaintingBinding.instance.shaderWarmUp = ...` до `runApp`.
- Только когда профайлинг показывает shader-compilation jank и есть тяжёлая custom-отрисовка или сложные переходы; «на всякий случай» не ставить.
- Большинству приложений не нужен; отдельные рендер-пути (Impeller) — предмет отдельного разбора, а не шаблонного вармапа.

## Flutter Web

- На web старт определяет браузерная загрузка, а не Dart-кэш: `<link rel="preload">` в `web/index.html` для критичных шрифтов (`as="font"`, `type="font/ttf"`, `crossorigin`) и картинок (`as="image"`), плюс `precacheImage` для кэша Flutter — нужны оба.
- Пути в HTML — `assets/assets/...`: Flutter отдаёт объявленные ассеты под `assets/`, а путь ассета тоже начинается с `assets/`.
- Порядок: критичные шрифты/логотип/hero → контент; не все маршруты, не все картинки, не огромные ассеты до первого кадра.
- Рендерер (CanvasKit/Skwasm) задаётся через `_flutter.loader.load({config: {renderer: 'canvaskit'}})`; обычно не трогать без явной причины.

## Сеть

- Один `http.Client` на приложение (пул соединений), закрывать в `dispose`.
- Кэш: in-memory с TTL, уважать `cache-control`; дедупликация in-flight запросов по ключу; батч — `Future.wait([...])`.
- Пагинация (offset/cursor) вместо выгрузки всего списка; оптимистичный UI с откатом при ошибке.
- Сжатие — штатно, `Accept-Encoding` вручную не выставлять без нужного; замер запроса — `Stopwatch`.
- Тяжёлый разбор ответа — `compute()`/`Isolate.run()`, не UI-изолят.

## Инструменты и метрики

- DevTools: Performance/CPU, GPU- и UI-потоки, таймлайн кадра; ориентир — 60 fps (16.67 мс), на 120 Гц — 8.3 мс.
- Performance overlay в debug (клавиша `p`); `timeDilation = 10.0` замедляет анимации — только как локальный отладочный флаг.
- Flutter Inspector: дерево виджетов, «Show guidelines», `debugPaintSizeEnabled = true`.
- `debugRepaintRainbowEnabled = true` подсвечивает перерисовываемые области: радуга на весь экран — сигнал добавить `RepaintBoundary`/сузить ребилд.
- Debug искажает картину: замеры снимать в profile/release на физическом устройстве.

## Анти-паттерны

- `setState` на весь экран ради одного поля; `AnimatedBuilder` без `child`; контроллер/`Tween`/`Curve` в `build`.
- Анимация `width`/`height`/padding вместо transform/opacity; глубоко вложенные implicit-анимации; десятки анимируемых виджетов сразу.
- Тяжёлый `build`: `jsonDecode`, регулярки, парсинг дат, форматирование на каждый элемент списка.
- Поиск/`where`/`contains` внутри цикла или `itemBuilder` → O(n²) на больших списках.
- Precaching всего приложения; `precacheImage` в `initState` без `context`; ожидание `pendingFonts` без индикатора/пустого состояния.
- `future` создаётся в `build` — запрос и лоадер перезапускаются на каждый rebuild.

## Чек-лист ревью

- [ ] Precache ограничен первыми 1–2 экранами; шрифты готовы до первого текста.
- [ ] Нет тяжёлой работы в `build`/`itemBuilder`; списки ленивые, ключи стабильные.
- [ ] Пересборки локальны (`context.select`/`Selector`/`ValueListenableBuilder`), `const` где возможно.
- [ ] Тяжёлый парсинг/декод — в `compute`/`Isolate.run`, не в UI-изоляте.
- [ ] `ShaderWarmUp` — только по профайлингу; метрики сняты в profile на устройстве.
- [ ] Нет O(n²) на больших списках и лишних перестроек на кадре.
