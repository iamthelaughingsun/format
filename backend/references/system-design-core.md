# System design: метод, требования, оценки, масштаб, консистентность

Источник: proyecto26/system-design-skills (system-design, requirements-scoping,
back-of-the-envelope, scaling-evolution, consistency-coordination, data-storage,
caching, sharded-counters, sequencer, task-scheduling).

## Метод (цикл рассуждения)

Не заучивать архитектуры, а понимать силы: архитектура — гипотеза, которая
держится до смены ограничения. Цикл вслух:

1. **Clarify** — функциональные требования, нефункциональные ограничения, явное
   out-of-scope. 3–5 острых вопросов; остальное — записанные допущения.
2. **Estimate** — QPS, storage, bandwidth, read:write ratio по back-of-the-envelope.
3. **High-level design** — боксы/стрелки + API. Получить buy-in до глубины.
4. **Trade-offs** — для каждого выбора: что решает / что ухудшает / когда менять
   (триггер — число или наблюдаемый сигнал, не «если понадобится»).
5. **Stress-test** — SPOF, деградация, восстановление; «каждый компонент
   ломается».
6. **Iterate** — углубить самый хрупкий/интересный компонент; новые ограничения
   («записи ×10», «потеря региона») → перепроектировать затронутое.

Частые провалы: спешка к решению без вопросов; «высокая нагрузка» без чисел;
компонент без обоснования («индустриальный стандарт» — не обоснование);
назвать компонент, не зная его поведения под нагрузкой; «добавить ретраи» как
лечение отказа; диаграмма без конкретных request/response/primary key;
архитектура, рассыпающаяся от малого изменения ограничения.

Ответ: таблица решений (`Decision | Solves | Worsens | Change it when`) +
строка о слабейшем месте (что сломается первым и что тогда делать).

## Requirements scoping

1. Пересказать промпт одним предложением.
2. Функциональные требования — глаголами, видимые пользователю, без реализации.
3. Ранжировать и оставить 2–3 ядровых; остальное — явно отложить.
4. Нефункциональные — из ответов: scale (DAU, QPS), latency (p99), availability
   (nines), consistency, durability, cost/compliance. Квантифицировать.
5. Явный out-of-scope список.
6. Пересказать три списка и подтвердить.

## Back-of-the-envelope

- Округлить до одной значащей цифры, мыслить порядками (CPU ~1×, memory ~10×,
  IO ~100×); писать единицы и допущения.
- Оценивать чтения и записи раздельно; размер — по пику (пик ≈ 2× среднего).
- Не считать то, что не меняет решение; не тащить ложную точность.
- Ориентиры: один SQL-узел ~1k QPS; KV ~10k; кэш ~100k–1M; ядро ~1k простых
  запросов/с; 64-ядерный бокс ~64k req/s; 10 GB влезает в RAM, 10 TB — нет.

## Scaling evolution

- Лестница: вертикально до колена → горизонтально; web-tier stateless (сессии в
  общий стор) до scale-out; реплики → кэш → шардинг → регионы (поздно).
- Диагностировать ресурс (compute/storage/network) до добавления мощности.
- Не прыгать ступени; не масштабировать не-узкое место; RYW-чтения — на лидер.
- Каждая ступень несёт свой режим отказа (stampede, promotion, hot shard).

## Consistency & coordination

- Модели: strong/linearizable (инварианты: балансы, инвентарь, уникальность),
  read-your-writes, causal, eventual.
- Копии: single-leader (дефолт), quorum R+W>N, consensus (Raft/Paxos — control
  plane).
- Мульти-ключ/сервис: saga (компенсации, нет изоляции), 2PC (атомарно, дорого).
- Consistent hashing: ключи на кольце, ~K/N ремаппинга при смене узла, virtual
  nodes; не `hash(key) % N`.
- Гарантию выбирать на операцию; CAP-позицию называть вслух; вернуть
  version/vector clock для конфликтов; лидеров fencing-токенами.
- Cross-region strong consistency/2PC — +100 мс на запись.

## Data storage

- Дефолт — один хорошо проиндексированный SQL-узел (~1k QPS, десятки GB–TB).
- NoSQL/реплики/шардинг — только когда число вынудило; сначала индексы, кэш,
  реплики.
- Типы: relational (джойны, ACID), document, key-value, wide-column, graph.
- Шардинг: ключ с высокой кардинальностью и равномерностью; hot keys изолировать;
  shard count = max(peak write QPS / per-node QPS, bytes / per-node capacity).
- Реплики дают лаг; failover может терять записи.
- Денормализация — когда джойны стали узким местом чтения.

## Caching

- Только после числа: read-heavy, рабочее множество в RAM, терпимая staleness.
- Стратегии чтения: cache-aside (дефолт), read-through; записи: write-through,
  write-back, write-around; вытеснение: LRU/LFU/TTL.
- TTL + jitter; single-flight/coalescing для горячих ключей; инвалидация на
  запись; версия в ключе; negative caching/Bloom.
- Не кэшировать то, что должно быть точно свежим; не позволять mass-expiry
  положить origin.

## Sharded counters

- Один атомарный `INCR` — дефолт; шардировать только по числу.
- Write-sharded: N шардов, запись в случайный, чтение суммирует; итог eventual.
- HyperLogLog (~12 KB, ~2% ошибки) для уникальных; time-bucket для окон;
  aggregate-on-read + cached total.
- Не шардировать деньги/инвентарь — там транзакционная точность.

## Sequencer (ID)

- Дефолт: SQL sequence; UUIDv4 — если сортировка не нужна; ULID/UUIDv7 —
  современный дефолт (нулевая координация + сортировка по времени); Snowflake
  (64-bit, ~4M ID/узел/с) — высокий write rate; ticket/range — блоки.
- Snowflake: бит-бюджет под пик и срок жизни; node ID лизировать; при откате
  часов не выдавать ID, алармить.
- Не делать распределённый сервис ID до числа; не ставить UUIDv4 в кластерный
  индекс; не делать глобальный sequence SPOF; не использовать монотонный ID как
  шард-ключ.

## Task scheduling

- Триггер: cron/одноразово/повтор/событие; HA-cron с лидер-элекшеном;
  delay-queue; workflow DAG (Airflow-стиль) — для зависимостей и истории.
- Воркеры: pull с visibility timeout (дефолт), push — для affinity.
- Приоритеты/честность по тенантам; лимит ретраев + DLQ; idempotency key.
- Visibility timeout > p99 длительности задачи; heartbeat для долгих; jitter
  для cron-тика; workers ≈ peak arrival × avg duration / concurrency.
