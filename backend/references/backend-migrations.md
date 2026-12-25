# Backend: миграции схемы БД

Источник: globalmpc/backendskills (db-migration). Примеры Postgres. Считать
таблицу большой и приложение живым: деплой rolling, предыдущая версия ещё
работает против новой схемы.

## 1. Expand → contract: не переименовывать и не удалять в том же деплое

```sql
-- Deploy 1: добавить новую колонку, заполнить, держать в синхроне
alter table customers add column full_name text;
update customers set full_name = name where full_name is null;  -- батчами на больших (п.4)
-- Deploy 2 (когда старое никто не читает): drop column name
```

То же для удаления таблицы/колонки и сужения типа. Добавлять безопасно, удалять
— позже.

## 2. Индексы на больших таблицах — concurrently

`create index` блокирует все записи до конца построения.

```sql
-- отдельным файлом миграции, ничего больше в нём
create index concurrently invoices_customer_id_idx on invoices (customer_id);
```

- `concurrently` нельзя внутри транзакции: statement один в своём файле (или
  `no-transaction` раннера). То же для `drop index concurrently`.
- Упавший build оставляет INVALID-индекс под тем же именем. Не добавлять
  `if not exists` (ретрай его пропустит): удалить `drop index concurrently` и
  строить заново. Найти: `select indexrelid::regclass from pg_index where not indisvalid`.

## 3. Не держать лок в ожидании другого

```sql
set local lock_timeout = '5s';  -- действует до конца транзакции миграции
alter table invoices add column note text;
```

- `alter table` за длинным запросом, а за ним в очередь встаёт всё остальное:
  миллисекундное изменение кладёт API.
- Без транзакции раннера `set local` не работает: `set` + `reset lock_timeout`
  в конце.
- Nullable-колонка или константный default — ок (PG11+; раньше default
  переписывает таблицу). `NOT NULL` без default на таблице с данными — падает.
- Новый FK/CHECK на большой таблице: добавить `not valid`, затем
  `validate constraint` отдельной миграцией (валидация не блокирует запись).

## 4. Backfill — батчами по id

Один `update` на миллионы строк держит локи и раздувает таблицу.

```sql
-- скрипт/джоба вне схемной миграции; $1 = 0, потом max id прошлого батча
update customers set full_name = name
where id in (select id from customers where id > $1 order by id limit 5000)
returning id;
```

- Двигаться вперёд по id, а не по «строки ещё пустые»: строка с NULL в
  источнике останется NULL и будет выбираться вечно.
- Остановка — пустой батч. Порог «большой» — таблица, которая может вырасти
  больше ~100k строк.

## 5. Правила — в БД

NOT NULL, FK, UNIQUE (останавливает дубли при параллельных запросах), CHECK
на диапазоны и допустимые значения (`check (seats between 1 and 10)`,
`check (balance_cents >= 0)`).

Неизменяемые строки (audit, ledger, history) — триггер, отклоняющий
UPDATE/DELETE/TRUNCATE; `for each statement` (TRUNCATE не поднимает row-триггеры):

```sql
create trigger audit_log_append_only before update or delete or truncate on audit_log
  for each statement execute function audit_log_append_only();
```

## 6. Каждая миграция откатывается и проверяется

- Рядом — обратная миграция, отменяющая ровно сделанное (drop созданного в
  обратном порядке).
- Down не возвращает данные: после contract-шага он создаст пустую колонку.
  Поэтому drop — отдельным деплоем; если данные могут понадобиться — копия/бэкап.
- Смерженную миграцию не править — писать новую.
- Перед «готово» — round trip: migrate up → down → up.

## Чеклист

- Никаких rename/drop в том же деплое (expand→contract)?
- Индексы concurrently отдельным файлом, INVALID не пропущен?
- lock_timeout на DDL; FK/CHECK через not valid + validate?
- Backfill батчами по id с возвратом id?
- NOT NULL/FK/UNIQUE/CHECK в БД; append-only триггер где нужно?
- Down-миграция + прогон up→down→up?
