# Адаптивный и десктопный UI во Flutter

Источник: MADTeacher/mad-agents-skills (flutter-adaptive-ui, MIT).

## База: констрейнты, а не тип устройства

- Адаптив строится на доступных констрейнтах, а не на платформе: `Platform.isIOS`/`Platform.isAndroid`, имена устройств, `OrientationBuilder` и поле `orientation` из `MediaQuery` для выбора раскладки — запрещены.
- Правило лейаута: **constraints go down, sizes go up, parent sets position**. Родитель передаёт 4 числа (min/max ширины и высоты), задаёт позицию; виджет возвращает свой размер в этих пределах.
- Размер окна не равен «телефон/планшет»: маленькое окно на большом экране, multi-window, picture-in-picture, ChromeOS-окно. `MediaQuery.of` даёт ложное «маленький экран», а лок портрета — приложение в центре с чёрными полями.
- Три вида боксов по констрейнтам: тянуться максимально (`Center`, `ListView`), по размеру детей (`Transform`, `Opacity`), фиксированного размера (`Image`, `Text`); `Container` зависит от аргументов.
- `ConstrainedBox` накладывает только **дополнительные** констрейнты к родительским: под экраном-родителем его `minWidth/maxWidth` игнорируются, нужна `Center`/`Align`-обёртка.
- `SizedBox.expand` даёт tight-констрейнты; `Scaffold`/`Center` — loose: `Container(width: 100)` в `Center` станет 100, в `Scaffold` растянется.
- `Expanded` игнорирует ширину ребёнка и забирает долю, `Flexible` разрешает быть меньше. `Row` не ограничивает детей → длинный текст даёт overflow-полосу; лечится `Expanded`/`Flexible`, а не шрифтом и `clip`.
- `MainAxisSize.min` — ряд/колонка не занимают всю главную ось.
- `UnconstrainedBox` → overflow-warning; `OverflowBox` молча обрезает без warning; `FittedBox` масштабирует только ограниченного ребёнка (бесконечный — ошибка); `LimitedBox` действует лишь при бесконечных констрейнтах от родителя.

## Брейкпоинты

- Compact — `width < 600`; Medium — `600 <= width < 840`; Expanded — `width >= 840`.
- Material-гайд: нижний `NavigationBar` при `< 600`, боковой `NavigationRail` при `>= 600`.
- Ветвить по доступному размеру окна/родителя, не по типу устройства; проверять и высоту, не только ширину.
- Не дублировать целые экраны: локальный reflow (`GridView.extent`, adaptive flex, ограничение ширины контента) дешевле.

## Замер: MediaQuery или LayoutBuilder

- `MediaQuery.sizeOf(context)` — размер **app window** в logical px, для решений уровня приложения/страницы. Вместо `MediaQuery.of` (тот тянет весь `MediaQuery`). Чтение в `build` подписывает `BuildContext` на изменение размера — он пересоберётся.
- `LayoutBuilder` — констрейнты **родителя** для конкретного места дерева: отдаёт `BoxConstraints` (диапазоны min/max), а не `Size`; ветка по выделенной подвиджету области, а не по окну.
- `LayoutBuilder` ограничивает пересборку поддеревом, которому важен размер.
- Полноэкранный виджет при маленьком окне: решение по `sizeOf` (размер окна), а не по размеру экрана.

## Поток: Abstract → Measure → Branch

1. Abstract — вынести общие данные до ветвления: `Destination` (иконка + подпись) для `NavigationBar` и `NavigationRail`; общий контент для `Dialog` (fullscreen и modal).
2. Measure — `MediaQuery.sizeOf` (окно) или `LayoutBuilder` (констрейнты родителя).
3. Branch — по брейкпоинтам/возможностям; Capability/Policy — для «что может / что следует».
- Минимальное изменение, сохраняющее состояние: скролл, выбранный destination, ввод формы, фокус стабильны при resize/orientation/fold.
- Перед правкой найти: навигацию, диалоги, списки, гриды, фиксированные width/height, orientation-чеки, `Platform.*`, кастомный input/focus.

## Адаптивная навигация

- Одна модель назначений на оба виджета; `selectedIndex` общий, переключение не теряет выбор.
- Узко (`<600`): `Scaffold.bottomNavigationBar` → `NavigationBar(selectedIndex:, onDestinationSelected:, destinations: [NavigationDestination(...)])`.
- Широко (`>=600`): `NavigationRail(selectedIndex:, onDestinationSelected:, labelType: NavigationRailLabelType.all, destinations: [NavigationRailDestination(...)])` рядом с `Expanded(child: body)` в `Row`.
- Выбор раскладки одной строкой:

```dart
final width = MediaQuery.sizeOf(context).width;
return width >= 600 ? _buildLargeLayout() : _buildSmallLayout();
```

- `PageStorageKey` — для списка, чей лейаут не меняется при resize/orientation (иначе скролл сбрасывается); при смене лейаута позицию считать вручную.
- Состояние по умолчанию переживает поворот/resize/fold; теряется — искать плагин/натив-расширение, не поддержанное на форме.

## Диалоги, списки, гриды, формы

- Диалог: контент один, оболочка (fullscreen/modal) ветвится по размеру.
- Гриды: `GridView.extent(maxCrossAxisExtent: 150, ...)` — колонки по доступной ширине; `GridView.count` — фиксированное число колонок; `GridView` скроллит сам.
- Списки: `ListView`/`ListTile` — готовые; `ListView` скроллит, `Column` — нет.
- Формы и контент: не растягивать поля, карточки, строки текста на всю ширину окна — max-width или многоколоночность; `InputDecorator` без ограничения ширины даёт `unbounded width`.
- Широкий экран: `LayoutBuilder` + `GridView` для multi-column, а не копирование экрана.
- `Stack` — только для наложения; содержимое `Stack` и `Card` не скроллится.

## Ввод: touch → мышь → клавиатура

- Сначала рабочий touch-UI (на десктопе быстрее итерация, но проверять на телефоне); затем плотность (visual density) под мышь; затем ускорители: hover, шорткаты, focus traversal, клавиатурная активация.
- Шорткаты, ПКМ, колесо — альтернативы-ускорители, не единственный путь к функции.
- Material-виджеты дают дефолты для touch/mouse/keyboard; для кастомных обязательны: `MouseRegion` (hover), `FocusNode` (клавиатурный фокус), `Semantics` (screen reader).
- Частые сценарии должны работать с клавиатуры — a11y-практики для больших устройств.
- Не блокировать ориентацию: лок портрета — риск для a11y; Android large-format tiers требуют portrait+landscape, Android умеет игнорировать лок, Apple ждёт обе ориентации.
- Длинный/локализованный текст в `Row` — в `Expanded`/`Flexible`; `MediaQuery.textScalerOf` и системный крупный шрифт проверять (reflow, не обрезка); `SafeArea` — отступы от вырезов и системных зон.

## Capability и Policy

- Capability — что код **может** (есть API, ограничения ОС, железо вроде камеры). Policy — что код **должен** (правила сторов, дизайн-предпочтения, тексты/ассеты под хост, серверные флаги).
- Разделять даже при похожей структуре: разные причины меняться после релиза.
- Методы называть по решению, не по платформе: `shouldShowExternalPurchase()`, `canOpenExternalPurchase()`, `requirePermissionDialogFlow()`.
- Реализации: compile-time (жёсткие правила платформы), runtime (наличие тач-экрана: Android-фича, web max touch points), RPC-backed (постепенный роллаут).
- UI зависит от именованного решения, не от `Platform.*`; `dart:io`-проверки изолировать от web-сборки, не тащить в общий UI.
- Ветвление тестировать моками Capability/Policy: widget-тест не меняется при смене платформенного поведения.

```dart
class PurchasePolicy {
  const PurchasePolicy({required this.externalPurchaseAllowed});
  final bool externalPurchaseAllowed;
  bool shouldShowExternalPurchase() => externalPurchaseAllowed;
}
```

## Ловушки

- `MediaQuery.of` вместо `sizeOf`; `OrientationBuilder`/`orientation` вверху дерева.
- Проверка «телефон/планшет» или `Platform.isAndroid` для раскладки.
- Лок портрета «для MVP» — долг для адаптива.
- Контент на всю ширину экрана: строки текста, поля, карточки.
- Дублирование экранов вместо локального reflow.
- `Row` без `Expanded` вокруг текста → overflow; `Container(width:)` под `Scaffold` не держит ширину.
- Потеря состояния (скролл, таб, ввод, фокус) при resize/fold.
- Кастомные виджеты без `MouseRegion`/`FocusNode`/`Semantics`.
- Ветвление через `MediaQuery` на весь экран вместо `LayoutBuilder` в локальном месте — лишние пересборки.

## Чек-лист валидации

- `flutter analyze` — обязательно.
- Widget-тесты, если менялись ветвление, состояние навигации, фокус, Policy/Capability.
- Прогон ширин: `<600`, `600–839` (если есть отдельная tablet-раскладка), `>=840`; отдельно — низкое окно.
- Нет новых overflow-полос, обрезанного текста, потерянного выбранного состояния, сброшенного скролла, сломанного клавиатурного обхода.
- `PageStorageKey` там, где лейаут списка не меняется; состояние выжило поворот/resize/fold.
- Desktop-сборка: `flutter build linux`; «works» без вывода не заявлять.
- Прогон невозможен — сообщить блокер и риск: без width-check и analyze адаптив не считается проверенным.
- Ассеты-стартеры (`responsive_navigation.dart`, `capability_policy_example.dart`) копировать только после `flutter analyze` в целевом или scratch-проекте.
