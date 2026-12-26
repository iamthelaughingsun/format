---
name: humanize-text
description: "Use when editing Russian/English prose to remove AI-writing tells — «очеловечь», «убери AI», «перепиши моим языком», перевод EN→RU, lint-режим — three layers (lexicon, rhythm, voice), blacklists, fact-lock. Even if the user only says «это звучит как нейронка». Not for code, commits or identifiers."
metadata:
  hermes:
    category: format
    tags: [format, humanizing]
  compatibility:
    hermes: true
    claude_code: true
    opencode: true
    gemini_cli: true
    antigravity: true
---

# humanize-text

## TL;DR — если прочитано только начало

- Факт-замок: числа, даты, имена, цитаты — неизменны; новую конкретику не
  выдумывать.
- Чинить три слоя: лексика → ритм → голос; правка только лексики оставляет
  текст машинным.
- Показать: драфт → аудит → финал → сводка правок.


Редактура текста против AI-сигнатур: лексика, ритм, голос. Смысл и факты не
меняются — меняется форма.

## Когда включать

Явная редактура («очеловечь», «убери AI», «перепиши моим языком»),
генерация документов с калиброванным голосом, перевод EN→RU «естественно»,
lint-режим («найди AI-tells, не переписывай»). Не трогает код, коммиты,
идентификаторы.

## Два правила без исключений

1. **Факт-замок.** Числа, даты, имена, цитаты — неизменны. Новую конкретику не
   выдумывать: выдумка хуже канцелярита. Нет числа — спросить или убрать claim.
2. **В выводе — нейтральная лексика.** Мат и матерные цитаты не переносятся даже
   из входного голоса.

## Три слоя — чинить все

- Слой 1, лексика: `references/word-blacklist-ru.md`, `-en`, `-zh`, `-de`.
- Слой 2, синтаксис и ритм: `references/sentence-patterns.md`,
  `references/rhythm-burstiness.md`.
- Слой 3, голос: `references/voice-and-soul.md`, `references/voice-profile.md`.

Правка только лексики оставляет текст машинным: детекторы комбинируют
perplexity + burstiness + стилометрию (`references/detection-mechanics.md`).

## Workflow (кратко)

1. Прочитать вслух — метроном = AI.
2. Голос — из `voice-profile.md`, не generic human.
3. Светофор по абзацам до правок: красный (3+ маркера → перепись), жёлтый
   (1–2 → точечно), зелёный (не трогать).
4. Скан трёх слоёв + `false-positives.md` перед вердиктом.
5. Драфт-перепись; аудит «почему всё ещё AI» — назвать 3–5 tells; финал.
6. Показать: драфт → аудит → финал → сводка правок (короткий текст — драфт и
   финал совместить).

Полный workflow, детектор-петля (GigaCheck/ZeroGPT), EN→RU, lint-режим и
таблица reference-файлов — в `references/workflow.md`.

## Границы

RU/EN — полная глубина; ZH/DE — свои файлы; остальные — общие механики.
Не пересказ вместо редактуры: меняется форма, не смысл.

## Gotchas

- Число без источника — не выдумывать, спросить или убрать claim.
- Переписывание только лексики оставляет машинный ритм: проверь burstiness.
- Ложное срабатывание на термин/цитату/код — не трогать (`false-positives.md`).
- Не менять смысл и оформление кода/коммитов/идентификаторов.

## Когда что читать

База: `references/workflow.md` (входная точка: триггеры, слои, lint, индекс).

- Лексика → `word-blacklist-ru.md`, `word-blacklist-en.md`, `word-blacklist-de.md`, `word-blacklist-zh.md` (+ `zh-mechanical-detector.md`), `ru-humanizer-variants.md`.
- Синтаксис и ритм → `sentence-patterns.md`, `rhythm-burstiness.md`.
- Голос → `voice-and-soul.md`, `voice-profile.md`.
- Верификация → `audit-techniques.md`, `false-positives.md`,
  `positive-craft.md`, `detector-calibration.md`, `detection-mechanics.md`.
- Русская норма → `technical-russian.md`, `russian-editorial.md`.
- Примеры → `before-after-library.md`, `genre-calibration.md`,
  `register-conventions.md`, `literary-logic-editing.md`,
  `statistical-tells.md`, `human-perception.md`, `llm-fingerprints.md`,
  `source-fabrication.md`, `chatbot-copypaste-artifacts.md`.
- `scripts/gigacheck.sh` — прогон GigaCheck по файлу.
