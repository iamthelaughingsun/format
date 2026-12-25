# Документация проекта: структура, гигиена, жизненный цикл

Источник: AsyrafHussin/agent-skills (project-docs, 25 правил). Три режима:
bootstrap (новый проект), audit (чистка), reference (как называть/куда класть).

## Структура

```
.
├── README.md              # обязателен
├── CHANGELOG.md           # с первого релиза, Keep a Changelog
├── LICENSE
├── CONTRIBUTING.md        # если внешние контрибьюторы
├── SECURITY.md            # если внешний контур
├── CODE_OF_CONDUCT.md
├── .github/CODEOWNERS
└── docs/
    ├── architecture/      # overview.md, data-model.md
    ├── adr/               # 0001-record-architecture-decisions.md
    ├── guides/            # getting-started.md, deployment.md, local-development.md
    ├── runbooks/          # deploy-production.md, incident-response.md
    └── archive/<year>/    # устаревшее
```

## Имена

- Корневые конвенционные файлы — `UPPERCASE.md` (README, CHANGELOG, LICENSE).
- В `docs/` — kebab-case; ADR — с номером (`0007-cache-strategy.md`).
- Запрещено: даты в именах, `MyNotes.md`, PascalCase, `PLAN.md`/`TODO.md`/
  `TEMP.md`, маркеры `draft/final/v2`.

## Качество

- Краткость: длина — стоимость, не добродетель; убрать воду.
- AI-slop: филлер, подписи «hope this helps», generic-похвалы, маркетинговые
  слова — вычищать (см. `humanize-text`).
- Один H1, без пропущенных уровней, описательные заголовки.
- Блоки кода с языком, команды copy-pasteable, без непомеченных блоков.
- Ссылки описательные (не «click here»), относительные, без битых.

## Чистка (audit)

Ledger по каждому `.md`: **KEEP / UPDATE / ARCHIVE / DELETE / MOVE** с причиной
и действием. AI-планы/саммари, дубли, сироты, пустые заглушки (TBD/TODO),
`MyNotes.md` — кандидаты на удаление/архив; **никогда не удалять автоматически**
— показать ledger пользователю.

## Жизненный цикл

- «Last verified» дата на архитектурных доках.
- Устаревшее — в `docs/archive/<year>/`.
- ADR: proposed → accepted → superseded; создаётся на значимые решения.
- CHANGELOG-запись — в том же PR, что и изменение.
- CI: markdownlint, lychee (битые ссылки), проверка CHANGELOG на PR.
- Скаффолд шаблонов (README, CHANGELOG, ADR-0001) — только с одобрения.

## Чеклист

- Корневые файлы на месте, `docs/` по подпапкам, имена по конвенции?
- Нет битых ссылок, нет непомеченных блоков кода, один H1?
- Ledger чистки составлен; ничего не удалено без одобрения?
- CHANGELOG обновлён в том же PR; ADR на значимые решения?
