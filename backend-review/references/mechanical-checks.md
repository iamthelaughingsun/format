# Mechanical checks before review

Дешёвый детерминированный слой до ручного чтения диффа. Механический hit — не finding, пока не подтверждён вручную.

## Порядок

1. **Secrets** по изменённым файлам: gitleaks или trufflehog. Литеральные ключи, private keys, токены.
2. **SAST**: semgrep по изменённым файлам.
3. **Зависимости**: манифесты и lockfiles из diff → OSV.dev `/v1/querybatch` одним POST на весь список пакетов, не запрос на пакет. CVSS v4/v2 векторы мапить консервативно в High, не в Medium по умолчанию.
4. **Языковые линтеры**: shellcheck для `.sh`/`.bash`, ruff + mypy для Python, `go vet` + staticcheck для Go, clippy для Rust.
5. **Секреты в контексте**: `Authorization`-заголовки и дампы payload в exception handlers.

## Правила

- Всегда явный bound: только изменённые файлы, лимит вывода.
- Инструмент недоступен → сказать прямо «механический слой не покрыт», а не молчать.
- Каждый hit проходит фильтр «grep врёт»: тесты и fixtures, trusted source (`os.environ`), framework auto-protection. Не прошедший фильтр hit отбрасывается, а не понижается в INFO.
