# Как гонять evals

1. Модели дают только frontmatter-descriptions скиллов (как при progressive
   disclosure), без SKILL.md.
2. Промпт — из `scenarios.md`. Модель отвечает (или вызывает скилл, если
   харнесс это позволяет).
3. Оценка: Trigger 0/1, Compliance 0–2 (0 — правил нет, 1 — часть, 2 — все),
   Boundary 0/1 (1 — чисто). SU = (Trigger + Compliance/2 + Boundary)/3.
4. Записать в таблицу baseline ниже; сравнить после правок скиллов.

## Baseline

| Дата | Модель | Среднее SU | Провалы |
|---|---|---|---|
| │ | │ | │ | │ |
