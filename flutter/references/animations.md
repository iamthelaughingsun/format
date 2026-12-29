# Анимации во Flutter
Источник: MADTeacher/mad-agents-skills (flutter-animations, MIT).

## Выбор модели

| Задача | Инструмент |
|---|---|
| Свойство/набор свойств следует за state | `AnimatedContainer`, `AnimatedOpacity`, `AnimatedAlign`, `AnimatedPadding`, `AnimatedSwitcher`, `TweenAnimationBuilder` |
| Полный lifecycle: repeat/reverse/status, жесты | `AnimationController` + `Tween`, `CurvedAnimation`, `AnimatedBuilder`/`AnimatedWidget` |
| Общий элемент между route | `Hero` с уникальными стабильными `tag` |
| Меню/список с разнесённым таймингом | один контроллер + `Interval` на элемент; свой контроллер — только если lifecycle реально различается |
| Spring, fling, drag, «платформенный» скролл | `fling`, `animateWith`, `SpringSimulation`, скорость из `DragEndDetails`, `ScrollPhysics` |
| Код верен, движение «не то» | крутить duration/curve/interval/reduced-motion, а не добавлять сущности |

- Implicit: декларативно, `duration` + `curve`, статус только `onEnd`. Explicit: контроль статуса, много свойств от одного контроллера, переиспользуемые компоненты, физика.
- Не выдумывать отсутствующие роуты, пути к ассетам, токены темы, поведение жестов и state-API: инспектировать проект или спросить.
- Не добавлять `AnimationController`, если implicit-виджет даёт то же поведение с меньшим риском lifecycle.

## Implicit

- Все implicit-виджеты наследуют `ImplicitlyAnimatedWidget`: свойство изменилось → виджет сам анимируется к новому значению.
- `duration` обязателен (без него изменение мгновенное); типично 200–500 мс, > 1 с — только с причиной; `curve` — из `Curves`.
- `AnimatedContainer`: `width`/`height`, `color`, `decoration` (`BoxDecoration`: border, shadow, image), `padding`, `margin`, `transform` (`Matrix4`).
- `AnimatedSwitcher` — crossfade: `transitionBuilder: (child, animation) => FadeTransition(opacity: animation, child: child)`; `SizeTransition(sizeFactor: animation, axis: ...)` для раскрытия.
- `TweenAnimationBuilder<T>` — tween без своего виджета: `tween`, `duration`, `curve`, `builder(context, value, child)`; `child` кэшируется.
- `AnimatedDefaultTextStyle`, `AnimatedPhysicalModel`, `AnimatedTheme` — стиль текста, elevation/тень, тема и `ThemeData`.
- `onEnd` — действие после завершения (удалить виджет, навигация); это единственный хук статуса у implicit.
- Implicit всё равно перестраиваются во время анимации: не анимировать сложные деревья, не вкладывать глубоко, `RepaintBoundary` вокруг, для сложного виджета — `AnimatedBuilder`.
- Implicit не для многошаговых последовательностей — там staggered.

## Explicit: контроллер и lifecycle

- `AnimationController(duration: ..., vsync: this, lowerBound: 0.0, upperBound: 1.0)`; `vsync` обязателен.
- `SingleTickerProviderStateMixin` — один контроллер, `TickerProviderStateMixin` — несколько.
- Контроллер создаётся в `initState` того State, который владеет анимацией; не в `build`.
- `dispose()`: `_controller.dispose()` до `super.dispose()`; слушатели, таймеры, status-callbacks снимать — иначе утечка/тик после dispose.
- Методы: `forward()`, `reverse()`, `stop()`, `repeat()`, `reset()`, `animateTo(v)`, `fling(velocity:)`, `animateWith(simulation)`. `forward()`/`animateTo()` возвращают `TickerFuture` (в цепочке — `.then(...)`).
- `AnimationStatus`: `dismissed` (0), `forward`, `reverse`, `completed` (1). `addListener` — значение каждый кадр, `addStatusListener` — смена состояния.
- Пинг-понг: `completed → reverse()`, `dismissed → forward()`. Одноразовый: `completed → stop()` / `reset()` / навигация.
- `AnimationController.unbounded(vsync: this)` — для физики и drag-позиций: `lowerBound`/`upperBound` не действуют.

## Tween, кривые, встроенные переходы

- `Tween<T>(begin:, end:).animate(controller)`; готовые: `ColorTween`, `RectTween`, `SizeTween`, `OffsetTween`, `BorderRadiusTween`, `IntTween`.
- Tween создавать один раз (`static final` или поле), не в `build`.
- `CurvedAnimation(parent: controller, curve: ..., reverseCurve: ...)`: кривая поверх tween, своя кривая на обратный ход.
- `Interval(begin, end, curve: ...)` внутри `CurvedAnimation` — окно на таймлайне контроллера (доли 0..1, не мс).
- `AnimatedBuilder(animation:, builder: (context, child) => ..., child: ...)`: `child` строится однажды и приходит в `builder`; перестраивается только `builder`.
- `AnimatedWidget` — тот же механизм для переиспользуемых виджетов: `super(listenable: animation)`, значение из `listenable as Animation<double>`.
- `TweenSequence` + `TweenSequenceItem(tween:, weight:)` — многоэтапная интерполяция значения от одного контроллера.
- Встроенные переходы: `FadeTransition`, `ScaleTransition`, `SlideTransition` (`Tween<Offset>.animate`), `SizeTransition(axis:)`, `RotationTransition`, `DecoratedBoxTransition` (`DecorationTween`), `PositionedTransition` (`RelativeRectTween`).
- `ReverseAnimation(parent)` — развёрнутая версия анимации.
- Один контроллер на взаимосвязанные свойства; несколько контроллеров — только для независимых последовательностей.

## Staggered

- Один контроллер — общая шкала; у каждого свойства свой `Interval(start, end)`: пересечение/зазор задают эффект.
- Полоса пропуска — разрыв `Interval`; перекрытие — следующий начинается раньше конца предыдущего (`0.0–0.5` и `0.25–1.0`).
- Длительность контроллера = `itemDelay * (count - 1) + itemDuration`; пример: 250 мс + 50 мс × 9 = 700 мс.
- Стаггер по индексу: `Interval(index * 0.1, index * 0.1 + 0.4, curve: Curves.easeOut)`; ripple — по `(index - centerIndex).abs()`.
- Список: `late List<Animation<double>>` строить в `initState` из `widget.itemCount`; в `itemBuilder` — `AnimatedBuilder` + `FadeTransition`/`SlideTransition`.
- `Controller.forward().then((_) => nextController.forward())` — цепочка контроллеров; не смешивать с одним контроллером без нужды.

## Hero

- Два `Hero` с одинаковым `tag` в разных routes — Flutter сам летит; `tag` уникален в пределах route (дубликат — конфликт), `tag` = стабильный id данных, не позиция в списке.
- Объект как `tag` — с корректными `==`/`hashCode` или тот же инстанс.
- Деревья source/destination близкие: резкая смена структуры — рывок; аспект сохранять (`BoxFit.contain`), иначе дисторсия.
- Картинку оборачивать в `Material(color: Colors.transparent)` + `InkWell` — иначе нет splash.
- `flightShuttleBuilder(flightContext, animation, direction, fromContext, toContext)` — вид в полёте; `direction` — `HeroFlightDirection.push`/`pop`; `AnimatedBuilder` по `animation` внутри.
- `createRectTween(begin, end)`: `MaterialRectArcTween` (дефолт), `MaterialRectCenterArcTween`, свой `Tween<Rect>` с `lerp` (линейный путь).
- `HeroMode(enabled: false)` — выключить полёты у поддерева (списки, дубли тегов, reduced motion).
- Прямое использование Hero: маленькие/оптимизированные картинки, тот же ассет в обоих местах, `RepaintBoundary` при необходимости; большие изображения и сложное дерево не тащить.
- Длительность Hero задаётся page transition (`PageTransitionsTheme`/`PageTransitionsBuilder`), не самим `Hero`.
- Несколько Hero на route — с разными тегами; вложенные Hero допустимы, если теги разные.

## Физика

- Основа — `AnimationController.unbounded(vsync: this)`; `fling(velocity:)` — инерция после жеста, `animateWith(SpringSimulation(...))` — пружина.
- `fling(velocity: details.velocity.pixelsPerSecond.dx / 1000)`; в dismiss-логике порог `|velocity| > 500` или `|drag| > width / 3`, иначе пружина назад к 0.
- `SpringDescription(mass:, stiffness:, damping:)`: `mass` 0.5–5.0 (инерция), `stiffness` 100–500 (выше — быстрее), `damping` 5–20 (выше — меньше колебаний, критическое ~15–18).
- Пресеты: bouncy `0.5/300/8`, snappy `1.0/400/18`, gentle `2.0/150/20`; старт подбора — `1.0/200/15`.
- `GravitySimulation(acceleration:, distance:, startDistance:)`; своя `Simulation` — `x(t)`, `dx(t)`, `isDone(t)`.
- Завершение физики — `addStatusListener` → `completed`; не считать, что симуляция завершается мгновенно; на failure предусмотреть fallback `animateTo`.
- Drag: `onPanStart` → `stop()`, `onPanUpdate` — накопление `_dragX` (не писать в value во время `isAnimating`), `onPanEnd` — fling или spring-back.
- Scroll-физика: `BouncingScrollPhysics`, `ClampingScrollPhysics`, `NeverScrollableScrollPhysics`, `AlwaysScrollableScrollPhysics`; своя — `extends ScrollPhysics`, `applyTo` + `buildParent`, переопределить `spring`.
- Простая curve лучше пружины, когда поведение не про velocity; физика дороже по CPU.

## Производительность

- Дёшево: `Transform.*`, `Opacity`/`FadeTransition`, `SlideTransition`, `ScaleTransition`, `RotationTransition`. Дорого: `width`/`height`/padding/decoration — layout каждый кадр; заменять на transform, где возможно.
- `AnimatedBuilder` + `child` — перестраивается только `builder`; тяжёлый виджет — в `child`, не создавать его в `builder`.
- `RepaintBoundary` вокруг анимируемого поддерева изолирует repaint.
- Никаких `Tween`/`Curve`/контроллеров в `build`; список animation — в `initState`; стабильные ключи и маленькие области ребилда.
- Не анимировать десятки виджетов сразу; на слабых устройствах упрощать: меньше элементов, простые кривые, `Duration.zero`.
- Диагностика: `timeDilation = 10.0` (только debug), `debugPaintSizeEnabled`, Performance overlay (debug, клавиша `p`), DevTools; цель 60 fps / 16.67 мс; смотреть GPU UI и GPU Raster.
- `timeDilation` и отладочные флаги — не в прод; шаблоны-демо не копировать как есть (убрать `main()`, `MaterialApp`, переименовать классы).

## Reduced motion и доступность

- Системная настройка читается через `MediaQuery.of(context).disableAnimations`; отдельного `reduceMotion` API в Flutter нет.
- Не-essential движение: `duration: disableAnimations ? Duration.zero : const Duration(milliseconds: 300)`, `curve: Curves.linear`, либо сразу конечное состояние.
- `HeroMode(enabled: false)` — выключатель полётов; для сложных staggered-сцен — статическая альтернатива.
- Доступность не опциональна: если reduced-motion не реализован — сообщить об ограничении.
- Hero-контент и контент анимации остаются доступными во время и после перехода: не прятать навсегда за `Opacity(0)`, проверять screen reader.
- Не строить всё на `elastic`/`bounce`: избыточная упругость укачивает, особенно в физике.

## Анти-паттерны (скан диффа)

- Контроллер/слушатель/`Timer`/status-callback без dispose; `AnimationController` в `build`; отсутствует `vsync`.
- `setState(() {})` в `addListener` вместо `AnimatedBuilder`/`AnimatedWidget`.
- `Tween`, `Curve`, контроллер пересоздаются на каждый кадр.
- Implicit для многошаговой последовательности; explicit там, где хватало implicit.
- Без `duration` (мгновенно), `duration` > 1 c без причины, много свойств одновременно.
- Hero: повтор `tag` в одном route, тег по индексу списка, разные структуры деревьев, нет `Material`, огромные картинки, аспект проигнорирован.
- Физика без обработки завершения, чрезмерно упругие параметры, сложная симуляция вместо curve.
- 0..1-контроллер для drag/физики без `unbounded`.
- `MediaQuery.disableAnimations` проигнорирован; демо-код с `timeDilation` в проде.

## Валидация

- [ ] `dart format` (или формататер проекта) на изменённых файлах.
- [ ] `flutter analyze` по проекту/файлу — чисто.
- [ ] Все контроллеры созданы в `initState`, `dispose()` вызывается, слушатели сняты.
- [ ] Нет перестроек всего экрана на кадр; `AnimatedBuilder`/`AnimatedWidget` + `child`.
- [ ] Анимируются transform/opacity; тяжёлое — за `RepaintBoundary`; твины — статические.
- [ ] `MediaQuery.disableAnimations` учтён, есть статический путь.
- [ ] Hero: теги уникальны и стабильны, деревья совместимы, `Material`, аспект.
- [ ] Изменения с навигацией, жестами, lifecycle закрыты widget/интеграционными тестами; визуал проверен запуском/скриншотом.
- [ ] Если визуально проверить нельзя — указано, что проверено статически и что осталось непроверенным.
