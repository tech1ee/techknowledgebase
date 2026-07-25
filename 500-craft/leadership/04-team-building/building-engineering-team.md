---
title: "Строительство инженерной команды"
created: 2026-01-18
modified: 2026-02-13
type: deep-dive
status: published
difficulty: intermediate
target-role: [em, director, cto, founder]
teaches:
  - team composition
  - growth stages
  - building from scratch
sources: [managers-path, elegant-puzzle, first-round-review]
tags:
  - topic/leadership
  - type/deep-dive
  - level/intermediate
related:
  - "[[hiring-engineers]]"
  - "[[em-fundamentals]]"
  - "[[team-culture]]"
  - "[[scaling-engineering-org]]"
prerequisites:
  - "[[hiring-engineers]]"
  - "[[em-fundamentals]]"
reading_time: 23
difficulty: 5
study_status: not_started
mastery: 0
last_reviewed:
next_review:
---

# Строительство инженерной команды

> **TL;DR:** Команда — не коллекция инженеров, а система с emergent properties. Оптимальный размер: 5-8 человек. Разнообразие (skills, experience, perspectives) важнее однородности. First hires определяют culture надолго. Building ≠ hiring — это creating условий для collaboration, trust и psychological safety.

---

## Теоретические основы

### Стадии развития группы (Tuckman, 1965)

> **Определение:** Group Development — процесс формирования команды из группы индивидов, проходящий через предсказуемые стадии с различной динамикой, продуктивностью и потребностью в лидерстве.

Bruce Tuckman в статье *"Developmental Sequence in Small Groups"* (Psychological Bulletin, 1965) описал четыре стадии развития группы (пятая — adjourning — добавлена в 1977):

| Стадия | Характеристика | Роль EM |
|--------|---------------|---------|
| **Forming** | Вежливость, неопределённость, зависимость от лидера | Задать direction, чёткие роли, [[onboarding]] |
| **Storming** | Конфликты, борьба за влияние, вызов authority | Facilitate конфликты, не подавлять, нормализовать |
| **Norming** | Согласие, нормы работы, cohesion | Закрепить нормы, [[team-culture]], документировать |
| **Performing** | Высокая продуктивность, autonomy, self-organizing | Delegate, убирать препятствия, stretch challenges |

### Psychological Safety (Edmondson, 1999)

Amy Edmondson в *"Psychological Safety and Learning Behavior in Work Teams"* (Administrative Science Quarterly, 1999) ввела понятие psychological safety:

> **Psychological Safety** — общее убеждение членов команды, что команда безопасна для interpersonal risk-taking: можно задавать вопросы, признавать ошибки, предлагать идеи без страха наказания или унижения.

Google Project Aristotle (2012-2015) эмпирически подтвердил, что psychological safety — **фактор #1** эффективности команды, важнее технических навыков, структуры или индивидуальных качеств. Пять факторов эффективных команд по Google:

1. **Psychological Safety** — «Могу ли я рискнуть?»
2. **Dependability** — «Могу ли я положиться на коллег?»
3. **Structure & Clarity** — «Понятны ли роли и цели?»
4. **Meaning** — «Значима ли работа лично для меня?»
5. **Impact** — «Влияет ли наша работа на что-то?»

Richard Hackman (*"Leading Teams"*, Harvard Business Press, 2002) дополнил эту модель, определив, что **60% эффективности команды** определяется ещё до начала работы — через правильный design (состав, размер, нормы), а не через coaching уже работающей команды.

---

## Зачем это нужно?

### Типичная ситуация

Стартап растёт. Нужно нанять 5 инженеров быстро. Нанимают похожих людей — "culture fit". Через год: все думают одинаково, нет diverse perspectives, senior engineers конкурируют вместо collaboration, juniors не развиваются.

**Без intentional team building:**
- Случайная композиция
- Skill gaps и redundancies
- Culture проблемы
- High turnover
- Slow delivery

**С правильным подходом:**
- Complementary skills
- Diverse perspectives
- Strong culture
- High retention
- 5x productivity

### Статистика

| Метрика | Значение | Источник |
|---------|----------|----------|
| High-performing teams vs average | 5x more productive | Google Research |
| Team diversity impact on innovation | +35% | McKinsey |
| Optimal team size | 5-8 | Amazon, research |
| First 5 hires determine culture for | 3-5 years | First Round |

---

## Модели команды

### Team Composition Framework

```
┌─────────────────────────────────────────────────────────────────┐
│              OPTIMAL TEAM COMPOSITION                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  SIZE: 5-8 people (Two-pizza rule)                              │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━          │
│  < 5: Not enough capacity, single points of failure             │
│  > 8: Communication overhead increases exponentially            │
│                                                                 │
│  SKILL MIX:                                                     │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━          │
│  ┌────────────────────────────────────────────┐                 │
│  │ 1-2 Senior (tech lead, architecture)       │                 │
│  │ 3-4 Mid (core execution)                   │                 │
│  │ 1-2 Junior (fresh perspectives, growth)    │                 │
│  └────────────────────────────────────────────┘                 │
│                                                                 │
│  ROLES COVERAGE:                                                │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━          │
│  □ Frontend specialists                                         │
│  □ Backend specialists                                          │
│  □ Full-stack generalists                                       │
│  □ Infrastructure/DevOps                                        │
│  □ Domain experts (if needed)                                   │
│                                                                 │
│  DIVERSITY DIMENSIONS:                                          │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━          │
│  • Experience level (junior to senior)                          │
│  • Background (FAANG, startups, bootcamp)                       │
│  • Thinking style (creative vs structured)                      │
│  • Demographics (gender, ethnicity, etc.)                       │
│  • Timezone (if distributed)                                    │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Team Topology Types

```
STREAM-ALIGNED TEAM
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Aligned to business stream/product.
End-to-end ownership.

Best for: Product delivery
Example: "Checkout team" owns entire checkout flow

ENABLING TEAM
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Helps other teams adopt new capabilities.
Temporary engagement.

Best for: Capability uplift
Example: "Platform team" helps teams adopt K8s

COMPLICATED SUBSYSTEM TEAM
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Owns technically complex subsystem.
Requires deep specialist knowledge.

Best for: Complex domains
Example: "ML platform" team

PLATFORM TEAM
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Provides internal services.
Treats other teams as customers.

Best for: Shared capabilities
Example: "Developer experience" team
```

---

## Stages of Team Building

### Stage Model

```
STAGE 1: FOUNDING (0-3 people)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Characteristics:
• Everyone does everything
• No formal process
• Direct communication
• Move fast

Focus:
• Ship product
• Find product-market fit
• Establish core culture

Team needs:
• Generalists
• Self-starters
• Comfortable with ambiguity

STAGE 2: GROWING (4-8 people)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Characteristics:
• Specialization emerges
• Need some process
• Communication still direct
• One team feeling

Focus:
• Scale delivery
• Establish practices
• Build culture intentionally

Team needs:
• Mix of generalists and specialists
• Some senior for mentorship
• EM (or tech lead) emerges

STAGE 3: SCALING (9-20 people)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Characteristics:
• Multiple sub-teams
• Process necessary
• Communication overhead
• Culture at risk of dilution

Focus:
• Team boundaries
• Coordination mechanisms
• Culture documentation
• Management layer

Team needs:
• Clear leadership
• Specialists by area
• Strong senior bench

STAGE 4: MATURE (20+ people)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Characteristics:
• Multiple teams
• Formal processes
• Cross-team coordination
• Culture institutionalized

Focus:
• Organizational design
• Career paths
• Scale efficiency

Team needs:
• Management hierarchy
• Staff+ engineers
• Dedicated HR/recruiting
```

---

## Пошаговый процесс

### Building from Zero (First 5 Hires)

**Шаг 1: Define Culture Foundation**
```
BEFORE FIRST HIRE, DEFINE:
□ Core values (3-5)
□ Working style (async vs sync, remote vs office)
□ Decision-making approach
□ Communication norms
□ Quality bar

Example values:
• Ownership: Own it end-to-end
• Transparency: Default to open
• Iteration: Ship fast, learn fast
• Excellence: High bar, not perfectionism
```

**Шаг 2: First Hire — Set the Tone**
```
FIRST HIRE CRITERIA:
□ Technical excellence
□ Culture setter (will attract similar)
□ Self-directed
□ Can wear many hats
□ Will challenge you constructively

⚠️ WARNING:
First hire defines culture more than
any document. Choose very carefully.
```

**Шаг 3: Build Complementary Team**
```
HIRE 2-5: Fill gaps, add diversity

AVOID: 5 copies of hire #1
DO: Complementary skills and perspectives

Example mix:
• #1: Strong backend, experienced
• #2: Strong frontend, mid-level
• #3: Full-stack, junior but high potential
• #4: Infrastructure/DevOps leaning
• #5: Senior generalist, leadership potential
```

**Шаг 4: Establish Norms Early**
```
BY HIRE #5, DOCUMENT:
□ Code review process
□ On-call expectations
□ Meeting cadence
□ Communication tools and norms
□ Definition of done
□ Incident response

"Culture is what happens when no one
is watching. Define it early."
```

### Growing an Existing Team

**Шаг 1: Assess Current State**
```
TEAM HEALTH CHECK:
□ Skill coverage (gaps?)
□ Experience distribution
□ Turnover patterns
□ Engagement signals
□ Delivery metrics
□ Team dynamics (collaboration?)
```

**Шаг 2: Identify Gaps**
```
SKILL MAP:
| Skill       | Current | Needed | Gap |
|-------------|---------|--------|-----|
| Frontend    | 2       | 3      | +1  |
| Backend     | 3       | 3      | 0   |
| DevOps      | 0       | 1      | +1  |
| Leadership  | 1       | 2      | +1  |

EXPERIENCE MAP:
| Level  | Current | Target | Gap |
|--------|---------|--------|-----|
| Junior | 3       | 2      | -1  |
| Mid    | 2       | 4      | +2  |
| Senior | 1       | 2      | +1  |
```

**Шаг 3: Plan Hiring Sequence**
```
PRIORITIZE:
1. Critical skill gaps (blocking work)
2. Leadership gaps (senior mentorship)
3. Capacity gaps (just need more people)
4. Future needs (preparing for growth)

DON'T: Hire juniors without seniors to mentor
DO: Build senior bench before scaling juniors
```

---

## Team Dynamics

### Tuckman's Stages

```
FORMING → STORMING → NORMING → PERFORMING

FORMING:
• Polite, getting to know each other
• Looking to leader for direction
• Unclear roles
• Low productivity

Manager role: Provide clear direction

STORMING:
• Conflict emerges
• Roles challenged
• Frustration normal
• Still low productivity

Manager role: Facilitate conflict resolution

NORMING:
• Norms established
• Roles clarified
• Collaboration begins
• Productivity increasing

Manager role: Reinforce positive behaviors

PERFORMING:
• High collaboration
• Self-organizing
• High productivity
• Continuous improvement

Manager role: Remove obstacles, celebrate wins
```

### Psychological Safety

```
GOOGLE'S PROJECT ARISTOTLE:
#1 predictor of team effectiveness: Psychological Safety

DEFINITION:
"Belief that one can speak up without risk of
punishment or humiliation."

SIGNS OF SAFETY:
✓ People ask questions
✓ Mistakes are discussed openly
✓ New ideas welcomed
✓ Constructive disagreement
✓ People admit "I don't know"

SIGNS OF UNSAFETY:
✗ Silence in meetings
✗ Mistakes hidden
✗ Ideas shot down
✗ Blame culture
✗ Fear of speaking up

HOW TO BUILD:
• Leader models vulnerability
• Thank people for speaking up
• Handle mistakes constructively
• Encourage dissent
• Celebrate questions
```

---

## Скрипты и Templates

### Team Charter Template

```markdown
# Team [Name] Charter

## Mission
[Why this team exists — one sentence]

## Scope
**We own:**
- [Service/feature 1]
- [Service/feature 2]

**We don't own:**
- [Out of scope]

## Team Members
| Name | Role | Skills | Timezone |
|------|------|--------|----------|
| | | | |

## Ways of Working

### Communication
- Primary: [Slack channel]
- Async by default. Sync for [what]
- Response time: [expectations]

### Meetings
| Meeting | Frequency | Who | Purpose |
|---------|-----------|-----|---------|
| Standup | Daily | All | Sync |
| Planning | Weekly | All | Sprint plan |
| Retro | Bi-weekly | All | Improve |

### Decision Making
- Technical: [How decisions made]
- Process: [How process changes happen]

### On-Call
[Rotation, expectations, escalation]

## Definition of Done
- [ ] Code reviewed
- [ ] Tests passing
- [ ] Documentation updated
- [ ] Deployed to staging
- [ ] Product sign-off

## Values
1. [Value with explanation]
2. [Value with explanation]
3. [Value with explanation]

## Success Metrics
- [Metric 1]
- [Metric 2]

---
*Last updated: [Date]*
*Team lead: [Name]*
```

### First Team Meeting Agenda

```
PURPOSE: Align new team on mission and ways of working

AGENDA (60-90 min):

1. WELCOME (10 min)
   - Introduce yourself
   - Why this team, why now

2. MISSION (15 min)
   - What we're building
   - Why it matters
   - Success looks like...

3. TEAM INTRODUCTIONS (20 min)
   Each person: background, skills, fun fact
   What they want from this team

4. WAYS OF WORKING (15 min)
   - Communication norms
   - Meeting cadence
   - Decision making
   Collaborative input welcomed

5. IMMEDIATE PRIORITIES (15 min)
   - Next 30 days
   - First milestones

6. Q&A (15 min)
   - Open discussion
   - Concerns, ideas

FOLLOW-UP:
Send summary and team charter draft for feedback
```

### Hiring Priority Matrix

```markdown
# Team [Name] Hiring Priorities

## Current Team
[List current members and roles]

## Skill Assessment
| Skill | Coverage | Urgency | Priority |
|-------|----------|---------|----------|
| Frontend | 1/3 needed | High | P0 |
| Backend | 3/3 needed | Low | - |
| DevOps | 0/1 needed | High | P0 |

## Hiring Sequence
1. **[Role]** — [Why urgent]
2. **[Role]** — [Why needed]
3. **[Role]** — [Nice to have]

## Hiring Timeline
Q1: [Role 1]
Q2: [Role 2]
Q3: [Role 3]

## Budget Status
Approved headcount: X
Current: Y
Open: Z
```

---

## Распространённые ошибки

### Ошибка 1: Hiring Clones

**Как выглядит:**
All same background, same thinking style.
"Great culture fit!" = "Thinks like us"

**Почему это проблема:**
- Groupthink
- Missed perspectives
- Less innovation
- Harder to attract diverse talent later

**Как исправить:**
```
INTENTIONAL DIVERSITY:
• Different backgrounds (FAANG, startup, bootcamp)
• Different strengths (creative vs systematic)
• Different perspectives (junior, international)

Question to ask:
"Who will challenge our assumptions?"
```

### Ошибка 2: Too Junior, Too Fast

**Как выглядит:**
Hire 5 juniors because cheaper.
One senior can mentor them all, right?

**Почему это проблема:**
- Insufficient mentorship capacity
- Quality suffers
- Senior burns out
- Juniors don't develop properly

**Как исправить:**
```
RATIO RULE:
1 senior : 2-3 mid/junior MAX

BUILD SENIOR BENCH FIRST:
1. Senior engineer
2. Mid-level
3. Junior
4. Mid-level
5. Senior (or strong mid)

Then scale with ratio maintained.
```

### Ошибка 3: No Team Identity

**Как выглядит:**
People work together but no shared identity.
Just a collection of individuals.

**Почему это проблема:**
- No collaboration beyond necessary
- Low ownership
- People leave easily
- Fragmented culture

**Как исправить:**
```
BUILD IDENTITY:
□ Clear team name and mission
□ Team rituals (not just meetings)
□ Shared wins celebrated
□ Team goals (not just individual)
□ Casual team time
```

---

## Когда применять разные подходы

### Small Team (3-5)

```
FOCUS ON:
• Generalists over specialists
• Direct communication
• Minimal process
• Strong individual contributors
• Flexible roles

SKIP:
• Formal structure
• Heavy process
• Manager/IC separation
```

### Medium Team (6-10)

```
FOCUS ON:
• Clear tech lead
• Basic processes
• Some specialization
• Defined ownership areas
• Regular rituals

ADD:
• 1-on-1s
• Planning meetings
• Documentation
```

### Large Team (10+)

```
FOCUS ON:
• Split into sub-teams
• EM needed (separate from TL)
• Cross-team coordination
• Career development
• Scalable processes

ADD:
• Multiple tech leads
• Clear team boundaries
• Formal roadmap
```

---

## Связанные темы

### Prerequisites
- [[hiring-engineers]] — how to hire
- [[em-fundamentals]] — manager role

### Следующие шаги
- [[team-culture]] — culture building
- [[team-dynamics]] — team psychology
- [[onboarding]] — welcoming new members

### Связи с другими разделами
- [[scaling-engineering-org]] — multi-team
- [[career-moc]] — growth paths

---

## Источники

### Теоретические основы
| # | Источник | Тип | Что взято |
|---|----------|-----|-----------|
| 1 | Tuckman B. "Developmental Sequence in Small Groups" — Psychological Bulletin, 1965 | Статья | Четыре стадии развития группы |
| 2 | Edmondson A. "Psychological Safety and Learning Behavior in Work Teams" — ASQ, 1999 | Статья | Psychological Safety |
| 3 | Hackman J. R. "Leading Teams" — Harvard Business Press, 2002 | Книга | 60% эффективности определяется design команды |
| 4 | Google "Project Aristotle" — re:Work, 2015 | Исследование | 5 факторов эффективных команд |

### Практические руководства
| # | Источник | Тип | Что взято |
|---|----------|-----|-----------|
| 1 | [Team Topologies](https://teamtopologies.com/) | Book | Team types |
| 2 | [The Manager's Path](https://www.oreilly.com/library/view/the-managers-path/9781491973882/) | Book | Team building stages |
| 3 | [An Elegant Puzzle](https://www.amazon.com/Elegant-Puzzle-Systems-Engineering-Management/dp/1732265186) | Book | Scaling teams |
| 4 | [First Round Review](https://review.firstround.com/) | Articles | First hires |

---

## Связь с другими темами

**[[hiring-engineers]]** — Hiring — первый шаг в строительстве команды. Каждый новый hire не просто заполняет позицию, а изменяет динамику всей команды. Первые 3-5 hires определяют culture на годы вперёд, поэтому hiring philosophy и criteria должны учитывать не только индивидуальные skills, но и team composition, diversity of perspectives и cultural contribution.

**[[em-fundamentals]]** — Building engineering team — это расширение фундаментальных обязанностей EM в масштабе. Если em-fundamentals описывает, как работать с существующей командой, то building team покрывает создание команды с нуля или её трансформацию. Servant leadership, psychological safety и multiplier effect — все эти принципы EM становятся особенно важными на этапе формирования команды.

**[[team-culture]]** — Культура — это emergent property команды, и она формируется осознанно или неосознанно с первого дня. Building team и building culture — параллельные процессы: нельзя построить хорошую команду без хорошей культуры, и нельзя создать культуру без правильных людей. First hires задают cultural DNA, которое потом чрезвычайно сложно изменить.

**[[scaling-engineering-org]]** — Scaling — естественное продолжение building team. Когда одна команда вырастает до 8-10 человек, возникает необходимость split и масштабирования. Принципы, заложенные при строительстве первой команды (autonomy, clear ownership, documentation culture), определяют, насколько легко будет масштабировать организацию.

## Источники и дальнейшее чтение

- **Patrick Lencioni, "The Five Dysfunctions of a Team" (2002)** — Фундаментальная модель для понимания, что делает команду эффективной. Пять уровней (trust, conflict, commitment, accountability, results) — это blueprint для строительства здоровой команды с самого начала.
- **Ed Catmull, "Creativity Inc." (2014)** — Опыт Pixar в строительстве creative teams. Catmull показывает, что правильные люди в правильной среде создают результаты, которые невозможно предсказать. "Getting the team right is the necessary precondition for getting the ideas right."
- **Camille Fournier, "The Manager's Path" (2017)** — Практическое руководство по строительству и развитию инженерных команд на каждом этапе роста, от первой команды до engineering org из сотен человек.


## Проверь себя

> [!question]- Первый найм определяет культуру
> Основатель стартапа нанял 5 инженеров с одинаковым background — все из FAANG, все backend, все senior. Через год команда страдает от groupthink. Какие конкретные изменения в hiring strategy вы бы предложили, используя Team Composition Framework? Почему diversity of perspectives важнее 'culture fit'?

> [!question]- Two-pizza rule и communication overhead
> Ваша команда выросла до 12 человек. Delivery замедлился, meetings занимают полдня, а code review backlog растёт. Используя stage model из файла, определите на какой стадии находится команда и какие конкретные шаги нужно предпринять для restructuring.

> [!question]- Team Topologies в реальности
> Компания с 30 инженерами решает создать platform team. Но stream-aligned teams жалуются, что platform team не понимает их потребности. Как Team Topologies framework объясняет правильное взаимодействие между этими типами команд? Какие interaction modes должны использоваться?

## Ключевые карточки

Какой оптимальный размер инженерной команды и почему?
?
5-8 человек (Two-pizza rule). Менее 5 — недостаточно capacity, single points of failure. Более 8 — communication overhead растёт экспоненциально (n*(n-1)/2 связей).

Какой recommended skill mix в команде по уровням?
?
1-2 Senior (tech lead, architecture), 3-4 Mid (core execution), 1-2 Junior (fresh perspectives, growth). Ratio rule: 1 senior на 2-3 mid/junior максимум.

Назови 4 типа команд по Team Topologies.
?
Stream-aligned (продуктовые, ~80%), Enabling (помогают другим командам), Complicated-subsystem (сложные подсистемы), Platform (внутренние сервисы).

Что показывает Project Aristotle как #1 фактор эффективности команды?
?
Psychological Safety — уверенность, что можно рисковать, задавать вопросы и признавать ошибки без наказания или унижения.

На сколько лет первые 5 hires определяют культуру команды?
?
На 3-5 лет (по данным First Round Review). Поэтому первый найм важнее любого culture document.

## Куда дальше

| Тип | Ссылка | Описание |
|-----|--------|----------|
| Следующий шаг | [[team-culture]] | Культура как emergent property команды |
| Углубиться | [[team-dynamics]] | Психология команды: Tuckman, конфликты |
| Смежная тема | [[microservices-vs-monolith]] | Архитектура отражает структуру команды |
| Обзор | [[leadership-overview]] | Карта раздела лидерства |

---

*Последнее обновление: 2026-02-13*
*Связано с: [[leadership-overview]]*
