# E2E на Playwright

Источник: AsyrafHussin/agent-skills (e2e-playwright-testing).

## Локаторы (CRITICAL)

Приоритет: role → text (exact при неоднозначности) → label (для полей) →
placeholder → alt → title → `data-testid` → CSS/XPath (крайний случай).

Strict mode: не `.first()`, а `exact: true`, роль для разграничения или
`.filter({ hasText: ... })` → действие внутри строки.

## Аутентификация

- Setup-проект логинится один раз на роль и сохраняет `storageState` (в
  git-ignore); 2 логина на 90+ тестов. Для другой роли — `test.use({ storageState })`.

## Ассерты

- Auto-retrying `expect(locator)` (web-first), без ручных ожиданий.
- `toMatchAriaSnapshot()` для структуры области.

## Формы

- Дата/время: `fill()` ISO-значением (`YYYY-MM-DD`, `HH:mm`), не локальным
  форматом и не `keyboard.type()`.
- Кастомные чекбоксы (sr-only): клик по label, `check()` блокируется перекрытием.

## Организация

- Структура папок повторяет route-группы.

## Надёжность

- Никогда не `waitForTimeout`; ждать состояние/элемент.
- Флаки: `--repeat-each`, `--last-failed`, `--only-changed`, `failOnFlakyTests`.

## Параллелизм

- По умолчанию параллельны файлы; `fullyParallel: true` — если тесты
  независимы и создают свои данные.

## Чеклист

- Локаторы по роли/лейблу; strict mode без `.first()`?
- Storage state по ролям; web-first ассерты; нет `waitForTimeout`?
- Структура по route-группам; флаки ловятся тулингом?
