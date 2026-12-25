# Аудит безопасности проекта и триаж находок (ponytail-sec-audit / -triage)

Источник: andypitcher/ponytail-sec (MIT).

## Аудит (ponytail-sec-audit)

Полный аудит проекта в три прохода — те же три, что в `security-diff-pass.md`,
но по всему коду вместо диффа:

1. **Code** — код, которого не должно быть (YAGNI, stdlib, dead code).
2. **Dependencies** — все зависимости (health, OpenSSF Scorecard, freshness).
3. **Security** — все находки (kill-chain stages, kind, break-risk).

Выход: нумерованный отчёт с blast-radius-нарративом; те же правила про секреты,
ранжирование слоёв/стадий, break-risk и validation caveat. Аудит может сохранять
`findings.json` в `.ponytail-sec/` (компаньон-режим ничего не пишет).

## Триаж (ponytail-sec-triage)

Финальный гейт для выбранных находок (или вставленной находки): доказать,
опровергнуть или переоценить с учётом контекста репо и пользователя, и написать
один self-contained отчёт на находку.

Шаги: выбор находки → Step 0 контекст (репо, история, версии) → Step 1
evidence bundle и агент-проверка → отчёт.

Секции отчёта: Summary; Affected (компонент, место, commit, версии); Description
(код, проверенные митигации); Rating; Impact; Reproduction / Verification (точные
команды, включая runtime-проверки, которые ещё надо выполнить); Exploitation
scenario (для hardening — атака, которую фикс усложняет); Remediation (самый
маленький fix, только предложение); References (только реально использованные);
Appendix: triage notes (контекст, совпадения по истории location+title).

Правила: не выдумывать; если не доказано — понизить или отклонить; runtime
подтверждение обязательно для removal/tightening с medium/high break-risk.
