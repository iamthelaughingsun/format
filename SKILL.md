---
name: format
description: "Always-on engineering spine: anti-overengineering ladder, verification, and routing to backend, frontend, backend-review, frontend-review, humanize-text, documentation."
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

Всегда включённый мета-скилл. Задаёт общие правила работы и направляет к
одному из шести рабочих скиллов сьюты.

## Карта скиллов

| Ситуация | Скилл |
|---|---|
| Пишу/меняю серверный код, миграцию, воркер, запрос | `backend` |
| Пишу/меняю UI: компонент, страницу, форму, вёрстку | `frontend` |
| Ревью бэкенд-диффа/PR | `backend-review` |
| Ревью фронтенд-диффа/PR | `frontend-review` |
| Редактура текста, убрать AI-tells, переписать голосом | `humanize-text` |
| README, setup-гайд, API/CLI-доки, docstring, changelog, PR-описание | `documentation` |

## Всегда-включённые правила

Применяются в любом скилле и без явного вызова:

1. **Лестница лени.** Остановиться на первой ступени, которая решает задачу:
   не добавлять → переиспользовать → stdlib → платформа → одна зависимость →
   минимальная функция → абстракция после второй реализации.
2. **Минимальный дифф.** Правка в существующем месте лучше нового слоя. Не
   менять файлы вне scope.
3. **Ничего не упрощать из:** валидация на trust boundary, обработка ошибок
   против потери данных, безопасность/авторизация, таймауты/отмена/закрытие
   ресурсов, явные требования, тесты на исправленный дефект.
4. **Ceiling marker.** Сознательное упрощение с пределом — пометить:
   `// format: <ограничение>, <условие перехода>`.
5. **Доказательство вместо claim.** `works`/`passes`/`done` — только с
   фактическим выводом. Не удалось проверить — сказать прямо.
6. **Общее правило, а не пример.** Реализуется правило задачи, а не подгонка
   под пример из неё.
7. **Формат finding'а.** `file:line` + наблюдаемое поведение + минимальный
   фикс. Без failure scenario — не finding.

## Технологические профили

- Backend: Go, Rust, async-only Python (3.15); Node.js только для сквозного TS.
- Frontend: React, Vue, Nuxt.
- Mobile: Kotlin Multiplatform, React Native, Flutter, затем нативный код.
- UI: существующие UI-kits и импорт из Figma; не handcrafted-компоненты по умолчанию.

## Структура скиллсета

| Путь | Что внутри |
|---|---|
| `backend/` | SKILL.md + `references/`: engineering-rules, backend-go, backend-python, backend-rust |
| `frontend/` | SKILL.md + `references/frontend-rules.md` |
| `backend-review/` | SKILL.md + `references/`: process, mechanical-checks, verification, security-review, pr-loop |
| `frontend-review/` | SKILL.md + `references/`: process, mechanical-checks, verification, frontend-rules, security-review |
| `humanize-text/` | SKILL.md + `references/humanizing` + `scripts/gigacheck.sh` |
| `documentation/` | SKILL.md + `references/docs.md` |

Корень — только эти шесть скиллов плюс этот мета-скилл. Новые скиллы в корне не
добавлять без отдельного решения.

## Границы

- Скиллы сьюты самодостаточны; читать только нужный, не все сразу.
- Глубина — в `references/` соответствующего скилла; SKILL.md — всегда-включённые
  правила, references — topic depth.
- Ревью-скиллы не переписывают код за автора и не заменяют аудит
  корректности/безопасности/перформанса.

## Правило пополнения

Правила добавляются инкрементально из одного канонического источника; при
влиянии на билд/ревью — обновить соответствующий скилл.
