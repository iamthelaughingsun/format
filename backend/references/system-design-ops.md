# System design: API, поток событий, отказоустойчивость, наблюдаемость, сеть

Источник: proyecto26/system-design-skills (api-design, messaging-streaming,
resilience-failure, observability, distributed-logging, distributed-search,
load-balancing, dns, content-delivery, blob-store, service-decomposition,
architecture-diagram).

## API design

- Дефолт — REST/JSON; gRPC — внутренние сервис-сервис; GraphQL — когда много
  клиентов с разными формами; WebSocket/SSE — server push; webhooks — события.
- Server-push по возрастанию: polling → long-polling → SSE → WebSocket.
- Пагинация: cursor/keyset — дефолт; offset — только маленькие статические
  списки.
- Идемпотентность: `Idempotency-Key` на неидемпотентных записях, TTL ключа
  ограничен; вербы по retry-безопасности.
- Версионирование аддитивное; новая версия — только для ломающих изменений.
- Один конверт ошибки: code, message, request_id, retryable. Cap page size,
  query depth/complexity, payload.

## Messaging & streaming

- Сначала решить sync vs async; не строить request/reply поверх очереди.
- Queue (одна группа потребителей), pub/sub (fan-out), stream (durable log,
  replay, порядок по партиции), durable workflow (saga, ретраи, компенсации).
- Доставка: at-most-once / at-least-once (дефолт) / exactly-once (реально —
  at-least-once + идемпотентный консьюмер).
- Очереди ограничивать, backpressure, alarm на oldest-message age; ретраи с
  backoff+jitter → DLQ.
- Конверт: `message_id`, schema version, key, `trace_id`. Партиции ограничивают
  параллелизм; порядок — по ключу, не глобальный.

## Resilience & failure

- Таймаут на каждый удалённый вызов (по p99 зависимости).
- Retry с backoff+jitter и бюджетом попыток; только для идемпотентных вызовов
  (иначе idempotency key).
- Circuit breaker, bulkhead (отдельные пулы), graceful degradation (stale:true
  явно), rate limiting/load shedding, redundancy/failover.
- Не оборачивать in-process вызовы в breaker; не гнаться за лишним nine;
  fail-open vs fail-closed — осознанно; composed availability: последовательно
  перемножается, параллельно складывается.

## Observability

- Три столпа: metrics (алерты, тренды), logs (конкретный инцидент), traces
  (какой хоп тормозит).
- RED (rate/errors/duration) для сервисов, USE (utilization/saturation/errors)
  для ресурсов; четыре золотых сигнала как дефолтный дашборд.
- Liveness — дешёвая, без зависимостей (рестарт); readiness — можно ли отдавать
  трафик (зависимости, прогрев) — вывести из ротации.
- Алерты на симптомы (SLO burn), причины — в тикеты; p95/p99, не средние;
  кардинальность метрик ограничивать; сэмплирование трейсов 1–10%.

## Distributed logging

- Структурные логи (JSON) с correlation/trace id, проброшенным с края.
- Агент на хосте (Fluent Bit/Vector) → буфер → durable log bus при объёме/нескольких
  стоках → full-text (ES/OpenSearch) или label-indexed (Loki) → hot + cold
  archive.
- Логирование best-effort: не блокировать и не ронять запрос; при overflow —
  drop/sample.
- Не индексировать high-cardinality поля; порядок — по event time.

## Distributed search

- Поиск — derived, eventually-consistent копия; system of record — в
  `data-storage`.
- Маленький корпус → встроенный FTS БД/фильтр, не отдельный кластер.
- Pipeline: источник → индексатор → inverted index → запрос; batch или NRT.
- Ранжирование: BM25 по умолчанию, гибрид с popularity/recency — когда мало;
  autocomplete: prefix trie/FST или edge-n-grams.
- Шарды по размеру корпуса (не мелкие), реплики — под read QPS; мониторить
  indexing lag отдельно от query latency; пагинация курсором.

## Load balancing

- L4 (IP/порт, скорость) vs L7 (HTTP-роутинг, TLS, rewrite).
- Алгоритмы: round robin / weighted, least connections, IP/consistent hash
  (affinity), random two-choices.
- Topology: active-passive (простое HA) vs active-active (без SPOF балансера).
- Сессии — в общий стор, тогда round robin + autoscale; sticky — только если
  состояние не вынести.
- Health checks: shallow vs deep осознанно; slow-start и пороги против флаппинга;
  смотреть per-backend utilization.
- Балансер (HAProxy/Nginx/Envoy) держит десятки тысяч rps — обычно не он узкое
  место.

## DNS

- Внутри региона — LB, не DNS; DNS — для кросс-регионального выбора.
- Типы: A/AAAA, CNAME (не на apex), ALIAS/ANAME (apex → LB/CDN hostname).
- Политики: simple, weighted (canary), latency-based, geolocation, failover,
  multivalue; anycast для резолверов/CDN.
- Failover ограничен TTL + кэшем резолверов — не обещать мгновенный cutover.
- TTL осознанно: короткий — под RTO, длинный — под нагрузку на DNS.

## Content delivery (CDN)

- Pull (дефолт) vs push; long TTL + fingerprinted URLs (обновление = новый URL);
  short TTL / stale-while-revalidate для стабильных URL.
- Origin shield; geo-routing/anycast; whitelist query-параметров и strip cookies;
  TTL jitter против stampede.
- Hit ratio 90%+ — цель; ниже ~80% — вопрос, кэшируется ли вообще.
- Не класть строго свежие данные за TTL; следить за egress.

## Blob store

- Байты — в blob store, в БД — указатель (key + metadata); не хранить блобы в
  строке.
- Durability: N-way replication (горячие/мелкие) vs erasure coding (~1.4× вместо
  3×, для больших/холодных).
- Тиры: hot/cool/archive (archive — никогда на пути запроса).
- Upload: single PUT / multipart-resumable; версионирование vs overwrite;
  signed URLs короткие и узкие; lifecycle-правила; ключи распределять по
  префиксам; миллионы мелких объектов упираются в metadata index.

## Service decomposition

- Начинать с монолита/модульного монолита; выделять сервис при реальном драйвере
  (независимый деплой, масштаб, владение).
- Сервис владеет своими данными; кросс-сервисный вызов — с correlation id и
  трейсингом.
- Синхронный vs асинхронный шов — по потребности в немедленном ответе; async
  механика — в `messaging-streaming`.
- API gateway/BFF — один вход; не давать ему накопить бизнес-логику.
- Service mesh — только когда сервисов много; каждый sync-хоп умножает p99-хвост.

## Architecture diagram

- Рисовать после стабилизации дизайна; 8–15 компонентов; глубина — отдельной
  диаграммой.
- Стрелки нумеровать по порядку запроса, пунктир — async/replication/fallback;
  семантические цвета; self-contained HTML+SVG без внешних картинок.
- Не использовать Mermaid/foreignObject; не ставить легенды внутрь границ.
