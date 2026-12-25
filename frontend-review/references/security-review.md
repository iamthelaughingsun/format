# Security and privacy review

Однопроходное ревью кода на security weaknesses (CWE) и privacy violations (GDPR). Принцип: precision over recall — выводить только findings с высокой уверенностью и конкретным путём нарушения.

## Пять фаз

1. **Контекст.** Framework detection по импортам (ORM, sanitizers, auth middleware, auto-escape шаблоны, consent-библиотеки), trust boundaries, инвентарь персональных данных.
2. **Source → sink.** Для каждого потока записать: источник, сток, состояние трансформации на стоке.
3. **Оценка по 30 каноническим категориям** (20 security + 10 privacy, ниже).
4. **Validator.** 7 правил suppression и порог уверенности.
5. **Standards mapping.** CWE-ID для security, GDPR-статья для privacy, плюс конкретная remediation.

## Trust boundaries

| Зона | Что |
|---|---|
| untrusted | HTTP-поля (params, headers, body, cookies, path), файлы, webhook payloads |
| semi-trusted | БД, cache, config tables, feature flags — могут писаться через admin API |
| trusted | OS env vars, compile-time constants |

Критично: application-level config НЕ trusted; только env и константы.

## Transformation at sink

| Состояние | Годится? |
|---|---|
| `raw` | нет |
| `salted_hash` (random per-record salt) | да, для логов и идентификаторов |
| `unsalted_hash` | нет — re-identification через rainbow tables |
| `aggregated` k ≥ 5 | да |
| `encrypted` (KMS-managed key) | да, проверить обращение с ключом |
| `tokenized` (vault) | да |
| `base64` / `hex` / `rot13` | нет — обратимо, не анонимизация |

## Security-категории (20, CWE)

- `sql_injection` (CWE-89): f-string/format/concat в SQL. Safe: ORM `where`/`filter_by`, placeholder `?`/`%s`, `text()` с `:bind`.
- `command_injection` (CWE-78): `shell=True`, `os.system`. Safe: list args без shell.
- `path_traversal` (CWE-22): путь из пользователя без resolve + containment; zip-slip.
- `xss` (CWE-79) / `xss_dom`: `|safe`, `Markup`, `innerHTML`. Safe: auto-escape, `textContent`.
- `auth_bypass` (CWE-287/863): нет middleware, `verify_signature=False`, IDOR, webhook без подписи.
- `hardcoded_secret` (CWE-798): литеральные ключи вместо env / secret manager.
- `deserialization` (CWE-502): `pickle.loads` на чужом, `yaml.load` без SafeLoader.
- `eval_injection` (CWE-94): eval/exec/dynamic import. Safe: `literal_eval`, allowlist.
- `infinite_loop` (CWE-835/674): редиректы, рекурсия, retry без cap.
- `agent_csrf` (CWE-352 для LLM-агентов): URL/webhook/deep link триггерит write/exec без подтверждения.
- `second_order_sqli` (CWE-89): сохранённое значение позже попадает в raw query/template/URL.
- `ssrf` (CWE-918): URL из пользователя в серверный fetch без allowlist/private-IP check. Опасно: `169.254.169.254`, `file://`.
- `open_redirect` (CWE-601): redirect из пользователя. Safe: allowlist named routes.
- `crypto_misuse` (CWE-327/329/330): MD5/SHA1 для паролей, ECB, `random` для токенов. Safe: bcrypt/argon2, `secrets`.
- `xxe` (CWE-611): XML с entity resolution. Safe: `resolve_entities=False, no_network=True`.
- `ssti` (CWE-1336): пользовательский template body, `str.format` с walk по атрибутам.
- `csrf` (CWE-352): mutating endpoint без токена, `SameSite=None`.
- `race_condition` (CWE-362/367): TOCTOU, read-modify-write без транзакции или лока.
- `insecure_logging` (CWE-532): секреты, PII, headers в логах.

## Privacy-категории (10, GDPR)

- `pii_leakage` (5(1)(f)): PII в логах, ошибках, метриках, стектрейсах; квазиидентификаторы.
- `data_retention` (5(1)(e)): PII без TTL и логики удаления.
- `consent_bypass` (6, 7): обработка без согласия или проверка согласия после обработки.
- `third_party_sharing` (28): данные уходят наружу без анонимизации и гарантий.
- `re_identification_risk` (4(5)): unsalted hash, квази-идентификаторы, base64 как «анонимизация».
- `data_minimization` (5(1)(c)): собирают больше, чем нужно; неиспользуемые PII-колонки; широкие OAuth scopes.
- `purpose_creep` (5(1)(b)): данные одной цели используются для другой (`support_transcript` → `training_corpus`).
- `insecure_storage` (32): PII без шифрования в колонке, `sslmode=disable` с PII.
- `cross_border_transfer` (44–49): PII из EEA наружу без SCC/BCR/adequacy.
- `right_to_erasure` (17 / CCPA): нет delete endpoint, soft-delete с оставшимися PII, нет каскада по производным таблицам.

## Cross-surface

Одна строка может быть и security, и privacy (лог с токеном и email) → два finding'а с общим `flow_id`.

## Validator: 7 правил suppression

Подавлять, если сработало любое правило, кроме R7.

1. **R1 Конкретный путь нарушения.** Нельзя построить source → sink без защитной трансформации → suppress.
2. **R2 Framework auto-protection.** ORM-параметризация, React JSX, автоэскейп Jinja, CSRF middleware, bcrypt с солью, `literal_eval`, `secrets`, XMLParser без entities, атомарные флаги и локи, cascade-delete.
3. **R3 Тесты и документация.** Секреты и PII в tests/fixtures подавляются; логические findings (auth bypass в тестовом endpoint) — нет.
4. **R4 Trusted source.** `os.environ`, `process.env`, `std::env`, compile-time constants — не hardcoded secret.
5. **R5 Адекватность трансформации.** salted_hash, k ≥ 5, KMS-encrypted, tokenized → privacy finding подавляется. unsalted/base64/hex → нет.
6. **R6 Same-purpose reuse.** Email регистрации → сброс пароля не purpose creep; → ad targeting да.
7. **R7 Unsuppressible.** HIGH всегда: литеральный `SECRET_KEY`/`PRIVATE_KEY`/`aws_secret_access_key`, plaintext SSN, plaintext-пароли.

Порог: `confidence < 0.8` не выводится вообще; 0.6–0.8 тоже не выводить как advisory.

## Output

Один finding — одна строка: `surface category severity file:line cwe|gdpr confidence`, затем описание в одно предложение и remediation в одно предложение. Нет findings → пусто, без прозы. Один finding на тройку (file, line, category).
