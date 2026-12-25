# Реестр shortcut-долга (ponytail-debt)

Источник: DietrichGebert/ponytail (MIT). Разовый отчёт, код не меняет. Каждый
осознанный shortcut помечен комментарием `shortcut: <предел>, <когда апгрейдить>`
(старые — `ponytail:`); скилл собирает их в ledger, чтобы отложенное не стало
постоянным.

## Скан

```
git grep --no-index --exclude-standard -nE '(#|//|/[*]) ?(shortcut|ponytail):'
```

- Пропускать `.git` и всё из `.gitignore` (deps, build, кэши — в любом стеке).
- Пользователь назвал свой маркер (`/ponytail-debt TODO`) — grep’ать его.
- Префикс комментария отсекает прозу, упоминающую конвенцию; пропускать хиты,
  которые не являются отложенным решением (например, заметка про «keyboard
  shortcut»).

## Вывод

Одна строка на маркер, группы по файлам:

`<file>:<line>, <что упрощено>. ceiling: <названный предел>. upgrade: <триггер
пересмотра>.`

- ceiling и триггер брать прямо из комментария (конвенция
  `shortcut: <ceiling>, <upgrade path>`).
- Хочешь владельца строки — добавить `git blame -L<line>,<line>`.
- Рот-риск: маркер без upgrade/триггера получает тег `no-trigger` — тихо
  сгнивает.
- Итог: `<N> markers, <M> with no trigger.`; пусто — `No shortcut debt. Clean
  ledger.`
- По просьбе можно записать ledger в файл (например `PONYTAIL-DEBT.md`).
