# Frontend rules

## UI strategy

Основной путь — готовый UI-kit или существующие компоненты проекта. Не писать handcrafted UI-компоненты с нуля только ради визуального отличия: агенты и команды слишком часто получают непоследовательные состояния, accessibility-проблемы и рассыпающиеся tokens.

Разрешённые пути:

- существующий UI-kit проекта;
- framework-specific kit;
- composable accessible primitives;
- импорт и перенос дизайна из Figma, когда Figma является внешним контрактом;
- новый компонент только если в проекте нет подходящего и reuse/compose действительно не решает задачу.

## Figma import

Figma — не эстетическая подсказка, а спецификация, если пользователь явно просит перенос макета.

- сохранять authored layout, tokens и states;
- не «улучшать» дизайн по вкусу агента;
- отмечать технические отклонения;
- accessibility, security, responsive behavior и reduced motion остаются hard floors;
- если hard floor конфликтует с макетом, задать вопрос или записать deviation, не менять молча;
- проверять результат рендером, а не только исходным JSX/Vue-кодом.

## Reuse before new component

Перед созданием Button/Card/Dialog/Input/Table:

1. найти существующий компонент;
2. проверить его states и API;
3. расширить или скомпозировать его;
4. создать новый только при доказанном отличии поведения.

Не делать:

- второй компонент с тем же визуальным поведением под другим именем;
- отдельные `Mobile*` и `Desktop*` деревья, если достаточно CSS/container queries;
- копию компонента ради одной изменённой строки;
- новую UI-библиотеку рядом с уже выбранной.

## AI-tell checks in UI code

Проверять конкретные риски:

- placeholder-gradient, glow, blobs, particles и декоративные фоны без требования дизайна;
- случайные radius/shadow/color tokens, не совпадающие с системой проекта;
- невидимый контент до запуска animation/JS;
- `window`/DOM-доступ в SSR-коде без guard;
- animation без reduced-motion fallback;
- layout, который ломается на узкой ширине или при длинном тексте;
- icon-only controls без accessible name;
- native confirm/select там, где проектный kit требует Dialog/Select;
- обработчик, который не имеет loading/empty/error/success states;
- кликабельный `div` вместо семантического элемента;
- hydration-sensitive дата/случайность без стабильного server/client значения.

Не объявлять AI-tell только по вкусу. Внешний брендовый или Figma-дизайн может намеренно содержать градиент, необычную типографику или плотную композицию; тогда проверяются fidelity, a11y, performance и correctness.

## Baseline

Для каждой UI-фичи проверить минимум:

- loading, empty, error и success;
- клавиатурную навигацию и accessible names;
- reduced motion;
- узкую ширину и длинный контент;
- SSR/hydration, если framework его использует;
- существующие tokens и component API.
