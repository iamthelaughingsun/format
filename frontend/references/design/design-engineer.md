# Design engineer: визуальное ремесло для любой LLM

Источник: warpirate/design-engineer.

Сжатые правила из `SKILL.md` и `references/{typography, color-systems,
cta-buttons, animations, components, layouts, responsive, accessibility}`.
Тезис источника: большинство AI-UI не *неправильные*, а *безжизненные* — правила
соблюдены, души нет. Лечится не чек-листом, а атмосферой, глубиной, уверенностью
и сдержанностью.

---

## 0. Три закона и цикл

1. **Понять до того, как строить.**
2. **Создавать атмосферу, а не только раскладку.**
3. **Проверять глазами, а не только чек-листом.**

Шесть фаз: **Understand → Metrics → Creative Direction → Skeleton → Craft →
Verify**. Метрики задаются до CSS и проверяются в конце; это отличает
«спроектировано» от «угадано».

## 1. Фаза 1 — понять

- Четыре вопроса: **что** строим · **кто** видит · **какое настроение** · **какие
  ограничения**. Не указано — инференс: пользователи, которые *сканируют*, а не
  читают; настроение «современное, премиальное, сдержанно утончённое»;
  ограничения — доступность, адаптив, перфоманс.
- Допущения — одной строкой. Не допрашивать, двигаться.

## 2. Фаза 2 — метрики до кода

| Метрика | Цель | Зачем |
|---|---|---|
| Кегль hero | ≥ 48 px десктоп, ≥ 32 px мобильный | уверенность; 36 px — шаблонный телл |
| Отступ секций | ≥ 64 px десктоп, ≥ 40 px мобильный | воздух; тесно = дёшево |
| Высота CTA | ≥ 48 px (hero ≥ 56 px) | touch + визуальный вес |
| Радиус CTA | ≥ 12 px или pill | скругление читается как «кликабельно», острые углы — 2015 |
| Ширина текста | ≤ 36 rem (576 px) | 65–75 знаков в строке |
| Контраст | ≥ 4.5:1 текст, ≥ 3:1 крупный | WCAG AA, без вариантов |
| Интерактив | hover + focus + active на 100 % кликабельного | кликабельное обязано реагировать |
| Фон | radial-градиент(ы), **никогда** плоский цвет | атмосфера |
| Карточки | glass (тёмная) или elevated (светлая), не плоские | глубина |

- **Шрифт по настроению, а не по умолчанию:** Tech/SaaS — Inter, Geist ·
  Bold/Confident — Plus Jakarta Sans · Editorial/Premium — DM Serif Display,
  Playfair + DM Sans, Inter · Friendly/Warm — DM Sans, Outfit, Nunito (одно
  семейство) · FinTech/Trust — Space Grotesk, Manrope · Minimal/Luxe —
  system-ui, Instrument Sans.
- Записать перед CSS: `headline_size`, `section_padding`, `cta_height`,
  `cta_radius`, `font_heading`, `font_body`, `mood`, `theme`.

## 3. Фаза 3 — три связывающих решения

### Цвет — атмосфера, не палитра

- Тёмная схема: `--bg-primary #09090b` (near-black, не `#000`) · `--bg-surface
  #18181b` · `--bg-raised #27272a` (поверхности **светлеют** с подъёмом) ·
  `--bg-overlay rgba(24,24,27,.8)` · текст `#fafafa` / `#a1a1aa` / `#71717a` ·
  `--border rgba(255,255,255,.08)` (не сплошной серый), strong `.15`.
- Светлая: `--bg-primary #fafafa` (тёплый off-white, **никогда** `#fff`) ·
  surface `#ffffff` · subtle `#f4f4f5` · текст `#18181b` / `#71717a` / `#a1a1aa` ·
  border `#e4e4e7`, strong `#d4d4d8`.
- Всё из **одного** бренд-цвета: шкала 50→900; `--brand` = 500, hover = 600
  (на ступень темнее), active = 700 (на две), subtle = бренд на 10 % opacity,
  glow = 15 %, ring = 40 %.
- **60-30-10:** 60 % нейтральные поверхности, 30 % surface/текст, 10 % акцент.
- Семантика (success/warning/error/info) — своими hue и мягкими фонами из той же
  системы.

### Типографика — уверенно и намеренно

- Премиум-шкала: Display 3.75 rem (60 px), 700–800, lh 1.0, tracking −0.03 em ·
  H1 3 rem, 700, 1.1, −0.025 em · H2 1.875 rem, 600, 1.2, −0.02 em · H3 1.25 rem,
  600, 1.4 · Body large 1.125 rem · Body 1 rem, 1.6 · Small 0.875 rem · Caption
  0.75 rem, 500, +0.05 em, uppercase.
- **Драма — в отношении:** самый крупный / самый мелкий ≈ 3.75:1 (60/16). Это
  главный апгрейд относительно шаблона.
- Правила пары: максимум 2 семейства; одно семейство — контрастом веса
  (800/400); serif-заголовок + sans-body = «редакционная роскошь»; два serif или
  два display рядом — никогда; проверять на реальных кеглях.
- Editorial-настроение: `h1,h2,.display` — DM Serif Display, `body` — DM Sans.

### Пространство — щедро

- Шкала 4 / 8 / 12 / 16 / 24 / 32 / 48 / 64 / 96 / 128 px: hairline · tight
  (padding чипа) · внутри элемента (input) · между связанными (поля формы) ·
  между группами · между отдельными группами · минимум между секциями ·
  стандартный padding секции · hero/footer · драматический воздух.
- При сомнении **удвоить отступ**: большинство AI ставят 48 px между секциями,
  премиум — 80–128 px.

## 4. Фаза 4 — скелет

- **Content inventory** — каждый текстовый элемент, включая empty, loading,
  error, success.
- **Layout skeleton** — колонки, навигация, размещение действия, порядок
  визуальной иерархии.
- **Component inventory** конкретно: «primary gradient CTA 56 px, secondary
  button 48 px, ghost icon button 40 px».

## 5. Фаза 5 — ремесло

- **Фон.** Плоский цвет — телл №1. Слоить ambient depth:
  `background-image: radial-gradient(ellipse 80% 50% at 50% -20%, brand/15%, transparent), radial-gradient(ellipse 60% 40% at 80% 50%, purple/8%, transparent)`
  поверх `#09090b`; на светлом — один тёплый радиальный на 4 %.
- **Карточки.** Тёмная: `rgba(255,255,255,.03)` + `backdrop-filter: blur(12px)`
  + `1px solid rgba(255,255,255,.06)`, radius 16, padding 32; hover — фон `.05`,
  бордер `.1`, `translateY(-2px)`, тень `0 8px 32px rgba(0,0,0,.3)`. Светлая:
  `#fff` + бордер `#e4e4e7` + двойная тень `0 1px 3px / 0 1px 2px` (4 % и 2 %),
  hover — `0 8px 24px .06` + `0 2px 8px .04`. Featured-карточка — градиентный
  бордер через `mask-composite: exclude`.
- **CTA — «денежная кнопка».** Primary 56 px высотой, padding 0 32, radius 14,
  вес 600, tracking −0.01 em, градиент `135deg, brand → violet`. hover —
  `translateY(-2px)` + свечение `0 8px 24px glow`; active — `translateY(0)
  scale(.98)` за 0.1 s; focus-visible — `0 0 0 3px bg, 0 0 0 5px brand`. Стрелка
  вправо на hover (`translateX(3px)`, 0.2 s). Secondary 48 px, бордер, ghost 40 px.
  Копирайт: **[глагол действия] + [ценность]**, «Start building free →», «Get your
  report», «Send message →»; никогда «Submit», «Click here», «Learn more».
- **Навигация.** Fixed, 64 px, `rgba(9,9,11,.7)` + `blur(16px) saturate(180%)`,
  нижний бордер 1 px; ссылки вторичным цветом → primary на hover.
- **Градиентный текст** — только hero-заголовок или один акцент, никогда body.
- **Зерно.** Фиксированный SVG `feTurbulence` оверлей, opacity 0.03,
  `pointer-events: none` — убирает «пластиковость» градиентов.
- **Контент.** CTA по формуле; ошибка = «что случилось + как исправить»
  («Email needs @ and a domain»); empty = объяснить + направить + кнопка (никогда
  «No data found»); social proof — конкретные числа; loading — skeleton shimmer,
  не одинокий спиннер.
- **Адаптив** mobile-first: `clamp(2.25rem, 5vw, 3.75rem)` на hero; отступы секций
  −40 % на мобильном; CTA во всю ширину, высота ≥ 48 px; nav → glass-бар, на
  мобильном — drawer; сетки 3→1, 4→2→1; брейкпоинты 640 / 768 / 1024, контейнер
  max 1280.

## 6. Движение и микровзаимодействия

- **Никогда linear** для UI. Кривые: `--ease-out: cubic-bezier(.16,1,.3,1)`
  (пружинистый выход, лучшее для входов) · `--ease-smooth: cubic-bezier(.4,0,.2,1)`
  (общее, Material) · `--ease-bounce: cubic-bezier(.34,1.56,.64,1)` (игриво,
  скупо) · `--ease-in-out: cubic-bezier(.65,0,.35,1)` (симметрично, для циклов).
- Длительности: микровзаимодействия 0.15–0.2 s · входы 0.3–0.5 s ease-out ·
  выходы 0.15–0.25 s ease-in · переходы страниц 0.3–0.4 s ease-smooth. Потолок:
  ≤ 300 ms микровзаимодействия, ≤ 500 ms входы.
- Три правила: быстро · осмысленно (каждое движение объясняет изменение) ·
  уважительно (`prefers-reduced-motion` отключает всё).
- Конкретика: hover-кнопка `translateY(-2px)` + тень-свечение · press
  `translateY(0) scale(.97)` с `transition-duration: .1s` · карточка
  `translateY(-4px)` · подчёркивание ссылки растёт по ширине 0.25 s ·
  input focus — `border-color: brand` + `box-shadow: 0 0 0 3px brand-subtle` ·
  toggle-бегунок 0.2 s · fade-up 24 px, 0.6 s ease-out, stagger 0.1 s ·
  modal/popover — `scale(.95) translateY(8px)` → 1 за 0.25 s · drawer —
  `translateX(±100%)` за 0.3 s · dropdown — 8 px сверху, 0.15 s ease.
- Scroll-reveal: IntersectionObserver, `threshold: 0.1`, `rootMargin: 0 0 -40px 0`,
  `unobserve` после срабатывания (один раз). **Анимировать только то, что ниже
  фолда** — hero виден сразу.
- Skeleton-shimmer 1.5 s infinite; pulse-точки 1.4 s с задержками 0.2/0.4 s;
  спиннер 0.6 s — скупо, предпочитать skeleton.

## 7. Состояния и интерактив

- На каждом кликабельном: hover, focus-visible, active; disabled (и почему, если
  неочевидно); loading (сохранять ширину, предотвращать двойную отправку).
- Focus-кольцо — двойной `box-shadow`: сначала цвет фона, потом бренд
  (`0 0 0 3px bg, 0 0 0 5px brand`) — работает поверх любого фона и не сдвигает
  макет, в отличие от `outline` с offset.
- Icon-only кнопка — `aria-label`; активный пункт навигации — `aria-current`.
- Модалки/поповеры: закрытие по Escape, возврат фокуса на триггер, стек
  корректный; `overscroll-behavior: contain` у скроллящихся оверлеев.
- Ошибки — рядом с причиной, сохранять введённое, предлагать retry; статусные
  сообщения — `role="status"` / `aria-live="polite"`.

## 8. Фаза 6 — верификация

- Прогнать **каждую метрику** из фазы 2 по фактическому computed-значению:
  кегль, отступ секций, высота CTA (hero ≥ 56), радиус, копирайт CTA, шрифт (не
  дефолтный Inter «случайно»), `display=swap` + preconnect, ≤ 36 rem, контраст
  (включая текст поверх градиентов), состояния на всех кликабельных, фон не
  плоский, карточки не плоские.
- **Squint-тест:** атмосфера (glow/glass/grain или плоский шаблон) · драма (hero
  доминирует, CTA требует внимания) · воздух · иерархия в 3 слоя · адаптив на
  375 / 768 / 1280 px · **PRIDE** — поставил бы в портфолио?
- Любой провал — вернуться в нужную фазу; «премиум» здесь не nice-to-have, а
  требование.

## 9. Доступность (non-negotiable)

- Контраст 4.5:1 текст / 3:1 крупный, **особенно** градиентный текст.
- Tab достаёт до всего интерактивного; фокус видим (бренд-кольцо считается).
- Семантика `<nav> <main> <section> <button>`, не div-soup; `<label for>` у
  каждого input; `alt` у каждого изображения.
- Никогда только цветом — иконка или текст. `prefers-reduced-motion` отключает
  **все** анимации. Skip-link первым элементом body.

## 10. Паттерн-библиотека (скелеты)

- **Landing:** glass sticky nav (CTA 48 px справа) · hero с ambient-фоном,
  display 60 px+, lead ≤ 32 rem, primary 56 px + secondary glass, опционально
  скриншот в glass-рамке · proof «Trusted by X,000+ teams» + grayscale-логотипы ·
  3-col glass-карточки фич с бренд-иконками · отзывы · 2–3 тарифные карточки
  (featured = градиентный бордер, toggle monthly/annual, secondary на free и
  enterprise, primary на featured) · финальный CTA на бренд-тонированном фоне ·
  footer 3–4 колонки + legal.
- **Dashboard:** сайдбар w-60 glass, сгруппированная навигация, active = бренд-фон
  tint, аватар внизу · header с хлебными крошками и действиями справа · 3–4
  метрик-карточки (крупное число + тренд + sparkline) · графики в glass ·
  таблица: hover-строка, числа вправо, zebra.
- **Form:** контейнер max-w-lg, 96 px+ сверху · карточка · заголовок 24–30 px +
  описание · label над полем, input 48 px, focus-glow, опционально ✓ · primary
  56 px справа + ghost-ссылка.
- **Pricing / Auth:** те же принципы; auth — split (бренд-арт слева, форма
  справа) или одна карточка max-w-md, «Welcome back» 24 px, toggle показа
  пароля, primary во всю ширину 56 px.

## 11. Где источник спорит с design-sense

- Шаблон и метрики `design-engineer` буквально прописывают **indigo #6366f1 →
  violet градиенты**, **Inter по умолчанию**, `backdrop-blur` на карточках и
  glassmorphism. `design-sense` (§9) перечисляет ровно это как AI-теллы
  (purple→blue градиенты, Inter на всё, glass-панели, gradients в заголовке), а
  `dark + acid accent` как рефлекс. При конфликте: **брать из
  `design-engineer` численные пороги, шкалы, длительности, кривые, состояния и
  процедуру верификации; цвет и шрифт выбирать по `design-sense`,
  `design-taste`, `tokens`.** Градиенты, glow и стекло — только если направление
  субъекта их оправдывает.
- Отдельно: правило «никогда плоско» в `design-sense` не абсолютно — там фон
  выбирается как решение (белый, тонированный, тёплый, насыщенный, тёмный), и
  плоский цвет может быть правильным. Ambient-градиент — приём, а не догма.
- «Trusted by 10,000+ teams» как образец social proof — против правила конкретных
  чисел (`design-sense`: «2,184 teams» правдоподобнее «2,000+»).
