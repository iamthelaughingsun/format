---
name: humanize-text
description: "Use when editing prose to remove AI-writing tells: three layers (lexicon, rhythm, voice), RU/EN blacklists, fact-lock."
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
2. **Мат в вывод не идёт.** Входной голос может — вывод никогда.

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

## Глубина

- `references/workflow.md` — входная точка: триггеры, слои, workflow, lint, индекс.
- `references/detector-calibration.md` — замеры детекторов и честные пределы.
- `references/audit-techniques.md`, `-false-positives.md`, `-positive-craft.md` — верификация.
- `references/before-after-library.md` — примеры до/после.
- `references/russian-editorial.md` — русская редакторская норма: типографика, числа/даты, имена, сокращения, списки, цитаты/библиография, чеклист прохода.
- `references/ru-humanizer-variants.md` — дополнения от RU-хуманайзеров к маркерам и заменам.
- `scripts/gigacheck.sh` — прогон GigaCheck по файлу.
