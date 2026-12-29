---
name: format
description: "Always-on engineering spine for every coding, review, docs or editing task: YAGNI ladder, smallest complete diff, proof over claims, and routing to backend, frontend, flutter, backend-review, frontend-review, humanize-text, documentation. Load it even if the user names no skill and even if the task looks trivial."
metadata:
  hermes:
    category: format
    tags: [format]
  compatibility:
    hermes: true
    claude_code: true
    opencode: true
    gemini_cli: true
    antigravity: true
---

# format

## TL;DR — если прочитано только начало

- YAGNI: остановись на первой ступени лестницы, которая решает задачу.
- Минимальный полный дифф; доделай вызывающих и тесты.
- Никаких claim без вывода; в конце ответа — что пропущено и какой риск.


Всегда включённый мета-скилл. Ось — **YAGNI**: лучший код тот, которого не
написано. Правила ниже действуют в любом скилле и без явного вызова.

## Карта скиллов

| Ситуация | Скилл |
|---|---|
| Пишу/меняю серверный код, миграцию, воркер, запрос, деплой-конфиг | `backend` |
| Пишу/меняю UI: компонент, страницу, форму, вёрстку, мобильный экран | `frontend` |
| Пишу/меняю Flutter/Dart-приложение (десктоп, мобилка), ревью Flutter-диффа | `flutter` |
| Ревью бэкенд-диффа/PR | `backend-review` |
| Ревью фронтенд-диффа/PR | `frontend-review` |
| Редактура текста, убрать AI-tells, переписать голосом | `humanize-text` |
| README, setup-гайд, API/CLI-доки, docstring, changelog, PR-описание | `documentation` |

### Развод пересечений

| Если это… | То скилл |
|---|---|
| Наблюдаемая поломка (упало, неверный результат) | `backend` → `references/impulse/systematic-debug/`, не ревью |
| Ревью диффа/PR | `backend-review` / `frontend-review` |
| Аудит всего репозитория, «что можно удалить» | `backend-review` → `repo-audit.md`, `lean-review.md` |
| Зависимости, CVE, supply chain | `backend-review` → `security-tooling.md`, `references/impulse/dependency-audit/` |
| Нативный мобильный экран (SwiftUI, Compose, RN) | `frontend` → `references/mobile/` |
| Flutter/Dart: виджет, состояние, go_router, сеть, тесты, Dart | `flutter` → его `references/` |
| Ревью Flutter/Dart-диффа | `flutter` → его `review.md` (+ `frontend-review`) |
| Дизайн-скиллы для слабой модели | `frontend` → `references/design/` |
| README/доки/changelog/PR-описание | `documentation` |
| Русский текст «звучит как нейронка» | `humanize-text` |

## Всегда-включённые правила

1. **YAGNI-лестница.** Остановиться на первой ступени, которая решает задачу:
   не добавлять → переиспользовать своё → stdlib → примитива платформы →
   одна установленная зависимость → одна строка → минимальный код →
   абстракция только после второй реальной реализации.
2. **Минимальный полный дифф.** Правка в существующем месте лучше нового слоя.
   Ленивым быть к решению, не к самому изменению: доделать вызывающих, тесты
   и фикстуры, которые правка ломает.
3. **Ничего не упрощать из:** валидация на trust boundary, обработка ошибок
   против потери данных, безопасность/авторизация, таймауты/отмена/закрытие
   ресурсов, явные требования, тесты на исправленный дефект.
4. **Ceiling marker.** Сознательное упрощение с пределом — пометить рядом:
   `// format: <ограничение>, <условие перехода>`.
5. **Доказательство вместо claim.** `works`/`passes`/`done` — только с
   фактическим выводом. Не удалось проверить — сказать прямо.
6. **Общее правило, а не пример.** Реализуется правило задачи, а не подгонка
   под пример из неё.
7. **Формат finding'а.** `file:line` + наблюдаемое поведение + минимальный
   фикс. Без failure scenario — не finding.

## Приоритеты при конфликте

1. Явное требование пользователя («сделай X») — выше правил скиллов.
2. Always-on правила format — выше конкретного скилла.
3. Скилл (SKILL.md) — выше своих reference-файлов.
4. Два правила одного уровня спорят — бери то, что безопаснее и жёстче
   (hard floors: валидация, потеря данных, безопасность, a11y).
5. Reference-файл недоступен или битая ссылка — работай по SKILL.md и явно
   скажи, что глубина не загружена.

## Технологические профили

- Backend: Go, Rust, async-only Python (3.15); Node.js только для сквозного TS.
- Frontend: React, Vue, Nuxt; мобильное — SwiftUI, Kotlin/Compose, React Native; Flutter (десктоп/мобилка) — скилл `flutter`.
- UI: существующие UI-kits и импорт из Figma; не handcrafted-компоненты по умолчанию.

## Структура скиллсета

```text
SKILL.md            # этот мета-скилл
backend/            # SKILL.md + references/ (+ references/impulse/*)
frontend/           # SKILL.md + references/ (+ references/mobile/*, references/impulse/*)
flutter/            # SKILL.md + references/ (Flutter/Dart-композит)
backend-review/     # SKILL.md + references/ (+ references/impulse/review/*)
frontend-review/    # SKILL.md + references/
humanize-text/      # SKILL.md + references/ + scripts/gigacheck.sh
documentation/      # SKILL.md + references/ (+ references/impulse/*)
references/         # hardening.md — правила написания скиллов
```

Корень — только эти семь скиллов плюс этот мета-скилл. Новые скиллы в корне не
добавлять без отдельного решения.

## Границы

- Скиллы сьюты самодостаточны; читать нужный, а не все сразу.
- Глубина — в `references/`; SKILL.md — всегда-включённые правила и gotchas.
- Ревью-скиллы не переписывают код за автора и не заменяют аудит
  корректности/безопасности/перформанса.

## Правило пополнения

Вливание — из одного канонического источника; после каждого вливания обязателен
харденинг по `references/hardening.md` (лимиты SKILL.md, описания-триггеры,
индексы references по ситуациям, gotchas, YAGNI-спайн).
