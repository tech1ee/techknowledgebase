---
title: "Первые 90 дней в роли лидера"
created: 2026-01-18
modified: 2026-02-13
type: deep-dive
reading_time: 24
difficulty: 5
study_status: not_started
mastery: 0
last_reviewed:
next_review:
status: published
difficulty: intermediate
target-role: [tech-lead, em, director, vpe, cto]
teaches:
  - Структура первых 90 дней
  - Ключевые милестоуны
  - Типичные ошибки новичков
sources: [larahogan, lethain, firstround, watkins]
tags:
  - topic/leadership
  - type/deep-dive
  - level/intermediate
related:
  - "[[em-fundamentals]]"
  - "[[building-engineering-team]]"
prerequisites:
  - "[[ic-vs-management]]"
  - "[[em-fundamentals]]"
---

# Первые 90 дней в роли лидера

> **TL;DR:** Первые 90 дней определяют успех в новой роли. Структура: **Listen → Learn → Then Lead**. Первые 30 дней — слушай и учись. Следующие 30 — формируй план. Последние 30 — начинай менять.
>
> **Критическая ошибка:** Прийти с готовым планом изменений в первую неделю. "I know better" — гарантия провала.
>
> **Золотое правило:** Заработай право менять, сначала поняв что работает и почему.

---

## Теоретические основы

### Фреймворк First 90 Days (Watkins, 2003)

> **Определение:** Transition Acceleration — стратегический подход к первым месяцам в новой роли, направленный на максимально быстрое достижение «точки безубыточности» (breakeven point) — момента, когда лидер начинает приносить организации больше ценности, чем потребляет.

Michael Watkins в книге *"The First 90 Days: Proven Strategies for Getting Up to Speed Faster and Smarter"* (Harvard Business Review Press, 2003, обновлено 2013) формализовал подход к transition acceleration, который стал стандартом в corporate leadership development. Watkins выделяет ключевые принципы:

| Принцип Watkins | Описание | Применение к Engineering Leadership |
|----------------|----------|-------------------------------------|
| **Promote yourself** | Ментально принять новую роль | Перестать кодировать как IC, начать думать как лидер |
| **Accelerate learning** | Структурированное изучение организации | 1-on-1 со всеми stakeholders в первые 30 дней |
| **Match strategy to situation** | STARS: Startup/Turnaround/Accelerated Growth/Realignment/Sustaining | Определить тип ситуации: строить с нуля или улучшать? |
| **Secure early wins** | Быстрые победы для credibility | Fix a painful process, remove unnecessary meetings |
| **Negotiate success** | Согласовать expectations с боссом | Чёткий 90-day plan с metrics |
| **Build your team** | Оценить и при необходимости перестроить команду | Оценить EM/TL capabilities |

### Контекст организационной социализации

Теория организационной социализации (Van Maanen & Schein, *"Toward a Theory of Organizational Socialization"*, 1977) описывает процесс вхождения в организацию через три стадии: anticipatory socialization (до входа), encounter (первые недели), metamorphosis (адаптация). Lara Hogan адаптировала этот подход для tech-лидеров в своих *First 1-on-1 Questions*, фокусируясь на фазе encounter.

> **Breakeven Point** (Watkins, 2003) — момент в transition, когда новый лидер перестаёт быть net consumer организационных ресурсов и начинает создавать net value. Для EM этот момент наступает в среднем через 3-6 месяцев.

Andrew «Boz» Bosworth (VP Meta) предложил *"Career Cold Start Algorithm"* (2021) — подход к быстрому onboarding через систематические встречи со всеми ключевыми людьми, задавая каждому один вопрос: «Если бы ты был на моём месте, на что бы ты обратил внимание в первую очередь?». Этот метод формализует социальный аспект [[em-fundamentals|transition]], дополняя процессный фреймворк Watkins.

---

## Зачем структурировать первые 90 дней?

### Типичная ситуация

Ты получил роль Engineering Manager / Director / VP Engineering / CTO в новой компании или повышение внутри. Без структурированного подхода:

**Без структуры:**
- Тонешь в meetings без понимания контекста
- Принимаешь решения без понимания истории
- Alienate команду преждевременными изменениями
- Теряешь momentum после первых недель

**Со структурой:**
- Целенаправленное обучение
- Доверие команды через listening
- Информированные решения
- Quick wins + долгосрочная стратегия

### Статистика

| Метрика | Значение | Источник |
|---------|----------|----------|
| Новых лидеров failing в первые 18 мес | 40% | Harvard Business |
| Решения в первые 90 дней, влияющих на tenure | 70% | McKinsey |
| Время на "доказать себя" | 90 дней | Industry norm |

---

## Framework: 30-60-90 дней

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    30-60-90 DAY FRAMEWORK                                │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  DAYS 1-30: LISTEN & LEARN                                              │
│  ══════════════════════════                                             │
│  "Earn the right to have opinions"                                      │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────┐          │
│  │ □ Meet everyone (1-on-1s)                                │          │
│  │ □ Understand current state                               │          │
│  │ □ Learn history and context                              │          │
│  │ □ Identify quick wins (but don't act yet)               │          │
│  │ □ Build relationships                                    │          │
│  └──────────────────────────────────────────────────────────┘          │
│                                                                          │
│  DAYS 31-60: ASSESS & PLAN                                              │
│  ═════════════════════════                                              │
│  "Form hypotheses and validate"                                         │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────┐          │
│  │ □ Synthesize learnings                                   │          │
│  │ □ Identify key challenges                                │          │
│  │ □ Draft 90-day plan                                      │          │
│  │ □ Get feedback on plan                                   │          │
│  │ □ Execute quick wins                                     │          │
│  └──────────────────────────────────────────────────────────┘          │
│                                                                          │
│  DAYS 61-90: EXECUTE & ITERATE                                          │
│  ═════════════════════════════                                          │
│  "Start making changes"                                                 │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────┐          │
│  │ □ Implement priority changes                             │          │
│  │ □ Build on quick wins                                    │          │
│  │ □ Establish new rhythms                                  │          │
│  │ □ Set 6-month vision                                     │          │
│  │ □ Review and adjust                                      │          │
│  └──────────────────────────────────────────────────────────┘          │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Дни 1-30: Listen & Learn

### Неделя 1: Orientation

```
ЦЕЛИ НЕДЕЛИ 1:
□ Понять logistics (tools, access, processes)
□ Встретиться с manager (expectations alignment)
□ Начать 1-on-1s с direct reports
□ Понять текущие приоритеты команды
□ Не менять ничего

РАСПИСАНИЕ:
Day 1: HR onboarding, setup, meet manager
Day 2: Meet direct reports (group intro)
Day 3-5: Start 1-on-1s, observe team rituals
```

### Недели 2-4: Deep Learning

#### 1-on-1 со всеми stakeholders

```
КОГО ВСТРЕТИТЬ (в порядке приоритета):

1. Direct reports (каждый, 45-60 мин)
2. Skip-levels (твои direct reports' reports)
3. Peers (другие EM/Directors)
4. Key stakeholders (PM, Design, etc)
5. Your manager's peers
6. Cross-functional partners
```

#### Вопросы для первых 1-on-1

```
ВОПРОСЫ ДЛЯ DIRECT REPORTS:

О них:
"Расскажи о своём пути в компании"
"Над чем сейчас работаешь?"
"Что тебя мотивирует?"
"Какие у тебя career goals?"

О команде:
"Что работает хорошо в команде?"
"Что бы ты изменил, если бы мог?"
"Какие biggest challenges?"
"Кто key people, с которыми мне надо поговорить?"

Обо мне:
"Как тебе лучше получать feedback?"
"Что тебе важно в менеджере?"
"Чего ты ожидаешь от меня?"

Завершение:
"Есть что-то, что я должен знать, но возможно не догадаюсь спросить?"
```

#### Документируй наблюдения

```
ЗАВЕДИ ДОКУМЕНТ:

# 30-Day Learning Notes

## People
- [Name]: observations, concerns, strengths

## Process
- What works well
- What seems broken
- Historical context

## Technical
- Architecture overview
- Tech debt identified
- Key systems

## Culture
- Decision-making style
- Communication patterns
- Unwritten rules

## Quick Win Candidates
- Low effort, high visibility
- Don't act yet, just note
```

---

## Дни 31-60: Assess & Plan

### Синтез наблюдений

```
WEEK 5: SYNTHESIS

□ Перечитай все notes из первых 30 дней
□ Выдели patterns (что многие упоминают?)
□ Категоризируй проблемы:
  - People issues
  - Process issues
  - Technical issues
  - Cultural issues
□ Определи root causes, не symptoms
```

### Приоритизация

```
FRAMEWORK: IMPACT vs EFFORT

                 High Impact
                     │
       ┌─────────────┼─────────────┐
       │   QUICK     │    BIG      │
       │   WINS      │   BETS      │
       │  (Do first) │  (Plan)     │
       │             │             │
Low ───┼─────────────┼─────────────┼─── High
Effort │             │             │   Effort
       │   FILL      │    DON'T    │
       │   INS       │    DO       │
       │  (Maybe)    │  (Avoid)    │
       │             │             │
       └─────────────┼─────────────┘
                     │
                 Low Impact
```

### Draft 90-Day Plan

```
TEMPLATE: 90-DAY PLAN

## Context
What I learned in first 30 days

## Diagnosis
Top 3-5 challenges I see

## Strategy
My approach to addressing them

## Priorities (next 60 days)

### Quick Wins (Days 31-45)
1. [Specific action] - Expected outcome
2. [Specific action] - Expected outcome

### Medium-term (Days 46-90)
1. [Initiative] - Why important, approach
2. [Initiative] - Why important, approach

## Success Metrics
How I'll know if this is working

## Risks
What could go wrong, mitigation

## Feedback Requested
Specific questions for stakeholders
```

### Validate Plan

```
SHARE PLAN WITH:

□ Your manager: alignment, support
□ Peers: blind spots, collaboration
□ Direct reports: buy-in, reality check
□ Key stakeholders: alignment

ASK:
"Does this match what you see?"
"What am I missing?"
"Which of these would have biggest impact?"
"What concerns do you have?"
```

---

## Дни 61-90: Execute & Iterate

### Execute Quick Wins

```
QUICK WIN CRITERIA:
□ Visible improvement
□ Low risk
□ Can complete in 2-4 weeks
□ Shows you listened (addresses feedback)

EXAMPLES:
- Fix a painful process everyone complained about
- Improve a tool people hate
- Remove an unnecessary meeting
- Address a long-standing small issue
```

### Establish New Rhythms

```
IF NOT EXISTS, CONSIDER STARTING:

□ Regular 1-on-1s with all directs
□ Team meeting cadence
□ Skip-level meetings (monthly)
□ Retrospectives
□ Office hours

DON'T CHANGE EVERYTHING:
- Keep what works
- Change one thing at a time
- Explain why you're changing
```

### Set 6-Month Vision

```
BY DAY 90, HAVE:

□ Clear priorities for next quarter
□ Shared understanding with manager
□ Team aligned on direction
□ Metrics to track progress
□ Plan for your own development
```

---

## Специфика по ролям

### Engineering Manager (First EM role)

```
FOCUS AREAS:

Days 1-30:
□ Build relationship with each direct report
□ Understand current projects and deadlines
□ Learn team dynamics
□ Shadow existing processes

Days 31-60:
□ Start regular 1-on-1 rhythm
□ Identify performance issues (if any)
□ Quick win: fix one painful process
□ Start career conversations

Days 61-90:
□ Full ownership of team operations
□ First feedback cycles happening
□ Hiring plan (if needed)
□ Comfortable with delivery pace
```

### Director of Engineering

```
FOCUS AREAS:

Days 1-30:
□ Meet all EMs and understand their teams
□ Understand org structure and history
□ Meet peer Directors and stakeholders
□ Understand current strategies

Days 31-60:
□ Assess EM capabilities
□ Identify org design issues
□ Draft strategy for your area
□ Build peer relationships

Days 61-90:
□ Implement org changes (if needed)
□ Coach EMs on improvements
□ Establish reporting rhythms
□ Present strategy to leadership
```

### VP Engineering / CTO

```
FOCUS AREAS:

Days 1-30:
□ Meet all Directors and key ICs
□ Technical architecture deep dive
□ Understand board/investor expectations
□ Meet CEO, other executives

Days 31-60:
□ Assess engineering org maturity
□ Draft technology strategy
□ Identify key hires needed
□ Build executive relationships

Days 61-90:
□ Present strategy to board/leadership
□ Make key organizational decisions
□ Start hiring for critical roles
□ Establish exec-level rhythms
```

---

## Lara Hogan's First 1-on-1 Questions

Lara Hogan предлагает спрашивать в первом 1-on-1:

```
GRUMPINESS:
"What makes you grumpy?"
"How will I know when you're grumpy?"
"How can I help when you're grumpy?"

FEEDBACK:
"How do you like to receive feedback?"
"How do you like to give feedback?"

PRAISE:
"Do you prefer public or private recognition?"

WORK STYLE:
"What time of day are you most productive?"
"What's your preferred communication method?"

GOALS:
"What are your goals for the next 3-6 months?"
"What do you need from me to achieve them?"

1-ON-1 FORMAT:
"What would make these 1-on-1s most useful for you?"
```

---

## Типичные ошибки

### Ошибка 1: "Я знаю лучше" (приходишь с готовым планом)

**Как выглядит:**
День 1: "Мы будем делать по-другому, вот мой план"

**Почему проблема:**
- Не понимаешь контекст
- Alienate людей которые строили это
- Скорее всего промахнёшься

**Как исправить:**
```
Listen first. 30 дней minimum.
Даже если видишь очевидные проблемы —
сначала пойми ПОЧЕМУ они существуют.
```

### Ошибка 2: Не делать никаких изменений

**Как выглядит:**
90 дней прошло, ничего не изменилось.

**Почему проблема:**
- Теряется momentum
- Люди сомневаются в твоей способности влиять
- Проблемы копятся

**Как исправить:**
```
Quick wins важны.
К Day 60 должны быть видимые improvements,
пусть и небольшие.
```

### Ошибка 3: Игнорировать political landscape

**Как выглядит:**
Фокус только на team, игнорируешь peers и executives.

**Почему проблема:**
- Не понимаешь реальные приоритеты
- Нет support для инициатив
- Сюрпризы от stakeholders

**Как исправить:**
```
30% времени первого месяца —
на stakeholder relationships.
Понимай кто влияет на решения.
```

### Ошибка 4: Пытаться угодить всем

**Как выглядит:**
Обещаешь всем разное, избегаешь трудных решений.

**Почему проблема:**
- Нельзя выполнить все обещания
- Теряется credibility
- Приоритеты размыты

**Как исправить:**
```
Честно говори о constraints.
Лучше underpromise и overdeliver.
```

---

## Чеклист по фазам

### Day 1 Checklist

```
□ Logistics setup (laptop, access, tools)
□ Meet manager: expectations, priorities, support
□ Meet team (group): intro yourself
□ Get org chart и key contacts
□ Schedule 1-on-1s for first 2 weeks
□ Understand current deadlines/commitments
□ DON'T: announce any changes
```

### Day 30 Checklist

```
□ Met all direct reports 1-on-1 (at least once)
□ Met key stakeholders
□ Understand current projects and priorities
□ Document learnings
□ Identified quick win candidates
□ Building trust with team
□ Manager check-in: how am I doing?
```

### Day 60 Checklist

```
□ 90-day plan drafted and validated
□ At least one quick win delivered
□ Regular 1-on-1 rhythm established
□ Clear understanding of challenges
□ Key relationships building
□ Know where bodies are buried
```

### Day 90 Checklist

```
□ Initial changes implemented
□ Team sees positive momentum
□ Clear priorities for next quarter
□ Trust established with team
□ Peer relationships solid
□ Manager satisfied with progress
□ Personal development plan created
```

---

## Templates

### Template: Week 1 Schedule

```
MONDAY:
- HR onboarding (AM)
- Meet manager: expectations (PM)
- Set up tools and access

TUESDAY:
- Team meeting: introduce yourself
- Start reading documentation
- Shadow a team ritual

WEDNESDAY:
- 1-on-1: Direct report 1
- 1-on-1: Direct report 2
- Review current projects

THURSDAY:
- 1-on-1: Direct report 3
- Meet key stakeholder (PM)
- Continue documentation review

FRIDAY:
- 1-on-1: Direct report 4
- Reflection: what did I learn?
- Plan next week
```

### Template: 90-Day Readout

```
# 90-Day Summary: [Your Name]

## What I Learned

### Team Strengths
- [Strength 1]
- [Strength 2]

### Key Challenges
1. [Challenge + root cause]
2. [Challenge + root cause]

## What I've Done

### Quick Wins Delivered
1. [Win + impact]
2. [Win + impact]

### Changes Made
1. [Change + rationale]

## Where We're Going

### Priorities (Next Quarter)
1. [Priority + why]
2. [Priority + why]

### Success Metrics
- [Metric + target]

## What I Need
- [Support request]
- [Resource request]
```

---

## Связанные темы

### Prerequisites
- [[ic-vs-management]] — если это твой первый переход
- [[cto-vs-vpe]] — если senior role

### Следующие шаги
- [[one-on-one-meetings]] — главный инструмент
- [[building-engineering-team]] — если строишь команду

### Связи с другими разделами
- [[communication/active-listening]] — для первых 30 дней
- [[career-moc]] — для понимания карьерных ожиданий

---

## Источники

### Теоретические основы
| # | Источник | Тип | Что взято |
|---|----------|-----|-----------|
| 1 | Watkins M. "The First 90 Days" — Harvard Business Review Press, 2003 (upd. 2013) | Книга | STARS-модель, transition acceleration, breakeven point |
| 2 | Van Maanen J., Schein E. H. "Toward a Theory of Organizational Socialization" — Research in Org. Behavior, 1977 | Статья | Три стадии организационной социализации |
| 3 | Ibarra H. "Working Identity" — Harvard Business Press, 2003 | Книга | Теория identity shift при смене роли |

### Практические руководства
| # | Источник | Тип | Что взято |
|---|----------|-----|-----------|
| 1 | [First 30 Days in New Role](https://larahogan.me/blog/first-30-days-new-role/) | Article | Lara Hogan framework |
| 2 | [First 90 Days CTO/VPE](https://lethain.com/first-ninety-days-cto-vpe/) | Article | Senior leader focus |
| 3 | [First Round: 90 Day Plan](https://review.firstround.com) | Articles | Templates, examples |
| 4 | [A Career Cold Start Algorithm](https://boz.com/articles/career-cold-start) | Article | Meeting everyone approach |

*Исследование проведено: 2026-01-18*

---

## Связь с другими темами

**[[em-fundamentals]]** — Первые 90 дней для нового Engineering Manager — это период, когда закладываются основы всей последующей работы. Em-fundamentals описывает навыки и практики, которые EM должен освоить, а структура первых 90 дней определяет, в каком порядке и темпе это делать. Без фундамента em-fundamentals первые 90 дней будут хаотичными, а без структуры 30-60-90 дней даже хорошие навыки не приведут к успеху в новой роли.

**[[building-engineering-team]]** — Если новый лидер приходит в ситуацию, где нужно строить команду с нуля или существенно перестраивать существующую, первые 90 дней приобретают дополнительное измерение. Фаза Listen & Learn (дни 1-30) помогает понять текущее состояние команды, а фаза Execute (дни 61-90) может включать первые hiring decisions и org design изменения. Важно не торопиться с перестройкой команды до завершения фазы assessment.

## Источники и дальнейшее чтение

- **Camille Fournier, "The Manager's Path" (2017)** — Содержит практические рекомендации для каждого уровня leadership, включая конкретные шаги для первых недель в новой роли. Главы про transition помогают понять, на что обращать внимание в каждой фазе onboarding.
- **Peter Drucker, "The Effective Executive" (2006)** — Классическая работа о том, как стать эффективным руководителем. Концепции Drucker о time management, focus on contribution и making strengths productive особенно ценны в первые 90 дней, когда новый лидер должен быстро определить свои приоритеты.
- **Simon Sinek, "Start with Why" (2009)** — Помогает новому лидеру сформулировать своё "зачем" при вступлении в роль. В первые 90 дней важно не только понять текущее состояние, но и начать транслировать vision — а для этого нужно ясное понимание собственных ценностей и целей.

---

---

## Проверь себя

> [!question]- Почему приходить с готовым планом изменений в первую неделю -- гарантия провала?
> Без понимания контекста, истории и причин текущего состояния изменения будут неточными и alienate людей, которые строили систему. 70% решений в первые 90 дней влияют на весь tenure. Правило: заработай право менять, сначала поняв что работает и почему.

> [!question]- Новый Director of Engineering на 45-й день не сделал ни одного изменения. Это проблема или правильный подход?
> Это уже граница. Фаза Listen & Learn -- 30 дней, потом нужны quick wins. К Day 60 должны быть видимые improvements, иначе теряется momentum и люди сомневаются в способности влиять. Баланс: не торопиться с большими изменениями, но показывать что слушал и действуешь.

> [!question]- Какие вопросы Lara Hogan рекомендует задавать на первом 1-on-1 и почему они эффективны?
> Grumpiness (что делает grumpy, как узнать, как помочь), Feedback (формат получения/дачи), Praise (public vs private), Work style (продуктивное время, preferred communication), Goals (3-6 месяцев). Эффективны потому что показывают заботу о человеке как личности и создают основу для personalized management.

---

## Ключевые карточки

Какова структура 30-60-90 дней?
?
Days 1-30: Listen & Learn (meet everyone, understand context, identify quick wins). Days 31-60: Assess & Plan (synthesize, prioritize, draft plan, validate). Days 61-90: Execute & Iterate (implement changes, establish rhythms, set 6-month vision).

Какой % новых лидеров fail в первые 18 месяцев?
?
40% (Harvard Business). 70% решений в первые 90 дней влияют на весь tenure (McKinsey). Поэтому структурированный подход к первым 90 дням -- не опция, а необходимость.

Чем отличаются первые 90 дней EM от VP Engineering?
?
EM фокусируется на direct reports (relationship building, 1-on-1 rhythm, team dynamics). VP/CTO фокусируется на Directors, key ICs, technical architecture deep dive, board/investor expectations и executive relationships. Масштаб и stakeholders принципиально различаются.

Что такое Impact vs Effort framework для приоритизации?
?
Матрица 2x2: Quick Wins (high impact, low effort -- делай первыми), Big Bets (high impact, high effort -- планируй), Fill Ins (low impact, low effort -- может быть), Don't Do (low impact, high effort -- избегай).

---

## Куда дальше

| Направление | Куда | Зачем |
|-------------|------|-------|
| Следующий шаг | [[one-on-one-meetings]] | Главный инструмент для первых 30 дней |
| Углубиться | [[building-engineering-team]] | Если нужно строить команду с нуля |
| Смежная тема | [[empathetic-listening]] | Навыки слушания критичны для фазы Listen & Learn |
| Обзор | [[leadership-overview]] | Вернуться к карте раздела |

---

[[leadership-overview|← Leadership MOC]] | [[em-fundamentals|EM Fundamentals →]]
