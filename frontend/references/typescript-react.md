# TypeScript + React: типизация

Источник: AsyrafHussin/agent-skills (typescript-react-patterns).

## Компоненты

- Props — `interface`, объединения — `type`.
- `children` — `ReactNode` (или `ReactElement`, если нужен ровно один узел).
- Дефолты — деструктуризацией в параметрах, не `defaultProps`.
- React 19: `ref` — обычный проп (`ref` в props), `forwardRef` — только для
  библиотек под React 18.
- Полиморфный `as`-проп типизировать дженериком.
- Функция-декларация (не `React.FC`), `displayName` для отладки, rest-props с
  корректным типом.

## Хуки

- `useState<T>` — явный тип, когда вывод неочевиден; `useRef<HTMLDivElement>(null)`
  для DOM, `useRef<T>` для мутабельных значений.
- `useReducer` — действия как discriminated union.
- `useCallback`/`useMemo` — типизированные параметры/возврат; не мемоизировать
  всё подряд.
- `useContext` — проверка на `undefined`/дефолт с ошибкой.
- Кастомные хуки — явный тип возврата (часто tuple `as const`).
- React 19: `useActionState`, `useOptimistic`, `use()`, `useEffectEvent` — свои
  сигнатуры.

## События и рефы

- Тип события: `React.MouseEvent<HTMLButtonElement>`, `ChangeEvent<HTMLInputElement>`,
  `FormEvent`, `KeyboardEvent`.
- Callback-ref для измерения DOM.
- Не `as any`/`@ts-ignore` там, где тип можно вывести/сузить.

## Utility types

- `Partial`, `Pick`, `Omit`, `Record`, `ReturnType`, `Parameters` — вместо
  дублирования типов.
- `satisfies` для проверки конфигурации без потери типа.

## Чеклист

- Props — interface, children — ReactNode, дефолты деструктуризацией?
- Хуки типизированы, действия useReducer — union, контекст с проверкой?
- Нет `as any` для обхода сложных типов; события и рефы типизированы?
