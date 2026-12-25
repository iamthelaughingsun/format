# Аудиторские чеклисты безопасности (по областям)
Источник: cybersecurity-skills (MIT).

## Общий контур (применим к любой области)
- **Вердикты по каждой находке**: `confirmed` (полный трейс источник → дыра в контроле → синк → воздействие), `needs_validation` (код подтверждает, но решающий факт вне кода: edge-proxy, WAF, IdP, deploy-флаг; обязательны
    `blockers[]` + `validation_plan`), `rejected` (есть названный контроль с `file:line` на **каждом** доступном атакующему пути). Метка «Potential» отменена.
- **Severity только у `confirmed`**, и `overall ≤ demonstration impact`: likelihood × impact; если не можешь назвать конкретный урон — оценка ниже, чем кажется.
- **Не выключают кандидата**: доверие к библиотеке, контроль на другом пути, контроль не в тот момент, fail-open контроль, «безопасный сосед», «внутренний сервис», нехватка информации.
- **Hardening note ≠ находка**: отсутствующие CSP/HSTS/флаги cookie, permissive CORS без demonstrated exploit, defense-in-depth поверх работающего контроля. Severity нет.
- **Покрытие**: `coverage.json`, единица = surface × trust boundary × attack class; `covered` требует непустых `reviewed_paths` + ≥1 проверки. Перед отчётом — coverage critic (`missing_units`, вторая копия маршрута, необоснованные
    исключения).
- **Машинный формат**: `findings.json` (fingerprint = root-cause id без номера строки), валидация `node references/validate-findings.mjs`, экспорт SARIF. Проза не меняет вердикт/severity.
- **Paired evidence обязателен для PoC**: owner vs non-owner (authz), auth vs unauth (authn), payload vs benign (injection) — два запроса, различающиеся ровно одной переменной.
- **Секреты в промпте и транскриптах**: в модель — только структурные идентичности (`<identity-A-cookie>`), значения из секрет-хранилища подставляет код/прокси; транскрипты редактировать до показа модели.
- **Дисциплина**: только авторизованный скоуп, read-only по умолчанию, PoC — минимальный, не оружие; фикс проверять рантайм-запросом, а не успешной сборкой.

## API
- **OWASP API Security Top 10 (2023)** — поверхностный проход по каждому эндпоинту:
- **API1 BOLA** — на маршрутах с ID проверка владения выполняется *внутри* запроса (`findFirst({ where: { id, userId } })`), а не `findById` + отдельная проверка; аудит `.include`/`.with`/eager-relations; UUID — не контроль доступа.
- **API2 Broken Authentication** — `alg: none`, сравнение секрета без `timingSafeEqual`, refresh без ротации/отзыва, токен сброса пароля в теле ответа, API-ключ в query string, `Bearer ${process.env.X}` при незаданном X = валидный
    литерал.
- **API3 BOPLA/BFLA/excessive data exposure** — `res.json(user)` вместо DTO; mass assignment (`Object.assign`, `findByIdAndUpdate(id, req.body)`, `.update().set(req.body)`); GraphQL-поля без field-level authz.
- **API4 Unrestricted Resource Consumption** — нет лимитов на login/signup/reset/SMS; нет per-tenant квоты на дорогие операции (LLM, поиск, обработка файлов); `?limit=10000000`; глубина и complexity GraphQL не ограничены; вебхуки
    без идемпотентности.
- **API5 BFLA** — auth на роуте, но не в хендлере; wildcard-мидлварь не покрывает смонтированный вручную маршрут; verb tampering; роль из клиентского заголовка; sister-route gap (`PUT /:id` защищён, `POST /:id/send` пишет ту же
    строку).
- **API6 Sensitive Business Flows** — автоматизация обходит бизнес-намерение (скупка лимита 1000×/с, брутфорс реферальных кодов), нет CAPTCHA/proof-of-work/device fingerprint, анти-автоматизация только в UI.
- **API7 SSRF** — пользовательский URL в server-side fetch (вебхук, image-fetch, SSO callback, PDF render, OG-scrape); allow-list только по hostname; `redirect: "follow"` по умолчанию даёт прыжок через 302 в metadata-service.
- **API8 Misconfiguration** — `ACAO: *` + `Allow-Credentials: true`; отражение `Origin` без allow-list; стектрейсы в ошибках; introspection включён в prod; cookie без `HttpOnly`.
- **API9 Improper Inventory** — живой непропатченный `/v1/` рядом с `/v2/`; staging/deploy-preview доступны из интернета; недокументированные эндпоинты (сверка с OpenAPI-контрактом); `/__debug`, `/__db`, framework-default маршруты.
- **API10 Unsafe Consumption** — ответ третьей стороны без валидации (open redirect, XSS через `provider.user.bio`); server-to-server без подписи/`mTLS`/HMAC; кэширование ошибочного ответа как успешного.
- **GraphQL** — introspection в prod, field-level authz, лимиты depth/complexity, batching (1000 запросов в одном HTTP-запросе), relay `node(id:)` swap, `_entities`/`_service` федерации, `@defer`/`@stream`, per-message auth у
    подписок, cursor tampering.
- **REST/webhook** — не enforced HTTP-verbs, Content-Type confusion, path traversal в ID; отсутствие проверки подписи, replay без timestamp/nonce, предсказуемый путь `/webhooks/stripe`.

**OWASP Top 10:2025 (код всего проекта, `owasp-audit`)**:
- **A01 Broken Access Control** — IDOR, порядок проверки (authz *до* любой ветки, раскрывающей существование/состояние ресурса); SSRF теперь внутри A01 (allow-list, а не hostname-check).
- **A02 Security Misconfiguration** — debug в prod, permissive CORS, заголовки как hardening notes.
- **A03 Software Supply Chain** — не только CVE: build, registry, всё, что исполняется при install/CI (`npm audit`, `pip audit`; в no-network прогоне — чтение lockfile).
- **A04 Cryptographic Failures** — хардкод секретов (сначала тип ключа и его полномочия), MD5/SHA1 для паролей, bcrypt cost < 12 (OWASP 2024: ≥ 12).
- **A05 Injection** — SQL/NoSQL/command/template, path, header; параметризация как норма.
- **A06 Insecure Design** — логические дыры в auth-потоках, отсутствие rate limit на чувствительных эндпоинтах, ограничения только на клиенте.
- **A07 Authentication Failures** — слабая политика, сессии без expiry/ротации и флагов, credential-as-cookie (`cookies.set("admin_token", process.env.ADMIN_PASSWORD)` и сравнение по равенству — находка даже с `httpOnly`/`secure`).
- **A08 Integrity Failures** — unsafe deserialization; перезапись внешнего ресурса без проверки состояния; внешние side-effect *до* durable-записи в БД.
- **A09 Logging/Alerting** — auth-события и смена привилегий не логируются, секреты/PII в логах, нет алертов на подозрительные паттерны.
- **A10 Mishandling of Exceptional Conditions** — fail-open в `catch` (`return true`, `next()`, fallthrough) у authz/подписи/политики; пустые catch (`catch {}`, `.catch(() => null)`).

**Business logic (`business-logic-testing`)**:
- **Инварианты** — conservation (деньги/кредиты/квота), uniqueness (купон/идемпотентный ключ/ заказ), monotonicity (использованный ваучер не возвращается в unused), exclusivity (место/лок).
- **Матрица Actor × Action × Resource** — аноним, пользователь, владелец, не-владелец, админ, два тенанта; actions: create/read/update/delete/approve/cancel/refund/redeem/transfer.
- **State-machine abuse** — пропуск шага (шаг 4 без шага 2 → `paid` без списания), reorder (скидка после lock итога), replay терминального перехода, limit-slicing (лимит на запрос, но не в агрегате), self-approval через
    `approver_id`.
- **Numeric/value** — float вместо decimal, направление округления, отрицательные/нулевые суммы, cross-currency refund arbitrage, `1e3`/лишняя точность/overflow на границе money-типа.
- **Stale authorization** — после downgrade/отзыва роль ещё работает до истечения кэша; действия с деньгами/почтой/MFA/API-ключами требуют step-up (re-auth, passkey, подтверждение вне страницы), иначе их сделает любой скрипт в
    залогиненной вкладке; saga-дыры (компенсация не срабатывает, неидемпотентный консьюмер).
- **Concurrency** — ключ идемпотентности `(principal, endpoint, key)`, cache-before-commit, lost update (read-modify-write без version check), Redis-лок без `NX`/`EX`/fencing token, READ COMMITTED write skew (уникальность через
    `SELECT ... then INSERT`), upsert race, single-packet attack (HTTP/2) и last-byte sync (HTTP/1.1), connection warming.
- **Пределы теста** — proof = минимальный burst (десяток запросов), не нагрузочный тест; чужие платёжные API — вне скоупа; при реальных деньгах/остатках остановиться и отчитать.

## CI/CD и supply-chain

**CI/CD (`cicd-security`)**:
- Признаки врага: outsider-триггер (`pull_request_target`, fork-PR, issue_comment) × исполнение недоверенного кода × привилегии джобы (secrets, `id-token: write`, publish).
- Инструменты: `zizmor` (offline-режим без GitHub API), `actionlint`, маппинг находок по классам `checks.md`; результаты — кандидаты, не находки.
- **Пиннинг**: все `uses:` по SHA; не заблокированы lockfile'ом — reusable workflow вызываемый на уровне джобы, `uses: ./…` и `uses: $/…`, мутабельные инструменты `gh extension install …` на теге, `docker://` по тегу вместо digest.
- **Проверки**: secrets и `id-token: write` в workflow на `push` без `environment` с required reviewers; bot-аккаунты с обходом branch protection; `npm ci` без `--ignore-scripts` (`postinstall` из `package.json`); изменяемые shell-
    скрипты, которые CI уже исполняет; `on: push` без фильтра `branches:`.
- **Шкала**: critical — outsider получает исполнение кода с publish-кредами или write-ролью в облаке; high — repo write token или elapsed secrets; medium — незапинненный third-party action в привилегированной джобе; low — read-only
    джоба.
- **AI-агенты в CI** (`claude-code-action`, `codex-action`, `run-gemini-cli`, `actions/ai-inference`) — та же связка триггер → вход агента → capability; отдельный разбор в `ai-agents-in-ci.md`.
- **Нельзя**: запускать workflow, открывать PR/issue для проверки, править workflow во время аудита (`zizmor --fix` тоже), печатать значения секретов/OIDC-токенов.

**Зависимости (`dependency-audit`)**:
- Step 0: какой branch реально деплоится (не всегда `main`), какой lockfile/слайс в монорепо, какой package manager. Step 1: Framework × runtime × infra-версии.
- Step 2: `npm audit`/`pip audit`/аналоги + **шаг 2b — exploitation signals** (EPSS/KEV) — не только факт CVE, но и живёт ли эксплойт.
- Step 3: framework-specific advisories и **сдвиг всех runtime-пинов вместе** (`.ruby-version`, Gemfile, `Gemfile.lock`, Dockerfile `ARG`/`FROM`, CI-образ; Node: `.nvmrc`, `engines`, CI).
- Step 4: supply-chain — claimable private names, отсутствие `.npmrc`/`pip.conf` с private registry, нет верификации целостности lockfile.
- Step 5: dev-инструменты и CI — root в контейнере (нет `USER`), базовый образ с CVE (`trivy`, `docker scout`), секреты в слоях (`docker history`).
- **Отклонение CVE**: «функция не вызывается» → `rejected` с указанием единственного import/call site или строки манифеста; защита внутри зависимости снимает находку только при проверенной версии в lockfile, иначе
    `needs_validation`.

**Agent supply-chain (`agent-supply-chain-audit`)** — skills, plugins, hooks, MCP-серверы, instruction-файлы:
- Скоуп: project (репо) / user (`~/.claude`, `~/.cursor`) / managed (org policy) / сторонний репозиторий — клонировать, но не запускать.
- **Cигнал сокрытия**: zero-width, tag-block символы, base64, инструкции внутри «документации»; directive vs documentation (security-скиллы цитируют атаки намеренно).
- Правила: **BH1–BH5** (hooks/settings), **AP1–AP5** (плагины десктоп-приложения), **TP1–TP4 / LP1–LP4** (описания и параметры инструментов — инъекция в description, unicode confusables в именах, description ≠ behaviour),
    **RP1–RP3** (пиннинг и rug-pull: `npm diff --diff=pkg@1.4.2 --diff=pkg@1.5.0`, snapshot `tools/list`, diff имён/описаний/схем), **MC1–MC3** (MCP-клиент), **LD1–LD4** (launch-директории/folder trust), **EX1–EX6** (IDE
    расширения), **IN1–IN5** (installers), **WB1–WB4** (web-to-agent мосты).
- **MS1/MS2**: уязвимые reference-серверы (напр. `mcp-server-git` < 2026.11.11 — high, GHSA-6hqx-gqrx-c5r2, CVSS 7.8; `@modelcontextprotocol/server-filesystem` — medium, symlink swap после валидации; `mcp-server-fetch` — low,
    `fec0::/10` считался публичным).
- **Вердикты по элементу**: `DO-NOT-INSTALL` (critical/high или скрытая директива), `CAUTION` (medium/low или открытые `needs_validation`), `SAFE` (только `rejected` и hardening notes; «ничего не найдено этим обзором», не
    «безопасно»).
- Read-only: не устанавливать, не запускать хуки/скрипты/серверы; динамику отдать владельцу.

**Секреты (`secrets-audit`)**:
- Искать: префиксы провайдеров (высокоточные), **git-история** (`gitleaks --all`), артефакты сборки (слои Docker, `--build-arg`, CI-логи, `NEXT_PUBLIC_*`/`VITE_*`/`REACT_APP_*` в бандле, crash-репорты с `process.env`), конфиги и
    транскрипты AI-агентов (`.mcp.json`, `.cursor/mcp.json`, `.vscode/mcp.json`, `.claude/settings.local.json`, `.gemini/.env`), egress-коллекторы.
- Триаж: сначала **тип ключа** (publishable vs restricted vs secret) и его полномочия; live-проверка минимальным read-only вызовом, без извлечения данных и без пивота.
- Постура: нет секретов в истории; `.env*` в `.gitignore`; секреты подтягиваются в рантайме (ротация без пересборки); хранилище — AWS Secrets Manager / GCP Secret Manager / Azure Key Vault / Doppler / Infisical / 1Password; ротация
    **проверена**; vault/vendor-held секреты (Git Sync, OAuth).
- В отчёт — только `prefix…last4` (`sk_live_…9f2c`); fingerprint `secrets-audit/<provider>-<key type>/<file>/<variable>`.

## Cloud / container / IAM

**Cloud (`cloud-audit`)**: IAM (root, лишние роли, ключи без ротации) · сеть (`0.0.0.0/0` ingress, открытые 22/3389, выключенные flow logs, БД в публичной подсети) · БД (публичный доступ, шифрование, бэкапы и **проверенный
    restore**) · storage (публичные бакеты, версионирование) · compute (IMDSv2 `HttpTokens = required`, шифрование EBS, патч-возраст AMI) · логирование (CloudTrail/Cloud Audit во всех регионах, encrypted+immutable,
    GuardDuty/SCC/Defender, алерты на root-логин, IAM-изменения, security-group изменения, массовые выгрузки) · секреты (KMS rotation) · self-hosted VPS и PaaS (Vercel/Netlify/Heroku/Render/Railway/Fly: версия рантайма из `.ruby-
    version`, расписание `pg:backups` и хотя бы один restore, `VIPS_BLOCK_UNTRUSTED=1` требует libvips ≥ 8.13) · отдельный класс находки «prod не воспроизводится из исходников» (ручной деплой, коммит не на production-ветке,
    расхождение production-ветки и ветки, куда мержат).

**Container (`container-audit`)**:
- Dockerfile: digest вместо тега, distroless/minimal, не `:latest`, multi-stage. Build-time: секреты через BuildKit `--mount=type=secret` (не `--build-arg`), `.dockerignore` (`.git`, `.env`, `node_modules`, `*.pem`, `.aws/`,
    `.ssh/`), `ADD <url>` вместо `curl && sha256sum -c`, grep `ARG .*KEY|TOKEN|SECRET`, `ADD http`. Runtime: `USER` с ненулевым UID, нет SUID, нет shell/пакетных менеджеров в финале, `HEALTHCHECK`.
- Kubernetes pod security: `runAsNonRoot`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `capabilities.drop: ["ALL"]`; PSS `restricted` через admission (OPA Gatekeeper / Kyverno), не PSP (удалён в 1.25); нет app-кода
    в `kube-system`.
- Сеть: `NetworkPolicy` default-deny ingress+egress на каждый namespace; mesh mTLS в STRICT; ротация `tls.crt`/`tls.key`. Secrets: base64 ≠ шифрование, `--encryption-provider-config` в etcd, projected volumes вместо env, External
    Secrets/Vault/sealed-secrets.
- RBAC: нет `ClusterRole` с `*` на `*` кроме `cluster-admin`; свой ServiceAccount на workload; `automountServiceAccountToken: false`; биндинги `system:authenticated` — почти всегда ошибка.
- Ресурсы: requests+limits у каждого контейнера, `LimitRange`, `ResourceQuota`. Образы: `imagePullPolicy`, allow-list реестров, подпись (cosign/sigstore/Notary v2).
- Runtime: `trivy image`/`grype`/`docker scout` в CI, Falco/Tracee/Tetragon, audit-log (`exec`, `attach`, `port-forward`).

**IAM (`iam-audit`)**:
- Cloud: IAM-юзеры с консолью → 0 (SSO/Identity Center); постоянные access keys → заменить role assumption/IRSA; permissions boundary на всех, кто может создавать роли (иначе `iam:CreateRole` + `iam:AttachRolePolicy` = эскалация);
    каждый `AdministratorAccess` обосновать.
- IdP: MFA на 100% пользователей, phishing-resistant (FIDO2/WebAuthn) для админов, TOTP — минимум; неактивные аккаунты выключены по политике 30/60/90 дней; joiner/mover/leaver автоматизированы. AD/Entra: пути к Tier 0 (см. `ad-
    tier0-paths.md`).
- Приложение: роли описаны в доке, «админ» — это 3–5 ролей (support, billing, moderator, platform admin, security responder), per-tenant изоляция, единая `can(user, action, resource)`.
- Типовые находки: role explosion, permission accretion (временные права после инцидента), shadow admin (неадминская роль делает `iam:AssumeRole` в админа), stale break-glass (не тестировался 12+ месяцев).
- Greenfield: OAuth 2.0 Authorization Code + PKCE для публичных клиентов (никогда implicit), client credentials для server-to-server, refresh в `HttpOnly Secure` cookie, не в `localStorage`.

## Код

**Native code (`native-code-review`)** — C/C++/Rust memory safety:
- Классы: OOB write/read · integer overflow/underflow/truncation/sign confusion · unit и representation confusion · UAF/double free/dangling · format strings · uninitialized memory · type confusion · races/TOCTOU · NULL/invalid
    pointer · секреты в памяти · Rust unsafe hot spots.
- Порядок: кто поставляет байты (сеть pre/post-auth, файл, IPC, env/argv) → карта поверхности (`recv`, `read`, `fread`, `mmap`, `parse_*`, `decode_*`, `unpack_*`, FFI: `extern "C"`, `bindgen`, `cxx`, JNI) → охота по классам → Rust
    soundness.
- Rust: у каждого `unsafe` — `// SAFETY:` с инвариантом; `pub fn` без `unsafe` обязан быть sound для любого входа; модуль = граница безопасности; хот-споты `Vec::set_len`, `slice::from_raw_parts`, `MaybeUninit::assume_init`,
    `mem::transmute`, `Send`/`Sync` impl.
- Секреты в памяти: `memset` перед `free` — dead store (CWE-14, компилятор вырежет); нет wipe вообще — CWE-226; в Rust `zeroize` (`Zeroize`, `ZeroizeOnDrop`, `Zeroizing<T>`); core dumps (`prctl(PR_SET_DUMPABLE, 0)`, `RLIMIT_CORE`),
    `madvise(MADV_DONTDUMP)`.
- Подтверждение (с согласия): ASan/UBSan харнесс, `cargo +nightly miri test`, `cargo geiger`, `checksec`; бинарная закалка по OpenSSF Compiler Options Hardening Guide.
- Оценка: OOB write/UAF с контролем длины или содержимого до аутентификации — верх шкалы; OOB/uninit read, отдающий память наружу — по тому, что в ней может лежать (ключи, указатели); только крэш (NULL, assert, panic) — доступность.

**Variant analysis (`variant-analysis`)**: от подтверждённой находки — «та же ошибка на других синках» (update/delete, export/download/webhook-replay), «на других API» (raw SQL, ORM, GraphQL resolver, server action, queue worker),
    «на других входах» (body, query, header, path в JSON), «та же защита в других формах». Правило пишется с тестами: `// ruleid: <id>` / `// ok: <id>`, позитивы (оригинал + каждый вариант), негативы (исправленный сосед, guard в
    каждой форме, значение из доверенного источника вроде `req.user.id`), `todoruleid:`/`todook:` для слепых зон. `semgrep --test`, `--validate`; CodeQL — `database create`, `test run`; каждый хит получает собственный трейс
    (совпадение с правилом — не трейс). Автофикса без ревью и правила, переписывающего код в CI, — нет.

**Fuzzing (`fuzzing-harness`)**: харнесс детерминированный (без часов/рандома/потоков), быстрый (тысячи исполнений/с, без I/O, `-max_len`), честный к ожидаемым ошибкам, соблюдающий контракт API; сиды — `fuzz/corpus/<target>/` или
    `f.Add(...)`, словари для текстовых/теговых форматов, `-merge=1` / `cargo fuzz cmin` для минимизации корпуса. Санитайзеры: ASan+UBSan (`-fsanitize=fuzzer,address,undefined`), MSan, TSan, `cargo-fuzz`, Go native, Atheris,
    Jazzer.js; таймауты и лимит памяти; крэши в `security-audit/fuzz/crashes/`. Триаж: write-примитивы памяти — потенциально high; OOB read — раскрытие/крэш; panic/assert/OOM/timeout — доступность; property/differential — то, что
    защищал инвариант (обход allow-list). Регрессии: `testdata/fuzz/` (Go), `fuzz/regressions/<target>/`, `@example(...)` (Hypothesis), `examples` (fast-check). Запрещено: сеть/реальные БД/платные API из харнесса, продовые данные и
    живые креды в корпусе.

**Vuln research (`vuln-research`)**: канонические источники — NVD, вендорский advisory (точнее всех по версиям), GitHub Security Advisory, CISA KEV (если есть — эксплуатируется, патч к due date). Подтверждение версий — patch-
    коммит + `git tag --contains <commit>`, для закрытого кода — только advisory. **Reachability**: reachable direct → высший приоритет; reachable indirect (через зависимость) → высокий; not reachable (другой модуль/entry
    point/runtime) → низкий, но патч всё равно; unknown → документировать и патчить. PoC/эксплуатация: поиск `CVE-YYYY-NNNNN` на GitHub, Exploit-DB, CISA KEV, рассылки вендора. Решение: патч (или `overrides`/`resolutions` для
    транзитивных), отключение фичи, WAF/proxy-фильтр как временная мера; закрытие цикла — проверить, что пропатченная версия реально задеплоена (`npm ls`, lockfile). Ловушки: «fixed in vX», а vX не выпущен; тихий фикс до CVE; CVE в
    sibling-пакете (форк/монорепо); высокий CVSS при низком EPSS.

## Данные и приватность

**Privacy engineering (`privacy-engineering`)** — GDPR/CCPA:
- Классификация данных → минимизация (IP обрезать до /24 после rate-limit решения, вместо даты рождения хранить булев флаг, не хранить лишний user-agent) → lawful basis по Art 6(1): contract (b), consent (a, отзываемый, для Art 9 —
    explicit), legitimate interest (f, с документированным balancing test), legal obligation/vital interest/public task.
- Consent: user/device id + конкретная цель (маркетинг ≠ аналитика ≠ реклама) + timestamp + версия текста согласия. DSAR-конвейер: перечислить все хранилища с personal data по user id, выгрузить, отдать JSON/CSV, **верифицировать
    личность** соразмерно чувствительности.
- Вендоры: инвентарь всех интеграций, DPA на файле, минимум передаваемых данных, наличие deletion API. Breach: SIEM-детект эксфильтрации, быстрое определение объёма, containment, таймер 72 часов стартует с момента, когда **кто-то**
    в команде узнал (GDPR Art 33), а не с брифинга руководства. DPIA: DFD из `threat-modeling`, категории данных/субъектов/получателей.
- Псевдонимизация ≠ анонимизация (обратимость через linking table).

**PCI DSS (`pci-audit`)**: сначала скоуп — CDE и объём; снижение скоупа — hosted payment page, токенизация, P2PE, сегментация сети. Req 3: PAN нечитаем (AES-256 + управление ключами), CVV/CVV2/полоса/PIN **не хранить** после
    авторизации, маскирование (первые 6 + последние 4), фильтрация логов/ошибок (Sentry/Datadog) по Luhn-валидным 13–19 цифрам. Req 4: TLS ≥ 1.2, PAN не передаётся email/SMS/чатом. Req 6: 6.2 безопасная разработка (`owasp-audit`,
    `api-audit`), 6.3 уязвимости (`vuln-research`, `dependency-audit`), 6.4 WAF или годовой code review, **6.4.3 инвентарь скриптов платёжной страницы** с обоснованием и контролем целостности, 6.5 управление изменениями и очистка
    pre-prod данных. Req 7–8: default-deny, уникальные ID, MFA на весь удалённый и административный доступ (8.4.2). Req 10: логирование каждого доступа к CHD, централизация, NTP, хранение ≥ 12 месяцев (3 — мгновенно доступны).

**HIPAA (`hipaa-audit`)**: субъекты — covered entity, business associate и его субподрядчики (BAA на каждом звене); PHI/ePHI; снижение скоупа — не собирать, псевдонимизировать (внутренний псевдоним остаётся ePHI), использовать BA-
    подписанные сервисы. Administrative safeguards §164.308: risk analysis/management, назначенный Security Official, workforce security, access management, training, incident procedures, contingency plan (backup/DR/тест),
    evaluation, BAA. Physical §164.310: facility access, workstation use/security, device & media controls. Technical §164.312: (a) unique user id, break-glass, automatic logoff, encryption (addressable ≠ опционально — внедрить или
    документировать почему нет); (b) audit controls — запись и разбор активности; (c) integrity — hash/подпись критичных записей, immutable-логи; (d) аутентификация.

**Control audit (`control-audit`)** — готовность к SOC 2 Type 2 / ISO 27001 / NIST 800-53 / FedRAMP: скоуп → инвентарь контролов → evidence requests (PBC) → тестирование по репо и конфигам, остальное — запрос. `confirmed` =
    прочитанное доказательство показывает, что контроль отсутствует или не работает (напр. CC8.1: экспорт branch protection без required reviews и `enforce_admins: false`; CC6.2: 3 активных аккаунта через 30+ дней после увольнения);
    `needs_validation` = решающее доказательство у человека (напр. restore-тест в ручном ранбуке). Не подделывать и не бэкдейтить доказательства, не выбирать сэмплы в обход исключений, PII в доказательствах — только ID/счётчики. Это
    readiness, а не аудиторское заключение.

**CSF 2.0 (`csf-mapping`)**: скоуп (вся организация / продукт / окружение / регуляторный), профили Current/Target/Community, оценка Subcategory и Implementation Tiers, приоритизация (impact × likelihood × cost × dependencies),
    дорожная карта 30/90/365 дней + ежегодный пересмотр. Chronic gaps: GV.OC-04 (не названы crown-jewel системы), GV.SC (vendor risk не гейтит закупку), ID.AM-08 (нет инвентаря), ID.IM-04 (IR-план не упражнялся), PR.AA-05 (access
    review только в политике), PR.DS-01 (ключи «спросим у AWS»), DE.AE-08 (критерии объявления инцидента не определены), RS.CO-02 (матрица уведомлений в голове), RC.RP-01 (DR не тестировался). Tier 3 требует доказанных org-wide
    процессов; CSF ≠ SOC 2/ISO/FedRAMP-аудит.

## Threat modeling (`threat-modeling`)
- Четыре вопроса: что строим → что может пойти не так (STRIDE + abuse cases) → что делаем → хорошо ли сделали. Когда: новая auth-логика, платежи, multi-tenant данные, внешняя интеграция, новый сервис, значимый рефакторинг.
- DFD: Level 0 контекст, Level 1 основные процессы (обычно достаточно), Level 2 — только для самых сложных мест; элементы: external entity, process, data store, data flow, trust boundary.
- STRIDE-митигации: spoofing → короткоживущие токены/MFA/mTLS/подписанные запросы/workload identity; tampering → HMAC, подписанные cookie, WAL, immutable infra; repudiation → append-only логи в отдельном аккаунте + алерты на попытку
    подделки; information disclosure → least privilege, классификация, шифрование, DTO вместо целых записей; DoS → квоты, лимиты; elevation → проверка прав на каждом входе.
- Abuse cases (пример формулировки): «как злонамеренный клиент хочу погасить один купон 100 раз», «как конкурент хочу выкачать весь каталог», «как инсайдер с read-доступом хочу за год вытащить всю PII, не вызвав DLP».
- Решения: mitigate / transfer / accept (с обоснованием остаточного риска) / avoid.

## Инциденты, триаж и коммуникации

**Incident triage (`incident-triage`, NIST SP 800-61 Rev.3, CSF 2.0)**: классифицировать (malware / unauthorized access / exfiltration / DoS) → containment (сеть: блок IP; хост: изолировать сеть, **не выключать** — volatile memory
    это улика; аккаунт: отключить, сбросить пароли; приложение: отключить сервис) → сохранение улик (RS.AN-06/07, не менять логи и таймстемпы) → первичный анализ и скоуп (что/когда UTC/где/как обнаружено) → извлечение IOC → часы
    уведомлений (RS.CO-02/03; для вендорского брича — свой плейбук) → передача eradication (RS.MI-02), recovery (RS.MA-05, RC.RP, известные чистые точки восстановления) и lessons learned (ID.IM) с плановым post-incident review.

**Finding triage (`finding-triage`)**: пересказать находку своими словами (что/где/как эксплуатируется) → проверить «а это правда?» (нет пересечённой границы или жертва = атакующий → hardening note; нет нарушенного контроля →
    hardening note; решающий факт вне кода → needs_validation с этим фактом как blocker) → контекстная severity (интернет-фейсинг, лёгкие предусловия аутентификации, регулируемые данные) → диспозиция: Fix / Defer / Accept Risk /
    Mitigated (platform/config) / Requires major migration / False Positive / Hardening note → проверить, что текст понятен через 12 месяцев → **верифицировать фикс до закрытия**. Эскалация: Critical, pre-auth, регулируемые данные
    (PII/PCI/PHI).

**Security comms (`security-comms`)**: семь аудиторий со своими нуждами — board, exec (CEO/CFO/COO/GC), engineering leadership, отдельный инженер-исполнитель, sales/customer success, клиенты (публичное раскрытие),
    procurement/legal/compliance. Шаблоны: board-апдейт по инциденту, exec-мемо с запросом решения, customer breach disclosure (**только после legal review**; GDPR Art 33, HIPAA Breach Notification, state-законы, SEC 8-K для
    материальных инцидентов у публичных компаний), post-mortem нарратив, перевод находок аудита для инженерии, FAQ для sales. Запрещено: занижать материальный ущерб, ложно назначать виноватого, подавать accepted risk как
    исправленное; называть клиентов/PII без разрешения.

## Recon и пентест (высокоуровнево)

**Recon (`recon`)**: пассивно — `dig` (A/AAAA/MX/TXT/NS/CNAME), `dig axfr @ns-server`, сертификатная прозрачность (crt.sh) для поддоменов; активно (только с явной авторизацией) — gobuster/feroxbuster/dirsearch, vhost-enum, поиск
    `/api/`, `/v1/`, `/graphql`, `/swagger.json`; анализ. В пределах скоупа, rate-limit, логировать все команды; при признаках чужой компрометации — немедленно сообщить.

**Web pentest (`web-pentest`, OWASP WSTG/ASVS)**: 9 фаз — конфигурация и деплой (заголовки, CORS через `Origin: https://evil.com`) → identity management (self-registration, enum по дифференциальным ответам, provisioning) →
    authentication (HTTPS, политика паролей, MFA и обходы) → **authorization (самая результативная: A-объект под токеном B, 403/404 vs 200)** → сессии (токен в URL, конкурентные сессии, инвалидация после смены пароля) → input
    validation (XSS reflected/stored/DOM, SQLi boolean/time-based/UNION) → error handling (стектрейсы, схема БД, пути) → business logic (купон 100×, отрицательные суммы, out-of-order шаги) → client-side (бандл JS, CSP,
    localStorage/IndexedDB). Combined white-box + black-box: код → живой тест (точный эндпоинт и предусловие) и живой → код (аномалия задаёт приоритет чтения). Инструменты: Burp Community/Pro, OWASP ZAP. PoC — paired evidence
    (owner/non-owner, auth/unauth, payload/benign); `rejected` только при названном контроле, который fail-closed на всех путях. Скоуп строго авторизованный, свой темп (Burp Intruder 100 rps часами = DoS), реальные данные не менять.

## Соответствие «область → скиллы»
- API: `api-audit`, `owasp-audit`, `business-logic-testing`.
- CI/CD и supply-chain: `cicd-security`, `dependency-audit`, `agent-supply-chain-audit`, `secrets-audit`.
- Cloud/container/IAM: `cloud-audit`, `container-audit`, `iam-audit`.
- Код: `native-code-review`, `variant-analysis`, `fuzzing-harness`, `vuln-research`, `crypto-audit`, `mobile-audit`.
- Данные/приватность/соответствие: `privacy-engineering`, `pci-audit`, `hipaa-audit`, `control-audit`, `csf-mapping`.
- Процесс: `threat-modeling`, `incident-triage`, `finding-triage`, `security-comms`, `breach-patterns`, `scanner-pipeline`, `soc-operations`, `siem-detection`, `threat-hunting`, `log-watch`, `malware-triage`, `disk-forensics`,
    `osint-recon`, `red-team-engagement`, `security-start`, `patch-sweep`, `ai-risk-management`, `personal-opsec`, `crypto-audit`.
