# iOS: аудиты и диагностика (Axiom)

Источник: CharlesWiltgen/Axiom.

Скиллы `axiom-audit-*`, `axiom-analyze-*`, `axiom-build`, `axiom-fix-build`,
`axiom-resolve-spm`, `axiom-optimize-build`, `axiom-run-tests`,
`axiom-debug-tests`, `axiom-test-simulator`, `axiom-profile-performance`,
`axiom-health-check`, `axiom-modernize`, `axiom-validate-screenshots`,
`axiom-scan-security-privacy`.

## Общий протокол аудита

- 5 фаз: (1) карта архитектуры/поверхности → (2) детекторы анти-паттернов →
  (3) полнота (что *отсутствует*) → (4) кросс-ссылки и компаунды → (5) Health
  Score + Output Format.
- «Tool Use Is Mandatory»: каждый перечисленный Glob/Grep/Read выполняется;
  паттерны не сворачивать в один мега-regex; вывод из памяти запрещён.
- Исключения из скана: `*Tests.swift`, `*Previews.swift`, `*/Pods/*`,
  `*/Carthage/*`, `*/.build/*`, `*/DerivedData/*`, `*/scratch/*`, `*/docs/*`,
  `*/.claude/*`, `*/.claude-plugin/*`.
- Каждая находка: `[SEVERITY/CONFIDENCE] [Категория]: описание` + **File**:
  `path:line`, **Phase** (2/3/4), **Issue**, **Impact**, **Fix** (код),
  **Cross-Auditor Notes**; шкала CRITICAL/HIGH/MEDIUM/LOW × confidence.
- `grep` даёт recall, не verdict: Read контекст + список False Positives аудита.
- Output Limits: >50 находок в категории → top 10 + счёт + top 3 файла;
  >100 всего → только CRITICAL/HIGH детали.
- Выход: `# <X> Audit Results` → карта → Summary (severity и фазы) → Health
  Score → Verification Counts → Issues → Recommendations (immediate /
  short-term / long-term / Instruments).

## Health Score: имена грейдов

- memory: LEAKING / NEEDS ATTENTION / CLEAN · concurrency: NOT READY / NEEDS WORK / READY
- energy: DRAINING / WASTEFUL / EFFICIENT · networking: LEGACY / NEEDS MIGRATION / MODERN
- storage, database-schema, grdb, swiftdata, icloud: DANGEROUS / FRAGILE / SAFE
- core-data: UNSAFE / NEEDS HARDENING / PRODUCTION READY · codable: UNSAFE / HARDENING NEEDED / SAFE
- swiftui-architecture: MONOLITHIC / TANGLED / CLEAN · swiftui-layout: BROKEN / RIGID / ADAPTIVE
- swiftui-nav: BROKEN / FRAGILE / SOLID · accessibility: NON-COMPLIANT / GAPS / COMPLIANT
- camera: BROKEN / FRAGILE / RELIABLE · iap: NOT READY / NEEDS WORK / READY
- testing: UNDERTESTED / GAPS / WELL TESTED · textkit: LEGACY / MIXED / MODERN
- ux-flow: BROKEN JOURNEYS / ROUGH EDGES / SMOOTH · spritekit: UNPLAYABLE / DEGRADED / PERFORMANT
- resize: RESIZE-READY / PARTIAL / FIXED-CANVAS · touch: TOUCH-NATIVE / EMULATED / AT-RISK
- siri-ai: READY / NEEDS WORK / BLOCKED (BLOCKED важнее NEEDS WORK)
- liquid-glass: NOT ADOPTED / PARTIAL / ADOPTED (прогресс, не опасность)
- foundation-models: FRAGILE / NEEDS HARDENING / PRODUCTION-READY
- swift-perf: BOTTLENECKED / OVERHEAD / OPTIMIZED · swiftui-perf: BROKEN / JANKY / SMOOTH
- security-privacy: VULNERABLE / GAPS / HARDENED + App Store Readiness: READY / NOT READY

- Высший грейд = ни одной находки выше порога (обычно 0 CRITICAL/HIGH и нет
  открытых Phase-3 пробелов); точные формулировки у аудитов различаются —
  читать Scoring-блок скилла.
- Компаунды Phase 4 поднимают грейд независимо от числа находок.
- `not_present`/`not_exportable` у профилировщика и провалившийся/пропущенный
  аудитор в health-check не дают права называть результат чистым.

## Инструменты

- `axsym`: `crash <file> --format=standard|summary`, `--no-symbolicate`,
  `--dsym-paths`, `verify <file>`, `find-dsym <uuid>`, `triage`.
- `xcprof` (обёртка xctrace): `doctor`, `record`, `analyze --json`,
  `compare <base> <cur>`, `cleanup`; fallback `<plugin-root>/tools/xcprof`.
- `axbuild` (обёртка xcodebuild): добавляет диагностические дефолты, не чистит
  кэши; JSON ограничен 8 000 UTF-8 байт, полный отчёт — `artifacts.report`
  относительно `artifacts.run`; fallback — сохранённый stdout/stderr-лог.
- `xcproject inspect --project … --target … --configuration …`; `settings …
  --key OTHER_SWIFT_FLAGS --value-only`; fallback `npx -y -p axiom-mcp xcproject`.
- Перед каждым `xcodebuild`: `pgrep -lx xcodebuild; echo "pgrep exit=$?"` (1 = нет,
  0 = список, иное = инвентарь не удался). Возраст/число процессов не доказывают
  zombie; чужие не убивать, `killall xcodebuild` — нет. Билд не пропускать через
  `tee`/`grep`/`tail`; структура — из `.xcresult`; `failed` = null ≠ ноль.

## Краши и триаж

- Сначала `command -v axsym`; затем `<plugin-root>/tools/axsym`; затем legacy
  `.ips` (`exception.type/subtype`, `termination.code`, кадры crashed-thread).
- Коды `axsym crash`: 0 всё сматчено; 1 usage / `jetsam_report` /
  `non_fatal_resource` (смотреть `error` в stdout); 2 нет main dSYM,
  `unsupported_format`, `empty_bundle`; 3 UUID mismatch → `find-dsym <uuid>`;
  4 arch mismatch → `find-dsym --arch`; 5 тулчейн/IO; 6 таймаут atos →
  `--no-symbolicate`, проверить `xcode-select -p`; 7 main ok, прочие missing
  (норма для stripped); 8 ошибка записи; 129+ — убит сигналом (132 SIGILL,
  133 SIGTRAP, 134 SIGABRT, 136 SIGFPE, 138 SIGBUS, 139 SIGSEGV — баг Axiom;
  137 SIGKILL — вопрос к подписи бинарника).
- `pattern_tag` → первый шаг: `swift_forced_unwrap` (`!` → `guard let`);
  `swift_fatal_error` (ASI); `swift_concurrency_violation` (Combine `.sink`/делегаты
  на @MainActor); `bad_memory_access` (время жизни, weak);
  `zombie_or_heap_corruption` (Zombies/Guard Malloc); `objc_exception`/`abort`;
  `watchdog_termination` 0x8BADF00D (main заблокирован); `user_force_quit`
  0xDEADFA11 (не баг); `background_task_expired` 0xBAADCA11 (нет
  `reportNewIncomingCall` в PushKit); `data_protection_violation` 0xdead10cc (лок
  при suspend → `beginBackgroundTask` / GRDB `observesSuspensionNotifications`);
  `code_signing_killed` 0xc51bad0X = watchOS background-task kill; `jetsam_oom`
  (high-water mark, кэши, медиа); `cpu_resource_fatal`;
  `main_thread_checker_violation`; `swiftui_update_loop` (@State в body);
  `illegal_instruction` (x86_64 — Swift trap, arm64 — коррупция указателя).
- `crashed_thread.frames` с `inlined` компилированы в кадр ниже; верхний кадр —
  место падения. Jetsam (`bug_type=298`): `jetsam.killed[].reason`;
  `per-process-limit`/`vm-pageshortage` → memory-debugging; `vnode-limit`/
  `fc-thrashing` — системные; `killed` нет → ничего не заключать.
- Формат: Summary (App/OS/Arch/Pattern+confidence) → Exception → Symbolication
  (✅/❌/⚠️) → Crashed Thread (top 5–10) → Analysis → Hypothesis → Steps → dSYM.
- Триаж корпуса (`analyze-triage`): Sentry `is:unresolved&limit=100`, без
  `statsPeriod` (только пусто/24h/14d), идти по `Link: rel="next"` до конца,
  кадры развернуть (bottom-up → top-down), неглубокие — `frames_unavailable:
  true`; ASC даёт только hang/launch/disk-write, краши — Organizer-экспорт.
- `axsym triage --latest-version … --os-floor … --min-users … < corpus.jsonl`
  → `summary.flagged_noise`, `candidate_families`, `issues[]`, `clusters[]`,
  `errors[]`; exit 0 даже при пропусках.
- «Flag, never hide»: шумные issues в секцию «Deprioritized» с
  `noise_flags[].deprioritize_safety` (сортировка low → high), не удалять; ни
  одно значение safety не даёт права закрыть; standing-notes класса шума
  воспроизводить дословно.
- `cluster_confidence: low` и ключи с `|sys:` — bag'и: делить по
  `pattern_tag`/`top_frames`, не выдавать за связную семью.
- Отчёт триажа: families по users affected → Deprioritized → Skipped
  (`errors[]`) → Summary (fetched/classified/noise%/families/skipped).

## Производительность

- `xcprof doctor`: exit 0 готово, 2 — нет `xcrun xctrace` (идёт только с Xcode,
  не с Command Line Tools).
- Профилировать Release: Debug искажает тайминги; симулятор считает на CPU Mac
  и не даёт SwiftUI-данных — SwiftUI только на Mac-приложении или устройстве.
- Пресеты `record`: cpu 10 s; memory 30 s (analyze → `not_exportable`, смотреть
  в Instruments); network 20 s; energy 30 s (только iOS/iPadOS device); SwiftUI
  `--template SwiftUI` 10 s; concurrency `--instrument 'Swift Tasks' 'Swift
  Actors' 'CPU Profiler'`; full / full-ios.
- Всегда `XCPROF_TRACE_ROOT` (mktemp -d) на `record`, иначе трейс падает в
  каталог проекта; `--dry-run` для предпросмотра.
- Гейты согласия (hard rule): `--allow-launch`, `--all-processes
  --allow-all-processes` — только с явным «да»; `--max-duration` 60 s не
  поднимать без причины; `--attach` без гейта и предпочтителен.
- SwiftUI: запись до построения экрана (иначе `swiftui: partial`); окно 10 s
  (analyze 1–2 мин, лимит MCP 300 s); таймаут ≥5 мин.
- `xcprof analyze "<trace>" --json`: `summary`, `support[]`, `user_frames[]`
  (app-код), `hot_frames[]`, `hangs` (`count`, `severe`, `longest_ms`,
  `top_by_duration[]`), `main_thread`, `swiftui` (`body_updates`, `views[]`,
  `sources[]` с `fan_out`), `notes[]`; окно — `--start-ms/--end-ms`; stripped —
  `--dsym`.
- Support-статусы — «гейт честности»: `available` — репортить; `partial` — с
  пробелом; `not_exportable` — «не измеряется headless»; `not_present` — «не
  измерено», не clean, семью называть в отчёте явно.
- `xcprof compare`: `incl_pct_delta`/`self_pct_delta`, классы `changed`/`new`/
  `gone`, регрессия при `--threshold-pct` (default 5); `not_comparable` → exit
  4, `--fail-on-regression` → exit 3; одинаковый workload обязателен; `rm -rf`
  трейсов запрещён без согласия.
- Swift-перф (без SwiftUI-view файлов): `for`/`while`/`forEach`, `await` в
  цикле, value-type параметры (копии), `weak`/`[weak self]` (ARC), `any` vs
  `some`, размер struct. BOTTLENECKED: CRITICAL в hot path, actor-hop в тесном
  цикле, большие копии struct в итерации; OVERHEAD: HIGH/MEDIUM в hot path
  (лишние копии, нет `reserveCapacity`, лишний ARC); холодные пути грейд не
  снижают.
- SwiftUI-перф: file I/O и форматтеры в `body` — CRITICAL; обработка
  изображений, зависимость от целой коллекции, nav-перф, тяжёлый per-row
  state — HIGH; нет lazy-контейнера, identity churn, частые environment —
  MEDIUM; старый ObservableObject — LOW. BROKEN: CRITICAL в скролле / I/O или
  форматтер в List-cell; JANKY: прочие CRITICAL/HIGH и дорогие операции в body
  или длинный список без lazy; SMOOTH: ничего.

## Тематические аудиты: что ищут и пороги

- **concurrency**: @MainActor на UI-классах, unsafe `Task` self-capture, delegate-callback, Sendable, actor
  isolation, `[weak self]` в stored Tasks, `@concurrent`, thread-confinement. При `COMPILER DIAGNOSTICS`
  паттерны 4/5/8 берутся из компилятора (HIGH confidence), без него — LOW; блок — floor (батч скрывает
  ошибки) и одна конфигурация. READY — только сборка в Swift 6 language mode.
- **memory**: Timer без `invalidate`, block-observer token, closure-capture (`= { … self.` в multiline),
  strong delegate, view callbacks, PhotoKit без `cancelImageRequest`. Counts: timers N/M invalidated,
  observers added/removed, tasks stored/cancelled, Combine subscriptions/storage. FP: `weak delegate`,
  `[weak self]`, `repeats: false`, selector-observers, struct-self, `Set<AnyCancellable>` без strong self.
- **energy**: Timer tolerance ≥10% (MEDIUM — только нет tolerance; HIGH — работает дольше/чаще нужного;
  CRITICAL — то же при <1 s); polling вместо push и continuous location — CRITICAL; animation leaks (нет
  `value:`/`trigger:`/конечного repeat, `preferredFrameRateRange` 120) и misuse background modes — HIGH;
  сеть (радио до 10 s после запроса; батчинг, `waitsForConnectivity`) и GPU (`shouldRasterize`) — MEDIUM;
  disk I/O (запись в цикле, SQLite без WAL) — LOW; проценты батареи не оценивать (Power Profiler).
- **networking**: deprecated `SCNetworkReachability`/`CFSocket`/`NSStream`/`NSNetService`, ручной DNS,
  reachability-перед-connect, хардкод IP, блокирующие сокеты, `[weak self]` в колбэках, waiting-state.
  LEGACY: CRITICAL, blocking sockets, нет TLS для чувствительного, deprecated API — большинство сети;
  NEEDS MIGRATION: HIGH, `NWConnection` без viability/path updates, колбэк держит соединение.
- **storage**: tmp/ для невременных данных — CRITICAL; нет `isExcludedFromBackup`, `FileProtectionType`,
  неверная локация, большой payload в UserDefaults. Пороги политики (тюнятся): payload >1 MB,
  config >100 KB, defaults >10 KB, temp <1 ч, файлы >10 MB. DANGEROUS: CRITICAL или `.none`;
  FRAGILE: HIGH/MEDIUM или нет очистки при удалении.
- **swiftdata**: `@Model` не в `VersionedSchema`, many-to-many без default, fetch в `didMigrate` (нужен
  `willMigrate`), detached Task с `@Environment ModelContext`, нет `save()`, N+1, over-indexing, batch
  insert без чанков. DANGEROUS: CRITICAL или модель, отвергнутая CloudKit.
- **core-data**: миграции (ручной store без options), thread confinement (только `perform`/
  `performAndWait`), N+1, прод-риски (`try!`, удаление стора), batch size. UNSAFE: CRITICAL, ручной
  store без миграционных опций, обращение вне perform, `try!` на персистентности, удаление без охраны.
- **database-schema**: `ADD COLUMN NOT NULL` без `DEFAULT`, `DROP TABLE` по данным, `DROP COLUMN`,
  `ALTER TABLE` без идемпотентности, `INSERT OR REPLACE` ломает FK, FK без проверки сирот, выключенный
  FK enforcement, RENAME без миграции, batch insert вне транзакции, нет `IF NOT EXISTS`.
- **grdb-performance**: SQL-интерполяция (CRITICAL), индекс под FK в raw SQL, нет `PRAGMA optimize`,
  journal mode не WAL для app-group БД (CRITICAL), нет `observesSuspensionNotifications`,
  `databaseSelection` как stored property, legacy `Record`, `INSERT OR REPLACE` как upsert,
  observation на `WITHOUT ROWID`.
- **icloud**: `NSFileCoordinator` на ubiquitous I/O, обработка `CKError`, entitlement/availability,
  неподдерживаемые SwiftData+CloudKit фичи, conflict resolution, legacy CloudKit, батч `CKSyncEngine`
  > **250 записей (saves+deletes)** → `limitExceeded` (failable `RecordZoneChangeBatch(pendingChanges:
  recordProvider:)`), персист `CKAsset.ExportedAssetID` (только устройство, дни).
- **swiftui-architecture**: логика в `body` — HIGH; async-границы; property wrapper misuse; God ViewModel
  (>20 stored properties или смешение доменов) — MEDIUM; тестируемость. MONOLITHIC: CRITICAL или логика
  размазана по вью без model-слоя; TANGLED: HIGH, логика в любом body, модель тянет SwiftUI (`Color`).
- **swiftui-layout**: `GeometryReader` в стеках без `.frame()`, `UIScreen`/orientation API,
  `UIRequiresFullScreen` — CRITICAL; size class как прокси ориентации, условные HStack/VStack,
  `ignoresSafeArea` на интерактиве — HIGH; фреймы >300 pt, не-lazy ForEach — MEDIUM. Опорные ширины
  375 pt и 320 pt (Display Zoom). BROKEN: CRITICAL или клип; RIGID: HIGH или риск клипа; если всё
  растягивается само — ADAPTIVE.
- **swiftui-nav**: deep-link gaps — CRITICAL; нет `NavigationPath`, type-safety, state restoration —
  HIGH; неверный контейнер, deprecated API — MEDIUM/LOW. BROKEN: CRITICAL, коллизия типов или
  незарегистрированный destination; FRAGILE: HIGH или deprecated API; SOLID: ничего.
- **accessibility**: VoiceOver label (CRITICAL в common task, HIGH иначе), Dynamic Type (`.system(size:)`
  без `@ScaledMetric`, шрифт без `UIFontMetrics`/`relativeTo:`), layout scaling, контраст 4.5:1
  (крупный 3:1), touch target 44×44 pt iOS/iPadOS/watchOS, 28×28 macOS, 60 visionOS, 66 tvOS,
  reduce motion, клавиатура. Common task = то, за чем приходят, плюс первый запуск, вход, покупка,
  настройки. NON-COMPLIANT: CRITICAL, несколько Level A или нелейбленный контрол в common task;
  GAPS: любое A/AA или gesture-only пути.
- **codable**: ручная склейка JSON — HIGH; `try?` глотает `DecodingError`; dict-as-payload +
  JSONSerialization; cast-цепочки; `Date` без strategy; `DateFormatter` без locale/timezone; optional
  «чтобы не падало». UNSAFE: CRITICAL, ручной JSON с user input, рассинхрон date-strategy
  encoder/decoder, silent fallback на payment/auth, `try?` без лога.
- **touch** (macOS): recognizer без terminal state, debug gesture defaults в релизе (CRITICAL), override
  mouse-обработки в control subclass, tracking loops, drag из `mouseDragged`, hover-only действия,
  hit-targets **24–36 pt** на ось, layout-branching по `touchCapabilities`.
- **textkit**: `.layoutManager` на TextKit 2-вью — silent fallback на TextKit 1 (CRITICAL/HIGH), прямой
  `NSLayoutManager`, glyph-считающие API, `NSRange` в TextKit 2, Writing Tools и `isWritingToolsActive`.
  Ориентир: attributed string ~100 KB — стойка main 100–500 ms (оценка). LEGACY: TextKit 1 в основном;
  MIXED: CRITICAL/HIGH при преимущественно TextKit 2.
- **camera**: старт сессии на главном потоке и отсутствие purpose strings — CRITICAL; deprecated
  `videoOrientation`, неполные interruption-наблюдатели — HIGH; `UIImagePickerController` для фото,
  over-request доступа, `.quality`-приоритет, неверная AVAudioSession category, синхронная загрузка на main.
- **ux-flow**: dead-end views и dismiss traps — CRITICAL; buried CTA, promise-scope mismatch, deep-link
  dead ends, нет empty/loading/error, a11y dead ends — HIGH; onboarding >5 экранов, broken data paths,
  platform parity — MEDIUM.
- **resize**: app-delegate-only lifecycle (CRITICAL, launch-blocking), `UIScreen.main`,
  `UIRequiresFullScreen`, orientation-derived layout, deprecated orientation API, кэш geometry, хардкод
  размеров устройств, GPU без resize, fixed-canvas SpriteKit, indirect-input (Mirroring, iPhone Duo).
- **liquid-glass**: миграция со старых blur/material, toolbar-модернизация, контейнеры без glass,
  search-паттерны, glass-on-glass, `.interactive()` на кастомных контролах, hand-pinned bars поверх
  скролла, `UIDesignRequiresCompatibility`.
- **iap**: `transaction.finish()`, `VerificationResult` (`.verified`/`payloadValue`, не
  `unsafePayloadValue`/`.unverified`), `Transaction.updates` listener (или `SKPaymentTransactionObserver`),
  restore (`AppStore.sync()`), централизованные покупки, `.storekit`-файл, `appAccountToken`, статус
  подписки, loot-box odds, terms, promoted-purchase handler, IAP-тесты. NOT READY: нет finish/listener/
  verification/restore.
- **foundation-models**: нет availability-проверки перед `LanguageModelSession` (CRITICAL), конкурентные
  запросы на одной сессии, ручной парсинг JSON модели, нет catch на context-size и `guardrailViolation`,
  пересоздание сессии в multi-turn, нет streaming, нет `@Guide`/`@Generable`, нет fallback UI, нет
  eval-сьюта/некалиброванный judge. PRODUCTION-READY — только реальная eval-метрика под порогом.
- **siri-ai**: tool-metadata, entity readable/findable, регистрация зависимостей при cold launch
  (CRITICAL), undeclared result, generic-ошибки, irreversible work до re-run, донат внутри `perform()`,
  открытие URL из `perform()`, стабильность identifier/AppEnum, sensitive properties, валидность
  `Skills.skillsbundle`, version gating.
- **spritekit**: битмаски контактов (CRITICAL), draw-call waste, накопление нод, утечки actions, путаница
  координат, `isUserInteractionEnabled` у кастомных нод, нет pooling, debug-оверлеи в release.
- **security-privacy**: хардкод ключей (CRITICAL), нет Privacy Manifest (rejection), токены вне
  Keychain, HTTP/ATS, чувствительное в логах, ATT без usage description, SSL pinning. Чек-лист
  манифеста: UserDefaults, FileTimestamp, SystemBootTime, DiskSpace, ActiveKeyboards → OK/MISSING/N/A.

## Тесты

- `audit-testing` категории: (1) flaky — `sleep(`, `Thread.sleep`, `usleep`,
  `static var`/`class var` и `static let` с мутабельным классом/Mutex,
  order-dependent тесты, ungrounded AI-eval gate (`.evaluates` без
  `samplingMode: .greedy`, порог без `computeStandardDeviation`, гейт на
  `ModelJudgeEvaluator`, нет `.enabled(if: SystemLanguageModel.default.isAvailable)`
  → агрегат `-1`); (2) скорость — Host Application, `@testable import` в
  app-таргете, unit-тесты в UI-таргете; (3) миграция на Swift Testing
  (`@Test(arguments:)`); (4) Swift 6 — `XCTestCase` при
  `SWIFT_DEFAULT_ACTOR_ISOLATION = MainActor` (`nonisolated final class`),
  нет `@MainActor` у UI-тестов; (5) качество — без ассертов, `setUp()` >20
  строк, force unwrap вне fixtures. UNDERTESTED: auth/payment/persistence без
  ассертов или <~40% покрытия; GAPS: любая критическая находка или flaky;
  WELL TESTED: ничего.
- `analyze-test-failures` (Swift Testing): `await confirmation`, `@MainActor`,
  общее мутабельное состояние в `@Suite`, `Task.sleep`, `.serialized`,
  тест-краши (`.ips`), `#expect` с `Date()`. CRITICAL — «точно упадёт»; HIGH —
  параллельные прогоны; MEDIUM — тайминг; LOW — locale/`Date()`.
- `run-tests`: `xcodebuild -list -json`; `xcodebuild test -scheme <S>
  -destination "platform=iOS Simulator,id=$BOOTED_UDID" -only-testing:"<TARGET>/
  <Class>/<method>" -resultBundlePath "$RUN_DIR/result.xcresult"
  -enableCodeCoverage YES`; свой `mktemp -d` на прогон (xcresult не
  перезаписывается); без `-only-testing` идёт весь сьют; `.xcworkspace` →
  `-workspace` везде.
- Разбор: `xcrun xcresulttool get test-results summary` (result, counts,
  testFailures[]), `get test-results tests` (nodeIdentifier + result),
  `test-details --test-id`, `export attachments --test-id` (новый каталог на
  тест: повторный экспорт оставляет старый manifest), `export coverage`,
  `get log --type console` (для UI-тестов «No console log available» → лог из
  `simctl spawn … log show --start …`).
- Артефакты UI-теста (Xcode 27.3): `.mp4`, `App UI hierarchy for …` и
  `Debug description for …` (`.txt`), скриншота нет; `.heic` → `sips -s format jpeg`.
- `debug-tests`: 7 фаз — прогон → доказательства → анализ (краш? паттерн?
  element-not-found?) → фиксы (Element Not Found / Timeout / Not Hittable / Race
  Condition) → применение → верификация → отчёт. Первый booted-симулятор не брать.
- `test-simulator`: `simctl io screenshot`, `recordVideo` (ждать «Recording
  started», SIGINT и финализацию), `location set|clear`, `push`, `privacy
  grant|revoke|reset`, `openurl`, `launch|terminate|install`, status bar
  (`simctl status_bar clear` → `override` → `list`; `devicectl … statusBar
  preset screenshot`), биометрия только `devicectl device settings|simulate
  biometrics` (`--success`/`--failure`, не `--match`), `orientation set`,
  `sendMemoryWarning`, `listapps`, `get_app_container`, `appinfo`, `diagnose
  --no-archive`, `clone`, `keychain add-root-cert`, conditioning через
  in-process `ThrottlingURLProtocol` (без `sudo dnctl/pfctl`).
- Детект краша: `touch $HOME/.axiom-run-start`, затем `find
  ~/Library/Logs/DiagnosticReports -name '<Executable>-[0-9][0-9][0-9][0-9]-*.ips'
  -newer <mark>`; сверять `pid` запуска (иначе «unattributed»); репорт пишется
  ~5.7 s после смерти процесса, поллить до 30 s.

## Сборка, SPM, оптимизация

- `axiom-build` — маршрутизация: environment-first (xcode-debugging),
  build-performance, spm-conflict-resolver, security/privacy, modernize,
  build-fixer, build-optimizer, testflight-triage, crash-analyzer, metrickit-ref,
  hang-diagnostics, lldb, xclog-ref, code-signing.
- `fix-build` первые шаги: `ls -la | grep -E "\.xcodeproj|\.xcworkspace|
  Package\.swift"`, `pgrep -lx xcodebuild`, `du -sh
  ~/Library/Developer/Xcode/DerivedData`, `simctl list devices -j` на
  Booted/Booting/Shutting Down. Red flags «среда, не код»: «у меня работает,
  в CI нет», «вчера проходило без изменений», «старый код исполняется»,
  «иногда собирается», «симулятор завис на splash», «Unable to install app».
- Чистка адресная: `xcodebuild clean -scheme <S>`, удаление только
  `BUILD_DIR` этого проекта (из `-showBuildSettings`), `rm -rf .build/`.
  Никогда `rm -rf DerivedData/*`, `killall xcodebuild`; TERM → проверка.
- `resolve-spm`: `swift package resolve|update|show-dependencies (--format
  json)|edit|unedit`; `rm -rf .build` + resolve; кэш
  `~/Library/Caches/org.swift.swiftpm` и удаление `Package.resolved` — руками и с
  согласием; `xcodebuild -resolvePackageDependencies`; Xcode Packages → Reset
  Package Caches / Resolve Package Versions; macro/plugin — Issue navigator →
  Trust & Enable.
- `optimize-build`: Debug (`SWIFT_COMPILATION_MODE=singlefile`,
  `ONLY_ACTIVE_ARCH=YES`, `DEBUG_INFORMATION_FORMAT=dwarf`,
  `SWIFT_OPTIMIZATION_LEVEL=-Onone`, `GCC_OPTIMIZATION_LEVEL=0`), Release
  (`wholemodule`, `ONLY_ACTIVE_ARCH=NO`, `-O`), общие
  (`ENABLE_USER_SCRIPT_SANDBOXING=YES`, `COMPILATION_CACHE_ENABLE_CACHING`,
  `FUSE_BUILD_SCRIPT_PHASES` только при объявленных inputs/outputs,
  `EAGER_LINKING`). Скрипт-фаза без inputs/outputs бежит каждый билд;
  форма/линтер, переписывающий файлы в билде; скрипт во всех конфигурациях
  (dSYM/Crashlytics upload). Тайминг типов: `-Xfrontend
  -warn-long-function-bodies=100` и `-warn-long-expression-type-checking=100`
  (голый флаг без `-Xfrontend` ломает сборку), замер через
  `-debug-time-function-bodies` в отдельном `-derivedDataPath`;
  `.prebuildCommand` → `.buildCommand`; ядра — `sysctl -n hw.ncpu`. Отчёт:
  Summary → Issues → evidence (факт или declared/unverified) → fix → тип
  сборки → эффект (только измеренный) → Next Steps с протоколом замера.
- `modernize`: `ObservableObject`→`@Observable`, `@StateObject`→`@State`,
  `@ObservedObject`→property/`@Bindable`, `@EnvironmentObject`→`@Environment`
  (HIGH); `onChange(of:perform:)`→`onChange(of:initial:)`, completion →
  async/await (MEDIUM); Swift-модернизация (LOW); порядок и верификация сборкой.
- `validate-screenshots`: точные размеры ASC (1 px — отказ): Dynamic Island
  6.9/6.3, Face ID 6.5/6.1, Home Button 5.5/4.7, iPhone Duo inner/outer,
  iPad 13/11/10.5, Mac 1280×800…2880×1800, Apple TV, Vision Pro, Watch;
  alpha → `sips -s format jpeg`. CRITICAL — placeholder-текст, чужие
  бренды/логотипы, Android-рамы, debug-индикаторы, не то устройство; HIGH —
  «Carrier» в статус-баре, ценовые обещания, обрезанный UI, спиннеры,
  системные алерты; MEDIUM — пустые списки, нечитабельность, разнобой тем и
  ориентаций. «9:41» и маркетинговые оверлеи — FP.
- `health-check`: Phase 0 читает `DIFF SCOPE`, `COMPILER DIAGNOSTICS`,
  `EXCLUSIONS`, `USER EMPHASIS` (влияет на порядок/акценты, не на состав);
  always-run — memory, security-privacy, accessibility, swift-performance,
  modernization, codable; остальные — по grep-сигналам (`import SwiftData`,
  `LanguageModelSession`, `import StoreKit`, `import AppIntents`,
  `NSUbiquitousKeyValueStore`, `import GRDB`, `NavigationStack`, `FileManager`,
  `XCTestCase|@Test|@Suite`, `.glassEffect(`, `Screenshots/`). Отчёты целиком в
  `scratch/health-check-{area}-{date}.md`, сводка — `scratch/health-check-
  {date}.md` (`-diff-`), дедуп по `file:line` с сохранением доменов и
  максимальной severity; провал/таймаут аудитора — «не завершён», не «clean».
  Отчёт: Scope → Executive Summary (top 5) → Findings by Domain → Passed Audits
  → Summary Table (Auditor | Trigger | Findings | Breakdown | Report File).

## Критерии «готово»

- Аудит: грейд по первому подходящему условию; у находок file:line, severity,
  confidence, phase; компаунды отражены; FP перечислены.
- Краш: прочитаны `pattern_tag` и ASI, известен dSYM по образам, даны шаги и
  способ верификации фикса.
- Тесты: новый `.xcresult`, вложения упавших экспортированы, причина до правки,
  повторный прогон после; сборка — доказанный кейс (не размер кэша), адресная
  чистка, замер до/после, savings только измеренные.
- Профилирование: status каждой семьи, лидеры `user_frames`, `hangs`/
  `main_thread`, ограничения измерения (симулятор, Debug, stripped).