# Виджеты, вёрстка и ошибки Flutter

Источник: evanca/flutter-ai-rules (flutter-best-practices, flutter-errors, dart-coding-practices, MIT).

## Выбор виджетов вместо Container

- Вместо `Container` — намеренный виджет под задачу: `Padding` (отступы), `SizedBox` (фиксированный размер/зазор), `ColoredBox` (фон), `DecoratedBox` (рамка, градиент, радиус), `Center` (центрирование). Все `const`-able и читаются с первого взгляда.
- `Container` — только когда реально комбинируются несколько свойств сразу (например, отступ + цвет).
- Подвох при переделке: `Container` кладёт отступы **внутрь** рамки; ручная связка `DecoratedBox` + `Padding` — нет. После замены сверять визуал.
- `Stack` — только для наложения: базовый виджет первым в `children`, остальные поверх; содержимое `Stack` не скроллится. Толкать `Positioned` с хардкод-координатами и «размерами как на макете» — не вёрстка.
- `transform`/margin вместо потока — только для наложения, бейджей, якорей, минимальных touch-target, ограничения ширины чтения, aspect ratio; намерение — в коде или комментарии.
- `StatelessWidget` по умолчанию; `build` — только рендер, без бизнес-логики (логика — в Cubit/ViewModel, у него нет `BuildContext`).
- `const`-конструкторы везде, где возможно: Flutter переиспользует инстансы вместо пересоздания на каждом ребилде.
- Шрифты, иконки, брейкпоинты, цвета — из темы/констант, не хардкодом; исключение по цвету — только `// ignore:` с причиной в той же или предыдущей строке.
- Дробить большие виджеты на мелкие `const`-виджеты: меньше сложность, быстрее ребилды.
- Линты автоматизируют выбор: `leancode_lint` → `use_padding`, `use_colored_box`.

## Констрейнты: правило, из которого всё следует

- **Constraints go down. Sizes go up. Parent sets position.** Виджет получает 4 числа от родителя (min/max width, min/max height), сообщает размер детям, расставляет их, возвращает свой размер родителю.
- Вёрстка однопроходная: виджет не может выбрать любой размер, не решает свою позицию на экране и не знает дерево целиком. Ребёнок, желающий другой размер, может быть проигнорирован — задавай выравнивание явно.
- Три типа боксов: «быть максимальным» (`Center`, `ListView`), «быть по детям» (`Transform`, `Opacity`), «быть конкретным» (`Image`, `Text`). `Container` меняет тип по аргументам.
- `ConstrainedBox` накладывает **дополнительные** констрейнты поверх полученных: без `Center`/`Align` сверху экранные tight-констрейнты перебивают `BoxConstraints(minWidth: 70, maxWidth: 150)`.
- `SizedBox.expand` = tight-констрейнты «во весь родитель»; `Center`/`Align` = loose (можно меньше).
- `UnconstrainedBox` снимает констрейнты → ребёнок шире экрана даёт overflow; с бесконечной шириной — `BoxConstraints forces an infinite width.`
- `LimitedBox` ограничивает только при бесконечных констрейнтах от родителя; при `Center` лимит не применяется.
- `FittedBox` масштабирует только bounded-ребёнка; с `width: double.infinity` не рендерит ничего и ругается.
- `RenderFlex overflowed` возникает потому, что `Row`/`Column` не навязывают детям констрейнты (как `UnconstrainedBox`), и дети оказываются шире/выше доступного.

## Column, Row, Flex: Expanded, Flexible, Spacer

- Ось — от констрейнтов наружу: вертикально — `Column`, горизонтально — `Row`. `Column` не скроллится: не влезает — `ListView`/скролл.
- `Expanded` — забрать долю свободного места и **принудительно** получить её ширину/высоту (предпочтительный размер ребёнка игнорируется); `Flexible` — может взять меньше доли; `Spacer` — пустой растяжимый разделитель.
- `flex: 2` — ровно вдвое от свободного места; все `Expanded` в `Row` делят место пропорционально `flex`.
- `Expanded`/`Flexible` — только под `Row`, `Column`, `Flex`. Вне них — `Incorrect use of ParentDataWidget`.
- Ненулевой `flex` на неограниченной главной оси запрещён: внутри скролла/неограниченной высоты `Expanded` ломает вёрстку — убрать.
- Вложенной колонке, которой нужна остаточная высота, — `Expanded`; фиксированные зазоры — `SizedBox`, не `Container`-прокладки.
- `Wrap` — перенос по строкам, когда элементы не должны сжиматься (чипы, теги).
- Overflow лечится констрейнтами и содержимым, а не `clip`/уменьшением шрифта. Контент, который законно не влезает, — скроллить.

## Списки, скролл, sliver'ы

- `ListView` — `Column` с автоскроллом; `GridView` — двумерный скролл: `GridView.count` (число колонок), `GridView.extent` (макс. ширина плитки, удобно для больших экранов).
- `ListView`/`GridView`/любой scrollable внутри `Column` требует ограниченной высоты: `Expanded` или `SizedBox(height: ...)`.
- `Card` по умолчанию сжимается до 0×0 и не скроллится — задавать размер через `SizedBox`.
- Каждый скролл — свой `ScrollController`; один инстанс на два scroll view → обращение к позиции падает.
- Виджеты, возвращающие sliver, называются с префиксом `Sliver` (`SliverDashboardAppBar`, не `DashboardAppBar`): sliver в роли box (и наоборот) — ошибка рантайма, а не компиляции; имя — единственная защита. Линт `prefix_widgets_returning_slivers`.
- `PageStorageKey` сохраняет позицию скролла при пересоздании списка; `LayoutBuilder` ограничивает ребилды нужным поддеревом, `ValueKey` — стабильная идентичность.

## Адаптивность

- Решение принимается по доступным констрейнтам, а не по типу устройства: `MediaQuery.sizeOf(context)` — окно/страница, `LayoutBuilder` — выделенная родителем область.
- Не использовать `Platform.isIOS`/`Platform.isAndroid`, имена устройств, `OrientationBuilder` и проверку `orientation` у верха дерева для выбора лэйаута.
- Брейкпоинты по ширине: compact `< 600`, medium `600–839`, expanded `≥ 840`.
- Не растягивать текстовые поля, карточки, списки и текст на всю ширину большого окна: max-width для чтения, multi-column, `GridView.extent`.
- Ориентацию не лочить; состояние (скролл, выбранная вкладка, ввод формы, фокус) переживает resize/orientation/fold.
- Проверять высоту, а не только ширину; проверка — на compact и expanded (и medium, если есть отдельный лэйаут) + `flutter analyze`.
- Touch — первый; hover (`MouseRegion`), клавиатура (`FocusNode`, shortcuts), семантика — потом.

## Формы и инпуты

- Ввод — `TextEditingController`, фокус — `FocusNode`; оба создаются в `State` и **обязательно** освобождаются в `dispose()` (`controller.dispose()`, `focusNode.dispose()`), иначе утечка.
- `TextEditingController` — источник значения поля; подписка через `addListener` или `TextFormField`/`ValueListenableBuilder` (контроллер — `ValueListenable<TextEditingValue>`).
- Группа полей — `Form` с `GlobalKey<FormState>`; валидация — `validator` у `TextFormField` (`String?` — текст ошибки или `null`) и `formKey.currentState!.validate()`; `autovalidateMode` — осознанно, не всегда onUserInteraction (шум при первом вводе).
- `TextField`/`TextFormField` в `Row` — только в `Expanded`/`SizedBox`, иначе `InputDecorator` получает неограниченную ширину.
- Клавиатура и поведение: `keyboardType`, `textInputAction`, `onSubmitted`, `obscureText` для секретов; `FocusScope.of(context).unfocus()` перед сабмитом/навигацией.
- Кастомным виджетам и полям — `FocusNode` для клавиатурной навигации, `Semantics` для скринридера; порядок обхода фокуса логичный.
- Каждое поле — с текстовой меткой (`InputDecoration.labelText`), не только `hintText`/плейсхолдером; ошибка — текстом, привязана к полю и объясняет, как исправить.
- Ошибки полей и валидация — текст + иконка/подпись, не только цвет; динамические изменения (ошибки, загрузка) должен объявлять скринридер.
- Автосейв/сохранение черновика — чтобы не терять ввод; фокус и ввод формы не терять при resize/orientation/fold.
- Никогда не вызывать `showDialog`/`setState` из `build` (см. ошибки ниже) — только из действия пользователя.

## Текст, локализация, длинные строки

- Текст и переменный контент в `Row` — всегда в `Expanded`/`Flexible`; иначе длинная/локализованная строка даёт `RenderFlex overflowed`.
- Обязательная проверка: `MediaQuery.textScalerOf(context)` (крупный системный шрифт) и самые длинные локализованные строки; reflow при 200% без обрезки и горизонтального скролла.
- Переполнение строки — `maxLines` + `TextOverflow.ellipsis` (или перенос), а не обрезание фиксированной высотой; для одно-строчных заголовков допустим `FittedBox`, но не как лечение верстки на всех текстах.
- `SafeArea` — от системных вырезов и жестовой полосы; не полагаться на фиксированные отступы «под статус-бар».
- Строки — `flutter_localizations` + `intl`, gen-l10n: `l10n.yaml`, `.arb` в app-пакете, доступ через `context.l10n`.
- Переиспользуемый UI-пакет имеет право на вёрстку и взаимодействие; локализация, роутинг, состояние — у приложения. Строки передаются конструктором (`SettingsPageStrings.fromL10n(context.l10n)`), а не импортом локализации приложения.
- Свой `.arb` пакету — только если он публикуемый и строки переводятся независимо; фичевым пакетам монорепо строки даёт хост.
- Пикер языка не показывать при одном locale: `showLanguageSelector: AppLocalizations.supportedLocales.length > 1`; `locale` из settings-cubit прокидывать в `MaterialApp`; сначала второй `.arb`, потом UI выбора.
- Не склеивать предложения из фрагментов и не хардкодить форматы дат/чисел — только через gen-l10n/`intl`.

## Доступность в виджетах

- WCAG POUR: Perceivable / Operable / Understandable / Robust — линза аудита каждого экрана.
- Клавиатура: весь поток проходим, фокус видим, порядок логичный, ловушек нет; chooser/диалог закрывается клавиатурой.
- Скринридер: у каждого контрола осмысленные name/role/value; иконки-кнопки — с подписью (`tooltip`/`Semantics(label:)`); декоративное скрывать `ExcludeSemantics`; объединять связанное `MergeSemantics`.
- Изображения — с текстовой альтернативой или помечены декоративными; видео/аудио — captions/transcripts.
- Контраст: 4.5:1 для body, 3:1 для крупного текста; смысл не только цветом (ошибка = красный + иконка/текст).
- Цели нажатия — достаточно большие и разнесённые; таймеры отсутствуют, щедрые или настраиваемые; автосейв против потери данных.
- Motion: уважать reduced-motion (уменьшать, а не выключать обратную связь целиком); ничего чаще ~3 вспышек/сек.
- Zoom/reflow: 200% и системный крупный шрифт — без клиппинга и горизонтального скролла.
- Автопроверки (axe/Lighthouse/Accessibility Scanner) ловят около трети проблем — ручной прогон клавиатурой, скринридером, reduced-motion и крупным шрифтом обязателен.
- Инклюзивность (язык, культура, устройство, цена) — отдельная тема `inclusive-design`, не смешивать с a11y.

## Рантайм-ошибки: симптом → причина → лекарство

- `A RenderFlex overflowed by X pixels on the right/bottom.` — дети `Row`/`Column` шире/выше доступного. Лечение: `Expanded`/`Flexible` вокруг проблемного ребёнка (особенно `Text`), констрейнт размера; жёлто-чёрные полосы в debug. Не лечить `clip` и уменьшением шрифта.
- `Vertical viewport was given unbounded height.` — `ListView` (или другой scrollable) внутри `Column` без ограниченной высоты. Лечение: `Expanded(child: ListView(...))` либо `SizedBox(height: ...)`.
- `An InputDecorator... cannot have an unbounded width.` — `TextField`/`TextFormField` в контексте без ограничения ширины (`Row` без `Expanded`, `UnconstrainedBox`). Лечение: `Expanded`, `SizedBox` или иной родитель с шириной.
- `setState() or markNeedsBuild() called during build.` — `setState`/`showDialog` вызваны прямо в `build` (или в `initState` синхронно до кадра). Лечение: менять состояние из действия пользователя либо отложить через `WidgetsBinding.instance.addPostFrameCallback` в `initState`.
- `The ScrollController is attached to multiple scroll views.` — один `ScrollController` на два скролла одновременно. Лечение: свой контроллер каждому scrollable.
- `RenderBox was not laid out: ...` — виджет без констрейнтов/размера: `ListView`/`Column` без ограничений, пропавший констрейнт в дереве. Лечение: пересмотреть дерево; `Expanded` вокруг `ListView` в `Column`, явные `width`/`height` через `SizedBox`/`ConstrainedBox`.
- `BoxConstraints forces an infinite width.` — `UnconstrainedBox` с ребёнком `width: double.infinity` (или `FittedBox` с unbounded-ребёнком): Flutter не рендерит бесконечные размеры. Лечение: `LimitedBox`/констрейнт или убрать `UnconstrainedBox`.
- `Incorrect use of ParentDataWidget` — `Expanded`/`Flexible`/`Spacer` не под `Flex`/`Row`/`Column` (в т.ч. через промежуточный виджет). Лечение: поднять/обернуть правильно.
- `Sliver` в box-контексте (или наоборот) — не ловится компилятором; причина — имя без префикса `Sliver` и непонимание роли виджета.

## Инструменты диагностики

- **Flutter Inspector** в DevTools — визуализация дерева и констрейнтов виджета.
- **"Show guidelines"** — границы лэйаута и выравнивания.
- `debugPaintSizeEnabled = true;` временно в `main()` — раскраска границ боксов.
- `flutter analyze` + `leancode_lint` — до запуска; `patrol`/widget-тесты — на регресс вёрстки.
- Перф-взгляд: DevTools; «нет лишних пересборок и O(n²) на больших списках»; `const`-виджеты, локальные зоны пересборки.

## Гоччасы

- `Container` с `width/height` внутри tight-родителя (экран, `SizedBox.expand`) игнорирует свои размеры и растягивается.
- `Expanded` стирает предпочтительную ширину ребёнка; `Flexible` позволяет ему быть меньше — выбирай по смыслу.
- `ConstrainedBox` не работает без `Center`/`Align`/`UnconstrainedBox` над ним: «дополнительные» констрейнты не могут сузить уже заданные tight.
- `Container(padding, color)` и `DecoratedBox` + `Padding` дают разный визуал: у `Container` padding внутри рамки.
- Пустой `Container` без ребёнка и размера — заполняет всё пространство.
- `Wrap` вместо `Row`, если элементы не должны сжиматься; `ListView` вместо `Column`, если контент может не влезть.
- `MediaQuery.sizeOf`, а не `orientation`/`Platform.*`/`OrientationBuilder`; `LayoutBuilder` — для поддерева.
- Контроллеры и `FocusNode` без `dispose()` — утечка; `setState` после `await` — только после `context.mounted`.
- Ошибка `RenderFlex overflowed` почти всегда всплывает только на длинной локализованной строке или крупном системном шрифте — проверяй их, а не «Hello World».

## Чеклист ревью

1. Виджеты намеренные, не `Container`-свалка? `const` где можно? Цвета/шрифты из темы, `// ignore:` с причиной?
2. Констрейнты не сломаны: нет `Expanded` вне `Flex`, нет scrollable в `Column` без `Expanded`/`SizedBox`, нет `TextField` без ширины?
3. `Row`/`Column` с текстом — текст в `Expanded`/`Flexible`; длинные и локализованные строки и `textScalerOf` проверены?
4. Списки/скроллы: свой `ScrollController`, `ListView` не в `Column` без высоты, sliver'ы с префиксом `Sliver`?
5. Адаптив: `MediaQuery.sizeOf`/`LayoutBuilder` вместо `orientation`/типа устройства; проверка на compact и expanded; состояние и фокус переживают resize?
6. Формы: контроллеры/`FocusNode` диспоузятся, поля с метками, ошибки текстом, `Form`-валидация осознанна?
7. a11y: клавиатура, скринридер, контраст, цели, reduced-motion, reflow 200%?
8. Рантайм: проверено отсутствие overflow-полос, `RenderBox was not laid out`, `setState during build`?
