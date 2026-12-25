# Доступность, формы, motion, UX-перф

Источник: AsyrafHussin/agent-skills (web-design-guidelines).

## Accessibility (CRITICAL)

- Семантический HTML вместо `div`-супов; корректная иерархия заголовков (один
  H1 на страницу, без пропусков уровней).
- Skip-ссылки; полная клавиатурная навигация; видимый focus; управление
  фокусом (ловушка в диалогах, возврат фокуса).
- ARIA-атрибуты только где нужно (role, aria-label, aria-describedby,
  aria-expanded, aria-current); не заменять семантику ARIA.
- Контраст WCAG AA (4.5:1 текст, 3:1 крупный/UI); alt-текст по смыслу (декоративное —
  пустой alt).
- Ошибки форм: связаны с полем, объявляются скринридеру (`aria-live`, role=alert).
- Live regions для динамического контента.
- WCAG 2.2: target size (24×24), focus not obscured, dragging alternatives,
  redundant entry, accessible authentication, consistent help.

## Формы

- `autocomplete`-атрибуты (`name`, `email`, `one-time-code`…); правильные
  `type`/`inputmode`.
- Label связан с input; placeholder не заменяет label; подсказки до ошибки.
- Ошибка: что не так и как исправить; inline-валидация после blur/ввода.
- Многошаговые формы: прогресс, сохранение шага, понятные кнопки назад/вперёд.
- Submit: блокировка на время отправки, видимый прогресс, явный результат.

## Motion

- `prefers-reduced-motion` уважать (WCAG AAA): убрать/сократить анимации.
- Не полагать контент на анимацию — всё видно и без неё.

## Performance & UX

- Изображения: lazy-loading для below-the-fold, `width`/`height`/`aspect-ratio`
  против CLS, современные форматы.
- Резервировать место под асинхронный контент (CLS < 0.1).
- Шрифты: `font-display`, preload только критичного.

## Чеклист

- Семантика, заголовки, фокус, клавиатура, контраст, alt?
- Формы: label, autocomplete, ошибки доступны, submit-feedback?
- reduced-motion уважён; CLS/изображения в порядке?
