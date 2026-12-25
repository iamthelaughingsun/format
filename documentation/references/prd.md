# PRD: как писать требования к продукту

Источник: AsyrafHussin/agent-skills (prd-writing, 25 правил, 6-шаговый workflow).

## Workflow

1. **Assess** — существующий проект: сначала изучить код (модели, роуты, auth,
   паттерны); greenfield: спросить, что строим, обсудить идею, стек, ограничения.
2. **Clarify** — 3–5 вопросов (с вариантами A/B/C там, где есть выбор):
   проблема/зачем сейчас, пользователи, что НЕ делать, критерий готовности,
   ограничения (сроки, бюджет, команда). Неизвестное — TBD, не догадка.
3. **Draft** — 12 секций: Executive Summary; Problem Statement; Goals & Success
   Metrics (3–5 измеримых KPI); Personas; User Stories + Acceptance Criteria
   (As a / I want / So that, чекбоксы); Functional Requirements (FR-1…);
   Non-Functional (числа: performance, security, accessibility); Technical
   Specifications (данные, auth, роуты, интеграции); Out of Scope; Non-Goals;
   Dependencies & Risks; Open Questions (owner, due date).
4. **Review** — показать драфт, спросить про проблему, сценарии, границы, вопросы.
5. **Revise** — учесть фидбек, резолвнуть вопросы, обновить.
6. **Finalize** — финальный PRD, ссылки, статус.

## Правила при драфте

- Начинать с проблемы, не с решения.
- Вместо размытых слов — числа (`p99 < 200ms`, «10k DAU»); каждый критерий
  проверяем; Given/When/Then для сложных критериев.
- Out of scope и Non-goals — явные списки.
- Не прятать в требования решение («нужен Kafka» — назвать потребность).

## Чеклист

- Проблема сформулирована до решения?
- Есть KPI, измеримые NFR, testable acceptance criteria?
- Out of scope / Non-goals / Open questions с owner?
- Неизвестное помечено TBD, не выдано за факт?
