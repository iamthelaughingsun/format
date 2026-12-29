# Reference skills

Внешняя библиотека референс-скиллов, из которой format вбирает материал. Сама библиотека живёт вне этого репозитория (`~/Workspace/reference-skills`); здесь — список upstream-репозиториев, их назначение и статус вливания, чтобы на другом устройстве склонировать их заново и продолжить.

## Как восстановить

```bash
mkdir -p ~/Workspace/reference-skills && cd ~/Workspace/reference-skills

# общие коллекции
git clone --depth 1 https://github.com/anthropics/skills.git anthropics-skills
git clone --depth 1 https://github.com/JimLiu/baoyu-skills.git baoyu-skills
git clone --depth 1 https://github.com/kepano/obsidian-skills.git kepano-obsidian-skills
git clone --depth 1 https://github.com/obsidianmd/obsidian-skills.git obsidianmd-skills
git clone --depth 1 https://github.com/obra/superpowers.git superpowers
git clone --depth 1 https://github.com/vercel-labs/agent-skills.git vercel-agent-skills

# code review
mkdir -p code-review && cd code-review
git clone --depth 1 https://github.com/avenoxai/avenoxskills.git avenoxskills
git clone --depth 1 https://github.com/awesome-skills/code-review-skill.git awesome-code-review
git clone --depth 1 https://github.com/existential-birds/beagle.git beagle
git clone --depth 1 https://github.com/mnapoli/skill-address-pr-review.git mnapoli-address-pr-review
git clone --depth 1 https://github.com/prooflinedev/skills.git prooflinedev-skills
git clone --depth 1 https://github.com/facebookresearch/secpriv-skill.git secpriv-skill
git clone --depth 1 https://github.com/SpillwaveSolutions/pr-reviewer-skill.git spillwave-pr-reviewer
git clone --depth 1 https://github.com/tag1consulting/claude-comprehensive-review.git tag1-comprehensive-review
cd ..

# frontend
mkdir -p frontend && cd frontend
git clone --depth 1 https://github.com/dickwu/apple-design-skill.git apple-design
git clone --depth 1 https://github.com/h3nryprod01/design-taste.git design-taste
git clone --depth 1 https://github.com/arvindrk/extract-design-system.git extract-design-system
git clone --depth 1 https://github.com/Leonxlnx/taste-skill.git leonxlnx-taste
git clone --depth 1 https://github.com/draftbit/mobile-taste-skill.git mobile-taste
git clone --depth 1 https://github.com/oil-oil/oil-ui.git oil-ui
git clone --depth 1 https://github.com/edisonmbli/refactoring-ui-skill.git refactoring-ui
git clone --depth 1 https://github.com/senlindesign/taste-skill.git senlindesign-taste
git clone --depth 1 https://github.com/superdesigndev/superdesign-skill.git superdesign
cd ..

# backend
mkdir -p backend/golang backend/python backend/rust
git clone --depth 1 https://github.com/cxuu/golang-skills.git backend/golang/cxuu-go-skills
git clone --depth 1 https://github.com/samber/cc-skills-golang.git backend/golang/samber-go-skills
git clone --depth 1 https://github.com/kidd256/django-rest-vim-kit.git backend/python/django-rest-kit
git clone --depth 1 https://github.com/pydantic/skills.git backend/python/pydantic-skills
git clone --depth 1 https://github.com/morganlinton/BeautifulRust.git backend/rust/beautiful-rust
git clone --depth 1 https://github.com/leonardomso/rust-skills.git backend/rust/leonardo-rust-skills
git clone --depth 1 https://github.com/ZhangHanDong/makepad-skills.git backend/rust/makepad-skills

# security
mkdir -p security && cd security
git clone --depth 1 https://github.com/mukul975/Anthropic-Cybersecurity-Skills.git anthropic-cybersecurity-skills
git clone --depth 1 https://github.com/elementalsouls/Claude-BugHunter.git claude-bughunter
git clone --depth 1 https://github.com/SnailSploit/Claude-Red.git claude-red
git clone --depth 1 https://github.com/briiirussell/cybersecurity-skills.git cybersecurity-skills
git clone --depth 1 https://github.com/zhaoxuya520/reverse-skill.git reverse-skill
```

Проверка: `find ~/Workspace/reference-skills -name SKILL.md -not -path '*/.git/*' | wc -l` → **1479**.

## Репозитории

### Общие коллекции

| Путь | Upstream | Скиллов | Статус |
|---|---|---|---|
| `anthropics-skills` | anthropics/skills | 20 | не влито |
| `baoyu-skills` | JimLiu/baoyu-skills | 23 | не влито |
| `kepano-obsidian-skills` | kepano/obsidian-skills | 7 | не влито |
| `obsidianmd-skills` | obsidianmd/obsidian-skills | 7 | не влито |
| `superpowers` | obra/superpowers | 15 | не влито |
| `vercel-agent-skills` | vercel-labs/agent-skills | 9 | не влито |

### Code review

| Путь | Upstream | Скиллов | Статус |
|---|---|---|---|
| `code-review/awesome-code-review` | awesome-skills/code-review-skill | 1 | влито в `references/review/process.md` |
| `code-review/mnapoli-address-pr-review` | mnapoli/skill-address-pr-review | 1 | влито в `references/review/pr-loop.md` |
| `code-review/spillwave-pr-reviewer` | SpillwaveSolutions/pr-reviewer-skill | 1 | влито в `references/review/pr-loop.md` |
| `code-review/tag1-comprehensive-review` | tag1consulting/claude-comprehensive-review | 1 | влито в `references/review/mechanical-checks.md` |
| `code-review/secpriv-skill` | facebookresearch/secpriv-skill | 1 | влито в `references/security/review.md` |
| `code-review/beagle` | existential-birds/beagle | 86 | частично: Rust, Go, Python, verification (см. ниже) |
| `code-review/prooflinedev-skills` | prooflinedev/skills | 8 | разобрано, не влито: продуктовые обёртки Proofline |
| `code-review/avenoxskills` | avenoxai/avenoxskills | 11 | разобрано, не влито |

Из `beagle` уже влито: `rust-best-practices`, `rust-code-review`, `rust-testing-code-review`, `axum-code-review`, `tokio-async-code-review`, `serde-code-review`, `sqlx-code-review`, `macros-code-review`, `ffi-code-review`, `review-rust`, `review-go`, `go-code-review`, `go-architect`, `go-testing-code-review`, `go-data-persistence`, `prometheus-go-code-review`, `review-python`, `fastapi-code-review`, `sqlalchemy-code-review`, `pytest-code-review`, `review-verification-protocol` (21 из 86).

### Frontend

| Путь | Upstream | Скиллов | Статус |
|---|---|---|---|
| `frontend/leonxlnx-taste` | Leonxlnx/taste-skill | 17 | не влито |
| `frontend/mobile-taste` | draftbit/mobile-taste-skill | 6 | не влито |
| `frontend/oil-ui` | oil-oil/oil-ui | 3 | не влито |
| `frontend/apple-design` | dickwu/apple-design-skill | 2 | не влито |
| `frontend/design-taste` | h3nryprod01/design-taste | 1 | не влито |
| `frontend/extract-design-system` | arvindrk/extract-design-system | 1 | не влито |
| `frontend/refactoring-ui` | edisonmbli/refactoring-ui-skill | 1 | не влито |
| `frontend/senlindesign-taste` | senlindesign/taste-skill | 1 | не влито |
| `frontend/superdesign` | superdesigndev/superdesign-skill | 1 | не влито |

### Backend

| Путь | Upstream | Скиллов | Статус |
|---|---|---|---|
| `backend/golang/samber-go-skills` | samber/cc-skills-golang | 46 | влито в `references/backend-go.md` |
| `backend/golang/cxuu-go-skills` | cxuu/golang-skills | 20 | влито в `references/backend-go.md` |
| `backend/python/pydantic-skills` | pydantic/skills | 43 | влито в `references/backend-python.md` |
| `backend/python/django-rest-kit` | kidd256/django-rest-vim-kit | 12 | влито в `references/backend-python.md` |
| `backend/rust/beautiful-rust` | morganlinton/BeautifulRust | 3 | влито в `references/backend-rust.md` |
| `backend/rust/leonardo-rust-skills` | leonardomso/rust-skills | 1 | влито в `references/backend-rust.md` |
| `backend/rust/makepad-skills` | ZhangHanDong/makepad-skills | 14 | влито в `references/backend-rust.md` |

### Security

| Путь | Upstream | Скиллов | Статус |
|---|---|---|---|
| `security/anthropic-cybersecurity-skills` | mukul975/Anthropic-Cybersecurity-Skills | 818 | не влито |
| `security/claude-bughunter` | elementalsouls/Claude-BugHunter | 88 | не влито |
| `security/claude-red` | SnailSploit/Claude-Red | 79 | не влито |
| `security/cybersecurity-skills` | briiirussell/cybersecurity-skills | 42 | не влито |
| `security/reverse-skill` | zhaoxuya520/reverse-skill | 89 | не влито |

### Mobile

| Путь | Upstream | Скиллов | Статус |
|---|---|---|---|
| `mobile/kevmoo-dash_skills` | kevmoo/dash_skills | 12 | влито в `flutter` (Apache-2.0) |
| `mobile/MADTeacher-mad-agents-skills` | MADTeacher/mad-agents-skills | 11 | влито в `flutter` (MIT) |
| `mobile/evanca-flutter-ai-rules` | evanca/flutter-ai-rules | 36 | влито в `flutter` (MIT) |

## Правила библиотеки

- Клоны не коммитятся в format: только этот список.
- Скилл считается влитым, когда его правила вошли в `references/` format (возможно, в сжатом виде), а не когда он просто просмотрен.
- Мусорные коллекции с обманчивыми именами отбрасываются: проверять фактическое содержимое (`find <repo> -name SKILL.md`), а не название репозитория.

## Влито и удалено из библиотеки

- `impulse` (github.com/iamthelaughingsun/impulse, 23 скилла) — влиты references: backend-domain (stores/events/jobs/search/scraping/caching/payments/telegram/observability/hardening-*), ai (rag/qdrant/pgvector/llm-gateway/prompts/speech/mcp-*/subagents), security (auth/authz/edge/privacy/rate-limit/secrets), devops (compose/dockerfile/k3s/ci/gitlab-ci/deploy/cert-tls/backup/incident/loadtest/decay), legacy, dependency-audit, systematic-debug, brainstorm; frontend (Vue/Nuxt канон, design-systems EN, mobile, clone, artifact); review (ai-bug-patterns, intent-reconstruction, api-misuse-resistance); documentation (project-management, wiki, md-generator). Humanizer уже был влит ранее (refs совпадали).
- `AsyrafHussin/agent-skills` — REST/API, SOLID, code-slop, technical-debt, test-slop, TS/React, Vite, state, Tailwind, a11y, SEO, testing, Playwright, git workflow, PRD, project-docs.
- `yonatangross/orchestkit` — 2 скилла: python-backend (async), security-patterns (LLM safety/PII).
- `DietrichGebert/ponytail` — ponytail core, lean-review, repo-audit, shortcut-debt.
- `andypitcher/ponytail-sec` — security-diff-pass, security-audit+triage, container-hardening.
- `Djarvur/go-ultimate` — go-policy, go-architecture, go-production-testing, go-mcp-agents.
- Скипнуты: `neondatabase/agent-skills` (вендор Neon), `Djarvur/go-ultimate` дубли (ponytail/pr-simplify/test-audit/technical-documentation), orchestkit harness-скиллы.
- `kevmoo/dash_skills` (12 скиллов, Apache-2.0) — dart-best-practices, dart-modern-features, dart-seal-type-hierarchies, dart-test-fundamentals влиты в `flutter/references/{dart,testing}.md`; doc-validation/long-lines/matcher/multiline-strings/package-maintenance/coverage/discover/profile — скип (узкие/линтер).
- `MADTeacher/mad-agents-skills` (11 скиллов, MIT) — flutter-architecture, flutter-networking, flutter-navigation, flutter-testing, flutter-adaptive-ui, flutter-animations влиты в `flutter/references/`; drift/duit/bdui/i18n/agents-md-generator — скип (вне скоупа).
- `evanca/flutter-ai-rules` (36 скиллов, MIT) — flutter-best-practices, flutter-errors, riverpod, flutter-change-notifier, accessibility, code-review, flutter-pre-caching влиты в `flutter/references/` (старый диджест `frontend/references/mobile/flutter.md` удалён); 15 Firebase-скиллов, bloc/provider/mockito/mocktail/patrol отдельными файлами, effective-dart/dart-3-updates (дубли dash_skills), inclusive-design — скип.
