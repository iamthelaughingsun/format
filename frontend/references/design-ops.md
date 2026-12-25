# Дизайн-системы: операции, аудит, моушн-стек

Источник: murphytrueman/design-system-ops, kwakseongjae/oh-my-design, phazurlabs/sumi, AThevon/genjutsu.

Формат: плотные правила, пороги и имена процедур. Всё взято из `skills/*/SKILL.md` исходников; где источник даёт диапазон — диапазон и указан. Скилл-обёртки («у тебя есть …») не воспроизведены — только то, что можно проверить.

---

## 0. Дисциплина доказательств (общая для всех аудитов)

- **Три исхода проверки, не два.** `findings` (проверка прошла и что-то нашла, с `file:line` + matched text) · `clean` (проверка прошла по реальным файлам, пусто) · `not applicable` (файлов такого типа нет — проверка не запускалась). **Not applicable сообщать как «не проверено», а никогда как «прошло»** (`design-audit/audit.py`: гребы на `src/` молчали в Next app-router/Nuxt 3, пустой вывод читался как чистое здоровье перед сдачей).
- **Positive control перед нулём.** Сначала прогнать паттерн по файлу, о котором известно, что он использует искомое, или по самим исходникам токенов. Ноль без positive control — «не подтверждено», а не «ноль» (token-compliance, adoption-report, governance-encoder).
- **Нет данных — не оценка.** В adoption-таблице нет строки «estimated»: либо цифра измерена (с указанием источника), либо сообщена командой, либо ячейка «not measured». Если ни у одной команды нет измерения — остановиться и выдать план сбора данных, а не заполнять таблицу догадками.
- **Severity и конфиг.** Иерархия `critical/high/medium/low`; `.ds-ops-config.yml` переопределяет (`severity.*`, `system.theming` поднимает hardcoded color до critical), `gates.*` задаёт, какие нарушения блокируют релиз. Отчёт называет, что inspected и что not reached (вики, Slack, люди).
- **Small-system gate: < 5 компонентов** — complexity distribution не считать; adoption переопределить как «доля реальных потребностей команды, которую покрывает система»; коммуникацию калибровать вниз (устный Sync вместо пакета документов).
- **Fact vs inference.** В отчётах писать «измерено / сообщено / недоступно»; помечать оценку как оценку.

---

## 1. Токены: аудит, соответствие, тема, дрейф

### 1.1 token-audit (архитектура определений)

- Три яруса: primitive (сырые значения) → semantic (намерение) → component (контекст). **Отсутствие component-яруса — не finding**; долг копится, когда ярусы размываются (component ссылается на primitive, semantic описывает внешность).
- **Descriptive vs prescriptive:** FAIL `color.semantic.blue` (описывает цвет), PASS `color.action.primary` (описывает роль). Систему не «нормализовать» под один конвеншен — искать, где структура работает против команд.
- **Raw value на semantic/component-ярусе** — структурный долг: токен, сырое значение, предлагаемая цель ссылки. Плюс дубли сырых значений без алиасов.
- **Coverage:** semantic-токены для default/hover/active/disabled/focus/error/success/warning; theme-aware алиасы, если темизация заявлена.
- **Orphans, alias chains, DTCG readiness** (готовность к 2025.10) проверяются отдельными проходами.
- Резолв алиасов — инструментом: `npx style-dictionary build --config …` или `npx terrazzo build` в scratch; ошибки инструмента — findings с именем инструмента.
- Figma как доп. источник: `--color-primary` в Figma `#0066CC` против `#0064CC` в коде — finding.

### 1.2 token-compliance (потребляющий код)

- Широкий поиск до ручной проверки: `rg '#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(|oklch\('` по css/scss/less/ts/tsx/js/jsx/vue, исключая `tokens/`, `dist/`, `node_modules/`.
- **GitHub code search не годится:** он отбрасывает `#`, поиск цвета даёт пустоту и читается как «чисто». Искать по локальному checkout.
- Ложные срабатывания: `#add`, `#faded` (CSS ID-селекторы) — отсекать вручную; `px` в стилях — сигнал по spacing.
- **Классификация:** hardcoded raw value · wrong-tier reference · tier leakage (component → primitive) · несистемное применение. Квантификация до деталей: «≈340 hex в 47 файлах» — рамка для summary.
- **Паттерн нарушений важнее счётчика:** концентрация в одном продукте/команде vs равномерное распределение → разные ответы.

### 1.3 token-documentation / theme-audit / drift-detection

- `token-documentation`: на токен — значение, намерение, когда использовать / когда нет, где применяется; документировать по ярусам, а не плоским списком.
- `theme-audit`: собрать **reference set** (`:root` / default-контекст резолвера / default-тему / базовый JS-объект), затем диффить остальные скоупы. **«Не переопределён» ≠ «отсутствует»** (наследование). Отдельно считать: определён только в не-default скоупе (реальная дыра); coverage component-токенов по темам (9 из 287 — gap); алиас, чей target не определён ни в одном сете — не резолвится никогда.
- `drift-detection`: четыре вида — visual, behavioural, API, token. Классифицировать **origin**: осознанное документированное исключение (может стать contribution) vs случайная локальная реимплементация (исправлять + корень). Сигналы: hardcoded-цвета вне пакета системы, локальные копии компонентов, `!important` на токен-свойствах, PR-ы, меняющие компоненты вне пакета.
- **Version lag** считать по `package.json` + lockfile потребителя против `npm view <pkg> version`; история коммитов не говорит, какую версию реально запускают.
- `component-audit` (см. §3) наоборот — про библиотеку; `design-to-code-check` — про один компонент против спеки.

---

## 2. Figma variable audit

- Шаги: доступ к Figma → коллекции/моды/резолвнутые значения → маппинг коллекций на ярусы токенов → имена → цепочки алиасов → покрытие мод/тем → cross-reference с кодовыми токенами → orphans/дубликаты → DTCG 2025.10 readiness → отчёт → правка in place (только при write-capable MCP).
- Компоненты, существующие в Figma, но не в коде (и наоборот) — отдельный класс находок.
- «Detach rates» доступны только через REST Library Analytics (Enterprise); нет плана — сказать это и не перечислять detach как сигнал.

---

## 3. Компоненты

### 3.1 component-audit (4 измерения)

- **Usage signals:** import-счётчики, npm-загрузки (только как направление, per-package в монорепо недостоверны), Figma detach, вопросы в support-каналах.
- **Complexity distribution:** foundational (Button, Input, Icon) должны быть большинством; compound (Card, Modal) — меньше; feature-компоненты (с логикой и продуктовой спецификой) — самые малочисленные и самые склонные к разрастанию.
- **Duplication:** перекрывающиеся роли (`Toast`/`Snackbar`/`Alert`), варианты, оформленные как отдельные компоненты; пары `Modal`/`Dialog`, `Popover`/`Tooltip` — помечать для дизамбигуации, даже если различие настоящее.
- **Coverage gaps:** паттерны, которые команды строят локально (date picker, data table, drag-and-drop, infinite scroll), и недостающие варианты/состояния.
- Плюс composition dependency graph и AI-readiness (зрелость: Ad-hoc → Managed → Systematic → Measured → Optimised).

### 3.2 component-api-validator (6 осей консистентности)

- Имена пропов: `variant` vs `type` vs `appearance` для одного понятия — главный источник недоверия; библиотека должна изучаться один раз.
- Boolean-паттерны (префиксы), дефолты, **type coverage** (`any`, недокументированные типы), имена обработчиков, composition (`children` vs `as`-prop).
- Извлечение: `react-docgen-typescript`, `vue-component-meta`, `custom-elements-manifest`, Storybook argTypes; сверка с Figma property definitions.
- **Breaking detection:** дифф опубликованных `.d.ts`/`exports` между тегом и HEAD, а не по списку изменений от пользователя. Решение semver — не здесь, а в `version-bump-advisor`.

### 3.3 deprecation-process

- До плана: что, почему, что заменяет, есть ли дата удаления. Нет замены — отдельный шаг: почему кейс больше не обслуживается и что делать пользователям.
- **Usage считать измерением:** `rg` с whole-word (`Button` не ловит `ButtonGroup`), multiline-режим для импортов, разбитых по строкам, по всем корням-потребителям (`apps packages src`), не только `src/`.
- Счёт — **нижняя граница** (динамические импорты, строковые class names, другие репозитории не видны) — писать это в summary. Сначала подтвердить паттерн на файле, о котором известно, что он использует элемент.
- План: таймлайн до удаления в major, миграционный путь, notice в документации.

### 3.4 version-bump-advisor (единственный источник semver-решений)

- **Breaking → major:** удалён prop/компонент/токен/CSS custom property/вариант/опция варианта/`exports`-subpath; переименование API; новый **обязательный** prop; сужение допустимых значений/типов; изменённая сигнатура колбэка; изменённое дефолтное поведение; удалённый CSS-класс или изменённая специфичность; DOM/ARIA-изменение, на которое ловятся тесты/стили (role, `data-testid`, тип элемента); снятая поддержка браузера/peer.
- **Minor:** новый опциональный prop/компонент/токен/вариант/параметр/CSS-переменная, расширение множества значений, добавленный опциональный класс.
- **Patch:** багфикс, документация, внутренний рефактор без изменения API, зависимость, перф без API.
- **Побеждает наибольшая severity** (1 breaking + 5 patch = major). Сомнение — трактовать как breaking и назвать пункт, который надо уточнить.
- Уважать тулинг команды: `.changeset/<name>.md`, иначе `commitlint`/conventional commits (`feat!`), иначе `release-please`/`semantic-release` (там задача — проверить честность классификации коммитов). Не изобретать параллельный формат.
- Ответ: bump (2.4.1 → 3.0.0), состав по типам, CHANGELOG-запись, обоснование.

### 3.5 codemod-generator

- Пять типов: token rename · component prop rename · prop removal · import path update · component replacement. Трансформ — jscodeshift (JS/TS), PostCSS/Sass либо Style Dictionary для токенов.
- **Тесты обязательны:** базовый кейс; no-op (файл без паттерна — `applyTransform` возвращает `''`); крайний случай с динамическим значением; spread-пропы → пометить комментарием, а не ломать.
- Migration runner с порядком шагов; документация: what changed · automated migration · что покрыто кодемодом · что требует рук · verification · rollback.

### 3.6 contribution-workflow / docs-coverage / decision tree / описания

- `contribution-workflow`: заявка → критерии → проверка формы против мощности команды; отказ фиксируется как decision record со статусом **Declined** (какие критерии не выполнены и при каких условиях вернуться).
- `docs-coverage`: лестница из **трёх ступеней — exists / described / guided** (guided = есть usage guidance, а не только Storybook-стори). Компонент считается на **высшей достигнутой** ступени, строки взаимоисключающие и суммируются в инвентарь; «undocumented» — нулевая ступень. Join инвентарей с confidence A/B/C.
- **Staleness:** `git log -1 --format=%cI` для компонента и для дока; флаг при `component_last_change − doc_last_change > staleness_threshold_days` (default **90**). Пустой вывод `git log` — untracked, staleness **unknown**, не «свежий»; мелкий клон и переименования без `--follow` дают ложные даты. Формулировать как риск с обеими датами, не как дефект.
- Orphans: перед вердиктом искать в коде переименованные/реэкспортированные символы — «сирота» часто просто разъехавшийся заголовок.
- `component-decision-tree`: таксономия намерений → деревья решений (узлы с confidence) → disambiguation-узлы → confusable pairs.
- `ai-component-description` — шесть секций: Purpose · Props · Anti-patterns · Composition rules · Accessibility · Usage examples; затем проверка плотности прозы и self-test; запись обратно в Figma при write-MCP.
- `metadata-schema-generator`: base-схема из типов → semantic-слой (поведение, композиция, a11y-контракт) → business-контекст → **prohibited combinations** → валидация.
- `codebase-index`: `component-inventory.yml` + `component-relationships.yml` (рёбра `usedBy`/depends-on) + `query-protocols.md` («что сломается, если изменить X», «нужен ли новый компонент для паттерна»).

### 3.7 accessibility-per-component

- Пять измерений: keyboard navigation · screen reader experience · colour and contrast · focus management · ARIA implementation; плюс component-level критерии (states, target size, error announcement).
- Deep-dive протокол: Combobox/Autocomplete, DatePicker/Calendar, Data table, Modal/Dialog, Tabs — у каждого свой список обязательных паттернов (focus trap/return, roving tabindex, `aria-activedescendant` и т. п.).
- Отчёт ведёт к конкретным образцам исправления и гайду по тестированию скринридером. Runtime-a11y — эта процедура, статическая — `eslint-plugin-jsx-a11y`/`vuejs-accessibility` в `governance-encoder`.

---

## 4. Governance

### 4.1 decision-record

- **Триггеры (любой → писать):** затрагивает >1 команду-потребителя; trade-off, о котором разумные люди спорят; будет цитироваться в ревью вкладов; меняет нейминг/архитектуру токенов/API; деприкейтит или удаляет; кто-то спросил «почему так?» и ответа не было; вопрос встречался больше одного раза.
- **Пропустить, только если всё сразу:** внутренняя реализация одного компонента; легко откатывается без влияния на потребителей; следует уже документированной конвенции без исключений. Сомнение → писать (20 минут против часов повторного обсуждения).
- Искать существующие записи и подстраиваться: `docs/adr/`, `docs/decisions/`, `.adr-dir` (adr-tools), MADR, log4brains; нумерация `NNNN-` последовательная, следующая по порядку; не датовая (две записи в месяц столкнутся). Нет традиции — `docs/decisions/NNNN-<kebab-title>.md` с `0001`.
- Статусы: Proposed / Accepted / **Declined** / Superseded / Deprecated. Запись для решения «в процессе» ценнее, чем кажется — она ловит мышление до утраты.
- Секции: Context (2–4 предложения, факты, без «неизбежности»), Decision drivers (3–5 сил), Options considered (только реально рассматривавшиеся, с причиной отказа), Consequences, Impact assessment (условно).
- **Никогда не выводить рациональное обоснование.** Нет источника — `[unknown — ask X]` с именем, кто знает. Правдоподобная причина без автора хуже видимого пробела.

### 4.2 governance-encoder (правила → исполняемые проверки)

- Инвентаризация правил: `CONTRIBUTING.md`, шаблоны PR/issue, README токенов и компонентов, решения, существующие конфиги (`eslint.config.*`, `.stylelintrc*`, `.dependency-cruiser.*`, `CODEOWNERS`, `commitlint`, Changesets), `package.json` scripts + CI.
- Таблица: **Rule (одно предложение) · Source · Enforced today by · Executable form**. Тогда же — «правила в головах» (source = `team`) и «написано, но никто не хочет проверять».
- Маппинг: `@typescript-eslint/naming-convention` (+`unicorn/filename-case`, `vue/component-definition-name-casing`) · `stylelint-declaration-strict-value` · `declaration-property-value-disallowed-list` по префиксу primitive-токенов · `eslint-plugin-tailwindcss no-arbitrary-value` · `no-restricted-imports` (глубокие импорты, копии) · `dependency-cruiser`/`eslint-plugin-boundaries` (слои) · `jsx-a11y`/`vuejs-accessibility` · `@typescript-eslint/no-deprecated` · `eslint-plugin-jsdoc require-jsdoc` · `CODEOWNERS` · Changesets/commitlint.
- **Что не исполняется — не автоматизируется:** design review, a11y-аудит, decision record → `GOVERNANCE.md` с владельцем и точкой проверки, максимум чекбокс в PR-шаблоне. «Никогда не заявлять, что это автоматизировано».
- Редактировать существующие конфиги, не заменять. Над каждым правилом — трасса `// GOV: <rule> — source: CONTRIBUTING.md#naming`; в JSON — в `GOVERNANCE.md` рядом с id. Реальные имена пакетов/префиксов/путей брать из репозитория, не из примеров шаблона.
- **Калибровка:** прогнать инструменты в report-mode (`npx eslint . --format json`, `stylelint …`, `depcruise src`) и посчитать нарушения. 400 срабатываний на старте → `warn` + список на чистку через `token-compliance`; ноль → проверить на заведомо плохой строке. Первичное внедрение всегда `warn`, повышение до `error` — после калибровки.
- `GOVERNANCE.md`: таблица всех правил (источник, инструмент/id или manual, кто и когда проверяет, маршрут исключений) + список «Proposed, not yet policy» для всего, что источника не имеет. Процесс исключений писать только если он у команды есть — уровни апрува не выдумывать.

### 4.3 cicd-integration

- Matrix решений «автоматизировать или нет»; находки аудитов → проверки пайплайна: token checks (имена, запрещённые значения), component checks (обязательные стори/доки, deprecated-использование), docs checks.
- Генерировать: helper-скрипты (`validate-token-names.js` и др.), конфиг quality gate, документацию; предпосылки — branch protection/rulesets, которые тоже документируются. GitHub Actions / GitLab CI / CircleCI / Bitbucket; адаптация под Style Dictionary, Storybook, Figma MCP, монорепо.

### 4.4 system-health и adoption-report

- `system-health`: 7 измерений (Tokens, Components, Documentation, Adoption, …), статусы **Strong / Functional / Weak / Absent**. Зрелость **выводится из доказательств**, не спрашивается у пользователя: «высшая ступень, критериям которой соответствует evidence», и назвать измерение, которое мешает перейти на следующую. Managed без AI-readiness — норма; Measured без AI-readiness — дыра.
- `adoption-report`: **coverage (supply) ≠ reach (access) ≠ adoption (use)**. Coverage — насколько система покрывает потребности (локальный date picker — gap покрытия, а не провал адопшена). Reach — есть ли пакет/библиотека/онбординг. Adoption — реальное использование.
- Сигналы: прямые (npm, Figma analytics, счётчики импортов, аналитика доков, тикеты) и косвенные (новые компоненты в коммитах, PR-активность, интервью). Зафиксировать, каких нет; вывод силён ровно настолько, насколько сильны сигналы.
- Инженерное измерение: reach (зависимость + импорт), **adoption depth = system instances / total instances по роли** (искать локальные `LocalButton`, `react-scanner`/Omlet если настроены), token adoption (доля токенов против сырых значений).
- Фрейминг по зрелости: Ad-hoc/Managed — важнее направление (рост период к периоду); Systematic — широта; Measured — глубина; Optimised — стабильность без активного продвижения. Одна и та же цифра значит разное на разных ступенях.
- Аудитория: системной команде — по командам, руководству — агрегаты.

### 4.5 change-communication / release-retrospective / backlog-generator

- Классификация → тир коммуникации: **patch** = только release notes; **minor** = notes + краткий анонс; **major (breaking)** = полный пакет (notes, migration guide, прямое уведомление); **system-level** (governance, нейминг, архитектура, тулинг; может без semver) = анонс + context-документ + период Q&A.
- Tailoring matrix (только при данных адопшена): high — информационно, self-service, стандартные каналы; partial — поддерживающе, pairing/office hours, прямое уведомление; low/at-risk — минимально, не заваливать шумом; new — контекстно, проактивно через онбординг-контакт. Без данных — один пакет всем, не угадывать.
- Вопросы брифа: что изменилось, breaking ли, scope, есть ли migration path. Источник — `CHANGELOG.md` и `git log <last tag>..HEAD`, не только рассказ пользователя.
- `backlog-generator`: тип work item → структурированный item → фазы → dependency map → markdown.
- `release-retrospective`, `onboarding`, `pattern-documentation`, `usage-guidelines`, `naming-audit`, `stakeholder-brief`, `system-pitch`, `visual-report`, `schema-validator` — та же схема «вход → процедура → отчёт со severity», с блоками Quality checks и Boundaries.

---

## 5. design-to-code-check (один компонент против спеки)

- Пять измерений: spacing/layout · colour and visual treatment · typography · interactive states · responsive/adaptive.
- **До сравнения** собрать чеклист спецификации; дальше каждое расхождение классифицировать:
  - **Type I — implementation error:** спека ясная, код не совпадает → править код.
  - **Type II — specification gap:** дизайн не определил случай, код сделал разумное допущение → дописать спеку, затем выровнять.
  - **Type III — system inconsistency:** дизайн сам расходится с системой (несистемный цвет, spacing вне шкалы) → проблема в файле дизайна.
  - **Type IV — accepted divergence:** известное намеренное отличие (техническое ограничение), должно быть задокументировано.
- Hand-offs: проп-API → `component-api-validator`; дрейф шестисекционного описания → `ai-component-description`.

---

## 6. Вкус, restrain, feel (oh-my-design)

- `omd-taste` — дашборд выученных предпочтений: 4 группы **applied / pending / snoozed / unknown**; read-only, состояние не создаёт (пустой `.omd/` не создавать). Fold-in gate по умолчанию: **3 записи одной scope в окне 7 дней**, показывать «осталось N до предложения». Маппинг scope → anchor (`color`→foundations, `components.*`→components-states, `typography`→typography-assets, `voice`→content-locales, `motion`→foundations, `visualTheme`→experience). В «не знаю» — не более 1–2 осей.
- `omd-restraint` — бюджет количества и иерархии, не вкус. Измерение: 1440×900 и 390×844, scrollY=0, `prefers-reduced-motion: reduce`, cookie/consent UI исключены.
  - **R1:** площадь элемента №1 ≥ **2×** элемента №2 (M, измерено). **R2:** кусков на первом экране ≤ **5** (copy stack = H1+sub+body, actions = ряд кнопок — объединять). **R3a:** размеров шрифта над сгибом ≤ **4**; R3b: на странице ≤ 6; **R3c:** headline:body ≥ **4** desktop / ≥ 2.5 телефон. **R4a:** заголовок ≤ 2 строк; R4b: лид ≤ 25 слов / 2 строки; **R4c:** ≤ 60 слов на первом экране. **R5:** hero-CTA ≤ 2 (1 основной + 1 тихий). **R6:** цифр ≤ 3, стат-плитка ≤ 1. **R7:** акцентных hue-групп ≤ 1. **R11:** пустая площадь первого экрана ≥ **65%**. R13: длина страницы 6/9 экранов (H).
  - **Грейды происхождения: M (измерено на ≥5 референсах) / C (конвенция/≥2 независимых источника) / H (эвристика)**; грейд задаёт жёсткость: APPLY — M принудительно, H — предложение с пометкой; AUDIT — FAIL, но H помечается как H (и читается как «объясни цифру», а не «исправь»).
  - **Каждое удаление называет, что вырастет на освободившемся месте.** Если не можешь назвать — не резать. **Тонкая страница — тоже провал:** срезали декор, ничего не увеличив, — хуже, чем перегруженная.
  - Верхний приоритет: `DESIGN.md` (бренд-токены, контракт компонентов, voice) и pending-коррекции `preferences.md`. Границы применимости: дашборды/таблицы/формы — где плотность и есть функция, — R2/R4/R8 спрашивают не то; «не резать»: канонические референсные тексты, provenance, JSON-LD, answer-first, `#use`-блоки.
- `omd-feel` — **17 осей, 113 правил**, каждое с грейдом: SPEC (юридически нормативно) · DS (токен системы) · CONV · OP · FOLK; распределение 61/24/19/7/2 → **85/113 можно предъявлять как гейт**. Грейд → сила: SPEC/DS = BLOCK, CONV = WARN, OP/FOLK = FYI. `DESIGN.md` всегда старше правил: это дефолты на случай молчания бренда.
  - Тайминг: обычные UI-переходы ~**200ms** (hover ≤150, popover ~200, overlay ~300), >400ms — «вязко»; длительности квантовать по **50ms** (220/333ms запрещены); **exit ≈ 0.8 × enter**; одна глобальная duration на всё — запрещена (пропорционально пути).
  - Изинг: enter/по действию пользователя — ease-out `cubic-bezier(0,0,0.2,1)`; exit — ease-in; morph уже видимого — ease-in-out; спиннер/прогресс — linear; **enter с ease-in запрещён**. Apple spring `(response 0.55, damping 0.825, bounce 0)`; функциональный UI — bounce < 0.4. Интерактивные состояния — transition/spring (retargetable), one-shot — `@keyframes`.
  - Ритм: 8px база + 4px полушаг; внутренний padding ≤ внешний gap соседей; **концентрические радиусы outer = inner + padding**; шкала UI ~1.25.
  - Тени: 3–5 слоёв, один источник света сверху; тёмная тема набирает глубину светлыми поверхностями, не тенями.
  - Типографика: body lh 1.5, measure 66ch; display tracking −0.02…−0.03em, caps +0.05…0.1em, тело ~0; `tabular-nums` на меняющихся числах; `text-wrap: balance`/`pretty`; `antialiased`.
  - Цвет: текст 4.5:1 (large 3:1), нетекстовые/UI-границы 3:1, focus 3:1 + 2px + ~2px offset; M3 state layers hover 8 / focus 10 / pressed 10 / dragged 16; disabled ~38%.
  - Состояния: у данных — все пять (empty/loading/error/content/skeleton); pressed scale 0.96–0.97 за 150ms ease-out (пол 0.95).
  - Цели: 44pt iOS/WCAG AAA · 48dp Material · 24px WCAG AA минимум; между соседними ≥ 8pt. Курсор: pointer / not-allowed / grab→grabbing / text.
- `omd-slop-audit` — три оси: **SLOP** (≥2 дефолтных паттерна без продуктового основания на одном экране, ломающие иерархию/доверие), **QUALITY** (контраст, overflow, focus, порядок заголовков, target size, перф — не называть «AI-ощущением»), **FYI** (вкус; запрещено повышать до дефекта). Приоритет: намерение пользователя > DESIGN.md > реальная IA продукта > a11y/платформа > slop-таксономия.
  - 10 линз: Hierarchy · Containers (каждая карта = entity/action/selection/layer?) · Typography · Color and depth · Evidence · Density · States · Responsive composition (не «уменьшенный desktop») · Motion · Interaction contract (label/appearance/state/result — одно обещание).
  - Процедура: Design read (2–4 предложения) → статическая проверка (селекторы, токены, повторы, `line ref`) → реальный route на desktop и mobile → контекстная оценка (частота повтора, соседние паттерны, основание в DESIGN.md) → **минимальное предписание: 1–3 правки, ломающие крупнейший кластер**, не «новая тема» → ре-верификация на том же route/viewport/действии.
  - Finding: severity + axis + rule id + `file:line` + экранное основание + контекст + **проверка исключения** («DESIGN.md не требует card-heavy dashboard») + исправление + как проверять.
- `omd-designer-review` — advisory, только отчёт: 8 категорий. Color budget: >2 насыщенных бренд-элементов на viewport → WARN, >4 → BLOCK; hex вне DESIGN.md → WARN; серый заменён насыщенным без причины → WARN. Radius вне шкалы → WARN, смешение в одном компоненте → FYI. Отсутствие focus → **BLOCK**; hit area < 44×44 → BLOCK; горизонтальный скролл → BLOCK; текст < 14px → WARN. Spacing вне токенов → WARN.
  - **Контраст не на глаз:** `omd check contrast <page.html>` (считает номинал против реального фона, без усреднения по антиалиасным краям). body < 4.5 → BLOCK; large (<3) и обязательные UI-границы/иконки < 3 → BLOCK; focus-ring < 3 → BLOCK (мерить по максимально насыщенной точке, не по halo). Текст на фото/видео без скрима — WARN даже при проходе по числу. Инструмент не запустился — WARN, **не «прошло»**.
  - Overlay occlusion на первом пейнте: cookie-баннер/шит/модалка/стики-промо закрывает H1, hero-субъект или главный CTA → BLOCK (смотреть 390px); обрезка hero-субъекта на мобиле → BLOCK.
  - Severity: BLOCK (a11y или hard rule, публиковать нельзя) / WARN (best practice) / FYI. Отчёт в `.reviews/designer-review-round-<N>.md` с evidence и fix suggestion на каждый пункт.
- `omd-final-qa` — read-only критик перед сдачей: **8 пунктов, бинарно PASS/FAIL, серой зоны нет**; любой FAIL → REVISION (раунд 1) или BLOCK (раунд 2). Пункты: 1) brand consistency (дифф всех токенов против DESIGN.md, 0 прямых hex/font/spacing) 2) типографическая иерархия (один h1, h2 ≥ 2, h3 только под h2, без пропуска уровней, ровный body weight) 3) voice register (объявленный preset, запрещённые окончания, средняя длина предложения) 4) изображения (alt ≠ caption: alt — описание, caption — контекст; файлы существуют) 5) cross-locale parity (N H2 / N figure совпадают, `source_revision`) 6) a11y (AA, focus задан, семантика button/nav/main, `lang`) 7) performance (одиночное изображение > 500KB = FAIL, lang у code-блоков, `font-display: swap`) 8) ссылки (200, индикатор внешних, единообразие relative).
  - **Anti-rubber-stamp:** «looks good», «в целом OK» — hard-banned, self-reject. Каждый PASS — одна строка evidence; каждый FAIL — `line ref` + дословная цитата + направление фикса. DESIGN.md перечитывается заново, в шапке `design_md_read_at` ISO-таймстемп.
  - **2-раундовый hard cap**, третий раунд запрещён; при принудительном пропуске — `known-issues` во frontmatter.

---

## 7. Моушн-стек (genjutsu)

- **Timing:** микро (toggle/hover/focus) 100–150ms · UI-переход (modal/drawer/tab) 200–300ms · page/route 300–500ms · scroll-driven/3D — без длительности (progress-based).
- **Frequency rule:** чем чаще проигрывается, тем короче и тише. Hover кнопки (1000×/день) = 100ms opacity; онбординг-ревил (1×) = 600ms+ полная хореография.
- **Easing:** enter — ease-out/spring, exit — ease-in, смена состояния — ease-in-out, scroll-synced — linear/none, bouncy — underdamped spring, snappy UI — `cubic-bezier(0.2, 0, 0, 1)`. **Exit всегда сдержаннее enter** (enter 300ms ease-out полной хореографией; exit 200ms ease-in, только opacity).
- **Reduced motion обязателен** на всех платформах: `@media (prefers-reduced-motion: reduce)`, `matchMedia`, `@Environment(\.accessibilityReduceMotion)`, `UIAccessibility.isReduceMotionEnabled`.
- **Выбор инструмента:** Framer Motion — React-интеракции (модалки, тосты, reorder, shared layout); GSAP — сложные таймлайны, кинематографичный scroll, SplitText, MorphSVG/DrawSVG; CSS — hover/простые тоглы и всё, что выражается `@keyframes` + одной `animation-timeline`; `<3` анимаций на странице → CSS.
- `framer-motion`: `motion` и `framer-motion` — один пакет одной версии (v14); читать `package.json` и не мигрировать без просьбы. `AnimatePresence`: обязательный `key`, mode `wait` / `sync` / `popLayout`, `onExitComplete`; `layoutId` для shared layout.
- `gsap`: с 3.13 весь набор плагинов (SplitText, MorphSVG, ScrollSmoother, Inertia…) в публичном пакете; `registerPlugin` на верхнем уровне; в React — `useGSAP({ scope })` вместо `useEffect` + ручной cleanup; `timeline({ defaults })` + позиции `"<0.1"`.
- `threejs-r3f`: `three` r187 · R3F 9 — **только React 19** (React 18 → R3F 8 + drei 9); `WebGLRenderer` — дефолт, `WebGPURenderer` + TSL — opt-in через async `gl`. Обязательный `<Suspense>` для лоадеров, `dpr={[1,2]}`, родитель Canvas минимален (рендеры уходят в сцену), в `useFrame` никогда не `setState`.
- `webgl-surface` (шейдер поверх реального DOM-элемента, без 3D-библиотеки):
  - DOM остаётся (layout, alt, селекция); canvas `aria-hidden` и никогда не единственная копия контента. Скрывать картинку только после первого нарисованного кадра; показывать снова в покое, при `webglcontextlost` и при отсутствии контекста.
  - **В покое не рисовать:** последний кадр равен изображению (бокс, радиус, `object-fit`) — без прыжка. Один `requestAnimationFrame` на страницу, спит вне экрана (`IntersectionObserver`) и в скрытой вкладке.
  - До ~4 поверхностей — один canvas в каждом фрейме (скроллится с DOM, включая iOS); дальше — общий canvas. DPR ≤ 1.75, на телефоне ≤ 1.5. Демпфирование по времени: `cur += (to - cur) * (1 - Math.exp(-rate * dt))`, rate 5…12 (`* 0.1` на 120Hz идёт вдвое быстрее).
  - В шейдере CSS-пиксели, начало координат — левый верх (радиус 18 = 18 в стилях). Reduced motion — поверхности нет. Кросс-доменное изображение требует CORS.
  - Hover — на `pointermove`, не на `pointerenter`; тестировать по покоящемуся боксу; только `@media (hover: hover)`.
  - **Removal test:** заменить шейдер 200ms-фейдом; если тезис держится — отдавать фейд.
- `css-native`: scroll-driven — только в `@supports (animation-timeline: scroll())` с видимым по умолчанию контентом; вход/выход из `display: none` — `@starting-style` + `transition-behavior: allow-discrete`; anchor positioning; View Transitions; stagger без известного количества — `animation-delay: calc(sibling-index() * 60ms)`.
- `omd-shader-hero`: два **плоских** цвета (база + один бренд-цвет), ordered dither (Bayer) — не mesh-градиент (он «самый generic» и мешает комплементарные hue в грязь). Копия на жёстком knockout базовым цветом → 4.5:1 по построению; токены только из DESIGN.md (нет цвета → скрипт выходит с кодом 3 и стоп, «nice»-цвета не подбирать); CSS-halftone фоллбэк; reduced motion; ~7 KiB gzip.
- `omd-cjk-type-shader`: заголовок остаётся настоящим DOM-текстом (читаемым и выделяемым), WebGL2-слой **над** ним добавляет поведение чернил (wet→dry, pooling, kasure, nijimi, бумага) или на тёмном фоне автоматически переключается на 금니/감지. Только display ≥ 40px, 1–2 заголовка на страницу, один проход при входе во вьюпорт (потом цикл стоп), перетрейс на переносах/ресайзе; не для body/кнопок/латиницы.
- `tells` (genjutsu): tell — дефолт, который тезис не заказывал. Четыре семейства: invented information (данные не из проекта и не из брифа, вписанного в тезис) · decorative filler · reflex convergence (layout/type/palette из привычки модели) · hollow copy («истинно для этого проекта и никакого другого»). Авторитет — только валидированный тезис; mood-слово («editorial», «agency», «premium») ничего не разрешает; явный запрос брифа должен сначала попасть в `Allowed patterns:` тезиса. Запись: Marker · почему tell · один вопрос обратно к тезису (не замена). Один элемент, проваливший два теста, — репортится один раз.

---

## 8. Sumi и прочие практики

- `reference-intelligence`: **Scout → Capture → Board → Compare** — 8–12 кандидатов из Awwwards/Mobbin/MotionSites, скриншот живого сайта и измерение ДНК (type, color, spacing, grid, radius, motion stack) в `.sumi/refs/<slug>/`, синтез `board.md`/`board.json`, оценка сборки против борда. Non-negotiable: **референс — это URL, полученный в этой сессии** (или кэш под `.sumi/refs/`), а не «победитель Awwwards по памяти». Роутинг: маркетинг/лендинг → Awwwards; app-экраны/флоу → Mobbin; моушн → Awwwards-теги + MotionSites.
- `design-memory`: `.sumi/style.json` — канонический конверт (`$sumi`, `meta` с `updatedBy`, `project` (framework/styling/ts), `tokens` с DTCG `$schema`); один конверт на всех писателей, ключи не изобретать; у каждого поддерева один владелец-команда; read order и merge rules заданы контрактом.
- `design-critique-case-studies`: Liz Lerman **Critical Response Process**, шаги строго по порядку — 1) Statements of Meaning (конкретно, что работает и почему; «looks nice» не считается) 2) Artist's Questions 3) Neutral Questions (без встроенного мнения) 4) Opinion Time **только с разрешения** и с обоснованием. Async-комментарии тегировать `[Question]` / `[Concern]` / `[Suggestion]` / `[Praise]`. Self-critique перед показом: empty/loading/error, иерархия за 3 секунды, сильнейший аффорданс у главного действия, язык пользователя, WCAG AA.
- `shadow-elevation-density`: один источник света (top-center, чуть левее в LTR); **layer, don't darken** (2–3 тени: контактная + ambient); **никогда чистый чёрный** — `oklch(0 0 0 / a)` или оттенок в hue поверхности; шкала `--shadow-0…4` (выше — больше y-offset/blur, ниже alpha); плотность — выбрать один из трёх режимов (compact/comfortable/spacious) и держать (смешение читается как незавершённость).
- `performance-states-patterns`: спектр состояний `EMPTY → LOADING → SKELETON → PARTIAL → COMPLETE → ERROR → OFFLINE`; три опоры воспринимаемой скорости — немедленная реакция ≤ 100ms, визуальная непрерывность, прогрессивное раскрытие. Скелетон даёт структуру до данных; частичные данные не должны выглядеть полными.
- `design-systems-architecture` / `design-token-presets`: 3-ярусная DTCG-архитектура (primitive → semantic → component), принципы «systematic over stylistic», «tokens — фундамент», «composition over inheritance», «документируй why», «adopt, then adapt»; пресеты: color 80–120, typography 20–30, spacing 16–20, radius 6–8, shadow 5–6, motion 8–10 токенов.
- `orchestration` (genjutsu/bunshin): веер субагентов — у каждого клона свой brief (он стартует с нуля и не знает тезиса), **непересекающиеся владения файлами** (один владелец на файл), изолированные сборки, общие change-requests вместо правок чужого, review-линзы по одной на линзу, план фиксов, вердикт, **cold eyes** (свежий ревьюер), **stop rule**. Без workflow- или subagent-инструмента клонов нет — «не играть десять клонов в одном контексте»: это одна длинная сессия, ревьюящая саму себя.
- `design-audit` (скрипт): `python3 audit.py . [--json] [--only <id>] [--group tells|hygiene]`; группа `tells` — 18 проверок (numbered eyebrow, weather strip, три равные карты, em dash и др.), читает отображаемый текст (между тегами, `alt`, `title`, `aria-label`, `placeholder`), а не имена классов; всегда `nice-to-have` и никогда не считается проблемой скриптом — тезис скрипт не читает, confrontation делает человек. Инвентарь цветов/радиусов/шрифтов рядом с duration/easing — по 5 `file:line` на значение, без вердикта; **контраст в скрипт не входит** — считать самому из выведенных токенов.

---

## 9. Чеклист внедрения (порядок, который даёт исходники)

1. `codebase-index` → инвентарь и рёбра (без него аудиты слепы).
2. `token-audit` → `token-compliance` → `theme-audit` → `figma-variable-audit` (архитектура раньше потребления).
3. `component-audit` → `component-api-validator` → `docs-coverage` → `design-to-code-check` → `accessibility-per-component`.
4. `design-system`-решения: `decision-record` → `governance-encoder` → `cicd-integration` → `system-health`.
5. Коммуникация: `version-bump-advisor` (классификация) → `change-communication` (тир) → `codemod-generator` (миграция) → `deprecation-process` (вывод из оборота) → `adoption-report` (что дошло).
