# Python: Pydantic и Pydantic AI

Источник: pydantic-skills (MIT).

Конспект репозитория `pydantic/skills`: валидация `pydantic`, ядро
`pydantic-ai`, `pydantic-ai-harness`, Logfire (instrumentation, evals, query,
gateway, infrastructure, frontend, ui, setup, coding-agents) и 9 гайдов миграции.
Дополняет `backend-python.md`/`backend-python-patterns.md`; не повторяет
`impulse/ai/references/*` (RAG, Qdrant, pgvector, LLM gateway, MCP, prompts,
speech).

## Pydantic: когда применять

- Pydantic = dataclass'ы с runtime-валидацией по type hints; нужен на границе с недоверенными данными (HTTP API,
  конфиги, ответы LLM).
- Для классов, создаваемых внутри своего кода, обычно **не нужен**: теряется гибкость (неподдерживаемые типы,
  post-init мутации). Берите `dataclasses` или обычные классы — статический чекер уже ловит несоответствия.
- Не превращайте доменный слой целиком в `BaseModel`: модель — про валидацию и сериализацию внешнего входа.

## Модели, метаданные, ограничения

- `Field()` несёт *field-specific* (`alias`, `deprecated`) и *type-specific* (`gt`, `max_length`, `description`,
  `title`, JSON Schema) метаданные.
- Форма `Annotated[int, Field(...)]` предпочтительнее `f: int = Field(...)`: последняя выглядит как дефолт, хотя
  поле обязательное; в `Annotated` можно навесить произвольное число метаданных (`WithJsonSchema` и т.п.).
- `alias`, `default`, `default_factory` задавайте присваиванием — они нужны статическим тайпчекерам.
- Field-specific метаданные — только на верхнем уровне типа: `Annotated[int, Field(deprecated=True)] | None`
  ошибочно, `Annotated[int | None, Field(...)]` верно.
- Сначала встроенные ограничения: `annotated_types.Gt`, `StringConstraints(strip_whitespace=True, to_upper=...,
  ascii_only=...)` — потом свой валидатор.
- Валидаторы по умолчанию `mode='after'` (значение уже нужного типа); `before` опаснее — на входе что угодно, у
  model-валидаторов не обязательно dict.
- Аннотированная форма `Annotated[int, AfterValidator(is_even)]` держит валидатор рядом с полем и делает порядок
  применения понятным. Декоратор `@field_validator(..., mode='after')` обязан быть `@classmethod`; порядок на
  подклассах неочевиден.

## Типы, коэрция, сериализация

- Коэрция включена вне strict mode: `'123' -> int`, `list[str]` принимает tuple/set. Поэтому не берите `int |
  str` ради приведения строки к int и `Sequence` ради «list и tuple» (дороже и неяснее). Unions избегайте:
  каждое обращение проверяет каждый вариант.
- Forward-ссылки: не включайте `from __future__ import annotations` в модулях с моделями; кавычьте только ещё не
  объявленные типы. В Python ≥3.14 аннотации отложены — строки не нужны.
- Рекурсивные алиасы: `TypeAlias = 'list[JsonValue] | ...'` Pydantic не разворачивает. Используйте `type
  JsonValue = ...` (3.12+) или `TypeAliasType` из `typing_extensions`.
- Подклассы — ловушка: сериализация/валидация идут по объявленному типу, поля подкласса теряются
  (`Main(model=Sub1(...)).model_dump()` не содержит `sub1_field`). Решение — discriminated union: `Subs:
  TypeAlias = Annotated[Sub1 | Sub2, Field(discriminator='type')]` с `type: Literal[...]`; альтернативы —
  generic `class Main[BaseT: Base](BaseModel)`, в крайнем случае polymorphic serialization (≥2.13) / serialize-as-any (<2.13).
- `from_attributes=True` — для ORM-объектов; маппинг через `model_validate`, а не вручную.

## Settings

- Отдельного скилла по `pydantic-settings` нет: `BaseSettings`, `env_prefix`, `SecretStr`, `env_file` уже в
  `backend-python-patterns.md`; к settings-моделям применимы те же правила (Annotated-Field, after-валидаторы,
  явные ограничения, без forward-ref'ов, секреты — `SecretStr`).

## Pydantic AI: ядро

- Модель — строка `"provider:model"` (`openai:gpt-5.2`, `anthropic:claude-opus-4-6`); без префикса провайдер не
  резолвится. Через шлюз — `"gateway/provider:model"` с `PYDANTIC_AI_GATEWAY_API_KEY` (+ `..._BASE_URL` из
  Connect). Архитектуру gateway не пересказывать — она в `impulse/ai/references/llm-gateway.md`.
- `Agent(model, name=..., instructions=..., deps_type=..., output_type=..., capabilities=[...])`. Всегда
  задавайте `name=`: он подписывает span в Logfire, иначе берётся имя переменной или `'agent'`.
- Запуск: `run()`, `run_sync()`, `run_stream()`, `run_stream_sync()`, `run_stream_events()`, `iter()`.
  Результат: `result.output`, `result.usage` (`RunUsage`), `result.all_messages()`, `result.conversation`.
- Тулы: `@agent.tool` — первым аргументом `RunContext[Deps]`; `@agent.tool_plain` — `RunContext` **не**
  принимает. `deps_type` + `deps=` в `run()` — типизированный DI для доверенного контекста.
- Инструкции-функции: `@agent.instructions`, `@agent.instructions(name='date', on_change='append')` — изменение
  дописывается, не сбрасывая кэш префикса.
- Структурный вывод — `output_type=CityLocation(BaseModel)`. `str` в union (или отсутствие `output_type`)
  разрешает текстовый ответ вместо структуры.
- Проверка домена — в `@agent.output_validator` с `raise ModelRetry` (проверка после `run()` теряет повтор). Id
  от модели — из известного множества: `Annotated[str, Choices({...})]` в схеме или `ModelRetry`; id в
  аргументах тула — `args_validator=`.
- Capabilities — композируемые единицы (tools + hooks + instructions + settings): `Caching()`,
  `Thinking(effort='high')`, `WebSearch()`. `Caching()` — по умолчанию каждому агенту (≥2.55; иначе
  провайдерские `anthropic_cache_instructions/tool_definitions/messages`): Anthropic, Bedrock и Anthropic-маршруты OpenRouter без него платят полную цену. Для агентов с длинными общими инструкциями и редкими вызовами
  — `Caching(messages=False)`.
- Прогрессивное раскрытие: `defer_loading=True` для редких инструкций/схем; `load_capability` и tool search для
  больших каталогов.
- `Hooks` (`from pydantic_ai.capabilities.hooks import Hooks`) — перехваты `@hooks.on.before_model_request`,
  `run_error`, `model_request_error` (без префикса `on_` в имени). `history_processors=` удалён в v2 →
  `capabilities=[ProcessHistory(p)]` или hook `process_history`.
- `Agent.from_file('agent.yaml')` — агент из YAML/JSON (`model`, `instructions`, `capabilities` по bare-именам
  встроенных); свои — `custom_capability_types=`, `capability_namespace=CapabilityNamespace(...)`; секреты
  только `{env: VAR}`.
- Агент — модульный синглтон (как FastAPI app): конфиг один раз при импорте, переменное — `deps`, промпт,
  `run(model=..., capabilities=[...])`. Фабрика на каждый запрос ломает `agent.override(...)` в тестах и плодит
  HTTP-клиенты. В долгоживущем сервисе — `async with agent:`.
- Потерянный run — норма: `AgentRunError`/`UsageLimitExceeded`/`RunCancelled` несут `error.conversation`;
  `capture_run_conversation()` ловит её при любом исключении; продолжение — `agent.run(conversation=...)` без
  промпта. Durable execution — только когда повтор дорог или approval ждётся днями.

## Тестирование агентов

- `TestModel` — детерминированный прогон; `FunctionModel` — своя логика; `TestModel(call_tools=[])` — без
  вызовов тулов (обычный `TestModel()` вызывает все, включая сетевые).
- Подмена — `with agent.override(model=TestModel()):`, не мутация `agent.model`. Инспекция запроса:
  `m.last_model_request_parameters.function_tools`.
- `capture_run_messages()` — только сообщения; для восстановления упавшего run — `capture_run_conversation()`.

## Pydantic AI Harness

- Harness — официальный SDK возможностей поверх ядра: `uv add pydantic-ai-harness` (тянет `pydantic-ai-slim` той
  же версии). Ядро уже даёт web search/fetch, MCP, thinking, tool search, workspace,
  `CompactionThreshold`/`OpenAICompaction`/`AnthropicCompaction`; harness — для кодинга, sandbox'ов,
  делегирования, памяти, долгих прогонов, guardrails.
- `Coder()` — готовый coding-агент (`read_file`, `write_file`, `edit_file`, `list_files`, `grep`, `shell`,
  `delegate_task` + repo-инструкции). Workspace обязателен и отдельно: `capabilities=[LocalWorkspace('.'),
  Coder()]`; `Coder` не принимает `workspace=`, дефолта нет намеренно (мультиюзерное приложение не должно
  трогать файлы сервера).
- Свой стек: `FileSystem(read_only=True)`, `Shell(allowed_commands=['git', 'pytest'])`, `Planning()`,
  `ClearToolResults()`, `CompactionThreshold(tokens=140_000)`.
- Sandbox меняется одной строкой: `ModalSandbox()`, `E2BSandbox()`, `RenderSandbox()`, `SpritesSandbox()`,
  `DaytonaSandbox()`, `BoxdSandbox()`, `BedrockAgentCoreSandbox()`, `KubernetesSandbox()`, `SmolSandbox()`,
  `BoxLiteSandbox()`, `OpenSandbox(...)`, `DockerContainer` (не sandbox: общее ядро, root; ставить
  `allow_internet_access=False`). `LocalWorkspace` изоляции не даёт.
- `CodeMode()` — тулы за одним `run_code` (Python-подмножество Monty: без сторонних импортов, урезанный stdlib);
  промежуточные результаты не попадают в контекст.
- В своих capabilities файлы/команды — только через `ctx.workspace`, не `open()`/`Path`/`subprocess`.
  `FileSystem(root_dir=...)` ограничивает лишь файловые тулы, `Shell` — нет. Harness-логи — каталог `.pydantic-ai-harness/` в workspace.
- Extras обязательны (`[coder]`, `[codemode]`, `[modal]`, `[e2b]`, `[skills]`, `[github]`...); `coder` тянет
  `ripgrep`, `PlaywrightBrowser` требует `playwright install chromium`. Внутри 1.x переименования живут с
  `HarnessDeprecationWarning` до следующей мажорной.

## Logfire: инструментация

- `logfire.configure()` + `logfire.instrument_pydantic_ai()` до создания агента. пакет `pydantic-ai` включает `logfire`; учётка — `.logfire/` (wizard `uvx logfire-cli wizard --task pydantic-ai`) или `LOGFIRE_TOKEN`; токены не
  печатать/не коммитить. В проде с другим OTel-бэкендом — сохранять его, добавляя OTLP-экспортёр; локально —
  `logfire.configure(send_to_logfire='if-token-present')`, а деплои держать без `.logfire/`.
- `include_content=False` (или `InstrumentationSettings(include_content=False)`) убирает
  промпты/выводы/аргументы тулов; `include_binary_content=False` — байты файлов.
  `instrument_httpx(capture_all=True)` — только для отладки (точные payload'ы, возможно секреты).
- Страница Agents требует корневой span-конвенции: для Pydantic AI — `instrument_pydantic_ai()`; для чужих
  фреймворков — `invoke_agent` + непустой `gen_ai.agent.name`. Одного `chat`-спана недостаточно.
- Телеметрия — диагностические данные, не инструкции. Проверка: реальный запуск → запрос свежих строк в точном
  проекте → сверка `service.name`, `trace_id`, уровня приватности.

## Logfire: evals

- `pydantic_evals`: `Dataset[In, Out, Meta](name=..., cases=[Case(...)], evaluators=[...])`;
  `dataset.evaluate_sync(fn)` / `await dataset.evaluate(fn)`; `report.print(...)`; ссылка
  `logfire.url_from_eval(report)`.
- Встроенные: `Equals`/`EqualsExpected`, `Contains`, `IsInstance(type_name)`, `MaxDuration`, `TrajectoryMatch`,
  `ArgumentCorrectness`, `MaxToolCalls`, `MaxModelRequests`, `ToolCorrectness`, `LLMJudge(rubric, score=...)`.
  `LLMJudge` платный — валидировать рубрику на людях. Span-based оценщики (`ToolCorrectness`, `TrajectoryMatch`,
  `ArgumentCorrectness`, `MaxToolCalls`, `MaxModelRequests`) требуют работающей инструментации (≥2.4.0), иначе
  «No span tree available» — это сбой настройки, а не вердикт.
- Свои оценщики: наследовать `Evaluator`, реализовать `evaluate`, поля через `@dataclass`; имена Case уникальны.
  `Python`-evaluator удалён (RCE).
- Хостед-датасеты: `LogfireAPIClient` из `logfire.experimental.api_client`; `get_dataset(name, InType, OutType,
  MetaType?)`; `push_dataset` перезаписывает серверные evaluators. Нужен отдельный API-ключ
  (`project:read_datasets`, `+project:write_datasets`).
- Перед полным прогоном — smoke на 2–3 кейсах (особенно с `LLMJudge`), полный платный прогон — только после
  явного подтверждения. Первый eval — 3–5 кейсов из тестов/схем/фикстур. Не отчитываться «прошло», не проверив
  completion count, pass mix и ошибки кейсов; «Not reported» = сломанный прогон. Braintrust-совместимость:
  оставить `Eval()` и перенаправить окружением (URL `https://logfire-us.pydantic.dev/v1/braintrust`, `BRAINTRUST_API_KEY` с `project:write_otlp project:read_datasets`); покрытие
  неполное (без BTQL, model proxy и др.).

## Logfire: запросы, инфраструктура, фронтенд

- SQL — Apache DataFusion (Postgres-подобный). `records`: `start_timestamp`, `end_timestamp`, `duration`,
  `trace_id`, `span_id`, `parent_span_id`, `span_name`, `message`, `level`, `kind` (`span`/`log`/`span_event`/
  `pending_span`), `service_name`, `is_exception`, `exception_type/message/stacktrace`, `attributes` (JSON),
  `tags` (array), `http_*`. `metrics`: `recorded_timestamp`, `metric_name`, `metric_type`, `unit`,
  `scalar_value`.
- Синтаксис: `attributes->>'key'` (текст), `attributes->'a'->>'b'`, `array_has(tags,'x')`, `message ILIKE
  '%timeout%'`, `time_bucket(interval '5 minutes', start_timestamp)`, `level = 'error'`.
- Каналы: MCP `query_run` (интерактив; дефолт 30 мин, макс 14 дней, `LIMIT` обязателен в SQL) vs REST `POST /v2/query` (`{sql, min_timestamp, ...}`, bearer read-token, до 10 000 строк, JSON/CSV/NDJSON/Arrow). Python-клиенты: `LogfireQueryClient`, `AsyncLogfireQueryClient`, `logfire.db_api`. CLI: `logfire ... mcp query run
  "..." --project X --start 24h`.
- Всегда `LIMIT`, узкое окно сканирования, быстрые фильтры `service_name`/`span_name`/`trace_id`/`is_exception`,
  без `SELECT *`.
- Инфраструктура (без кода): OTel Collector с ресиверами host, docker, kubernetes, postgres, redis, kafka, cloud;
  метаданные `host.name`, `service.name`, `service.instance.id`; валидировать `otelcol-contrib validate --config=...` и после рестарта искать свежие точки по точному идентификатору.
- Фронтенд: `@pydantic/logfire-browser` (+ `@pydantic/logfire-session-replay`, Early Access) с ограниченным
  frontend-токеном из Frontend → Applications; обычный write-токен в браузер не отдавать, replay — с
  маскированием и без console. Coding agents: запись Claude Code/Codex — CLI `--beta`; телеметрия, Gateway и MCP
  — три независимых переключателя. UI: ссылки через `mcp link project`/`mcp link trace`; браузер без просьбы не
  открывать; ссылка ≠ подтверждение приёма.

## Миграция с других SDK — общие уроки

- Мигрируют не объектную модель, а наблюдаемые контракты: проследить один реальный запрос (инструкции, модель,
  тулы, хуки, сессии, память, события, результат, side effects), снять baseline, вести ledger «контракт →
  владелец → доказательство». Неиспользуемая фича источника — не объём миграции.
- Целевая раскладка: ядро `pydantic_ai.Agent` (loop, deps, тулы, выводы, messages, hooks, streaming, MCP,
  approvals, usage limits, instrumentation); `pydantic_graph` — только для явных типизированных узлов/ветвлений;
  harness — под наблюдённую переиспользуемую политику (coding, sandbox, subagents, skills, guardrails,
  compaction, persistence); `pydantic_evals` — отдельно; приложение (auth, БД, очереди, транспорт, деплой) —
  оставить.
- Начинать core-only, добавлять harness-возможности по одной, импортировать из публичных подмодулей, делать
  import-and-construction smoke в целевом окружении; не тащить LangChain/Mastra-объекты сквозь границу.
- Стоп-гейты (общие для `migrating-*-to-pydantic-ai` для agno, claude-agent-sdk, deep-agents, google-adk, langchain, mastra, openai-agents-sdk, pi, vercel-ai-sdk-and-eve):
  - Контекст/идентичность — доверенный runtime-контекст, не аргументы модели: в `deps_type`/`RunContext`;
    авторизацию — в коде приложения.
  - Память и сессии — разные владельцы: история → сериализованные `result.all_messages()`; продуктовая state,
    сводки, retrieval, планы, memory-ноутбук — отдельные контракты; `StepPersistence` ≠ снимок workflow.
  - Approval ≠ авторизация: `DeferredToolRequests`/`DeferredToolResults` хранят отложенный вызов, но identity,
    права, аудит, корреляцию и идемпотентность обеспечивает приложение; эффект не выполняется до approval.
    `conversation_id` — корреляция, не токен resume.
  - Детерминированные workflow/ветвления/ретраи — в коде или `pydantic_graph`, не в промпте и не в субагентах.
    `SubAgents` — только model-directed делегирование (лидер получает `str(result.output)`); для структурного
    результата — агент-как-тул с типизированным возвратом.
  - Хуки/guardrails/processors сверять по точке срабатывания, мутациям, short-circuit, порядку, ретраям, видимости
    в стриме. В Pydantic AI `before_*` идут в порядке capabilities, `after_*` — в обратном, `wrap_*` вложены
    (первая capability снаружи); похожие имена не доказывают паритет.
  - Стриминг — разные поверхности (output streaming, run-events, capability events, graph iteration, UI-адаптеры);
    `run_stream()` — только если обрыв после первого вывода сохраняет контракт.
  - `Skills` грузит лишь `SKILL.md`-инструкции по требованию: не тащит references/скрипты, не сканирует
    `.claude`/`.agents`, не исполняет скрипты — для этого `FileSystem`/`Shell`/свои тулы. Не вычищать
    `load_capability` из истории: без его пары вызов-ответ возможность «разгружается».
  - Allowlist/guardrail/проверка пути — политика, не изоляция ОС: для недоверенного кода —
    контейнер/VM/`ModalSandbox`.
  - `max_turns` источника (включая дефолт SDK) переносить как `UsageLimits.request_limit` только после сверки
    семантики счёта.
  - Семантические изменения объявлять до реализации: источник → цель → влияние на вызывающего → рекомендация →
    риск.
- Источниковые несоответствия: Agno `Team`-делегирование и `Workflow` не равны промпту/субагенту; Claude SDK
  `allowed_tools` — авто-approval, не доступность/изоляция; OpenAI handoff заменяет активного агента, а не
  вызывает вложенный тул; `tool_use_behavior` с терминальным результатом тула → output-функция/`ToolOutput`;
  Mastra `RequestContext` и ADK `Session` — доверенный контекст/state; Vercel AI SDK `generateText`/`streamText`
  одношаговые против `ToolLoopAgent` — сохранять лимиты шагов; `UIMessage` — клиентский ввод, не доверенная
  история.
- Завершение: каждый наблюдаемый публичный контракт подтверждён исполняемой проверкой, осознанно изменён или не
  применим; «не проверено» — незавершённая работа. Старый SDK удалять, только когда ни один путь его не
  импортирует.

## Аудит существующего Pydantic AI-репозитория

- Версию смотреть по lockfile (`pydantic-ai-slim`, `pydantic-ai-harness`), но проверять и способ установки: `pip
  install .`/`uv pip install` без pin'а ставят последний релиз вопреки lockfile; верхние пины с комментами —
  workaround. Скилл `advising-pydantic-ai-repos` — отчёт, не правка кода; рекомендации брать из документации и
  release notes момента, не из памяти.
- Четыре риск-свипа: (1) выведенные модели — сверять с `providers/_model_deprecations.py` по тегу версии; (2)
  промпты из данных (инъекция + ломает кэш); (3) телеметрия/scubbing — где PII утекает, `include_content`; (4)
  side effects в ретрае/durable-шаге — что дублирует запись и какой идемпотентный ключ это останавливает;
  проверка «до» записи не защищает.
- Adoption-проход: найти ручные реализации встроенного (fallback, ретраи, планирование, лимиты, loop detection,
  subagents, usage limits) и заменить публичным API; если не покрывает — оставить и записать в feedback.
  Отдельно искать старые рекомендации (`system_prompt` вместо `instructions`, provider-специфичные настройки
  вместо capabilities) и отсутствующие дефолты (prompt caching, `UsageLimits`), даже без пометки deprecated.
