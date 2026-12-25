# Состояние: TanStack Query + Zustand

Источник: AsyrafHussin/agent-skills (state-management, 27 правил).

## TanStack Query (серверное состояние)

- `useQuery` для чтения; query functions бросают ошибку (`throw`), не возвращают
  `{error}`.
- Query keys — фабрики, иерархические (`['orders', {status}]`), стабильные.
- Условные запросы — `enabled`; трансформация — `select`; типизированные
  `queryOptions`/`mutationOptions`, `skipToken` для отключённых.
- Мутации: `useMutation` + `onSuccess/onError/onSettled`; обновление кэша после
  мутации (invalidate или `setQueryData`); optimistic updates с rollback;
  типизированные variables.
- Пагинация: `placeholderData: keepPreviousData` (без мигания); infinite —
  `useInfiniteQuery`.
- Зависимые запросы последовательно; параллельные — `useQueries`.
- Отмена — `AbortSignal`; Suspense — `useSuspenseQuery` + границы.
- Кэш: `staleTime` осознанно (дефолт 0 = свежий каждый раз), `gcTime`,
  инвалидация, prefetch, retry-логика (не ретраить 4xx).

## Zustand (клиентское состояние)

- Типизированный стор, селекторы (точечные, чтобы не перерисовывать лишнее),
  `useShallow` для объектов.
- Persist — с `partialize` и версией; **никогда не персистить секреты/токены**.

## Правила

- Серверные данные — в Query-кэше, не в глобальном сторе.
- Локальное UI-состояние — в компоненте; глобальное — только реально общее.
- Не дублировать серверное состояние в Zustand.

## Чеклист

- Query keys — фабрики; функции бросают ошибки; `enabled`/`select` где нужно?
- Мутации с инвалидацией/оптимистикой и rollback?
- `staleTime`/`gcTime` заданы осознанно; 4xx не ретраятся?
- Zustand: типизирован, селекторы, `partialize`, без секретов?
