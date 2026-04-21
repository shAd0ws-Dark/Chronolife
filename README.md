# ⚡ ChronoLife — Cyber-Performance Time Management System

<div align="center">

![Python](https://img.shields.io/badge/Python-3.12+-00ffff?style=for-the-badge&logo=python&logoColor=black&labelColor=0a0e17)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-ff6600?style=for-the-badge&logo=streamlit&logoColor=white&labelColor=0a0e17)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-00ffff?style=for-the-badge&logo=pydantic&logoColor=black&labelColor=0a0e17)
![License](https://img.shields.io/badge/License-MIT-00ff88?style=for-the-badge&labelColor=0a0e17)

**A production-grade expert scheduling system for the triple-constraint athlete-student-employee.**

*Built for: Bachelor Cybersecurity | Taekwondo Competitor | Part-time Employee*

</div>

---

## 🎯 What Is ChronoLife?

ChronoLife is not a calendar app. It is a **constraint-satisfaction scheduling engine** combined with a **human performance wellness system**, designed for people who operate under extreme time pressure.

It solves a genuinely hard problem: how do you arrange **40h/week school** + **5h/week elite sport** + **20h/week employment** + **6.5h/week commute** into a sustainable weekly schedule that doesn't destroy your health?

The answer involves systems thinking, not just time-blocking.

---

## 🏗️ Architecture

```
chronolife/
├── main.py                    # Streamlit SPA entry point
├── requirements.txt
├── data/
│   └── sample_profile.json    # Real user profile with computed metrics
└── engine/
    ├── __init__.py
    ├── models.py              # Pydantic v2 data models (validated, typed)
    └── scheduler.py           # Core optimization engine
```

### Core Engine Pipeline

```
SchedulerEngine.build()
│
├── 1. _build_school_blocks()       — Fixed 09:00–17:00, Mon–Fri (immutable)
├── 2. _build_taekwondo_blocks()    — Tue 18:30, Wed 19:30, Fri 19:00 (immutable)
├── 3. _build_job_blocks()          — Mon/Thu evening + Saturday (immutable)
├── 4. _inject_commutes()           — Paris triangle: La Défense ↔ P8 ↔ P18
├── 5. _inject_study_blocks()       — Chronotype-aware placement
├── 6. _inject_nutrition_blocks()   — Performance nutrition timing
├── 7. _inject_recovery_blocks()    — Post-TKD stretching, Sunday recovery
├── 8. _compute_day_loads()         — EnergyIntensityScore aggregation
├── 9. _insert_deep_recovery()      — Auto-inject if daily energy > 18
├── 10. _detect_conflicts()         — Overlap detection across all slots
└── 11. _generate_wellness_report() — Full holistic weekly analysis
```

---

## 🧠 Mental Health & Physical Performance Philosophy

This section exists because most scheduling tools treat humans like machines. ChronoLife does not.

### The Athlete-Student Paradox

High-level athletes and computer science students share a paradox: **both disciplines demand maximum cognitive and physical output**, yet they recover differently and compete for the same limited resource — time and energy.

A Taekwondo competitor preparing for a bout needs:
- **48h minimum** between high-intensity sessions (muscle glycogen replenishment)
- **Pre-session nutrition** precisely timed (90min window for complex carbohydrates)
- **Sleep architecture** protection — REM cycles are where motor patterns consolidate

A cybersecurity student needs:
- **Deep work blocks** of minimum 90 minutes (context-switching cost is devastating for complex problems)
- **Cognitive load spacing** — never study new cryptography concepts after 3h of algorithms
- **Stress inoculation** — regular low-stakes challenges (CTF) before high-stakes exams

### The EnergyIntensityScore System

Every activity in ChronoLife carries an `energy_score` from 1–10:

| Score | Level | Examples |
|-------|-------|---------|
| 1–2   | Passive | Sleep, nutrition, light walking |
| 3–4   | Low | Commute, casual reading |
| 5–6   | Moderate | Job service, standard lectures |
| 7–8   | High | Advanced algorithms, TKD technique |
| 9–10  | Maximum | Competition, CTF finals, sparring |

**Rule**: If daily energy sum exceeds **18**, the engine automatically inserts a 45-minute **Deep Recovery Block** (no screens, breathing exercises, gentle stretching). This is non-negotiable in the schedule.

### The Deep Recovery Protocol

When triggered, the Deep Recovery block prescribes:
1. **4-7-8 breathing** (4 min) — activates parasympathetic nervous system
2. **Body scan meditation** (10 min) — reduces cortisol spike from overloaded days
3. **Gentle mobility flow** (20 min) — prevents TKD-related hip flexor tightening
4. **Journaling** (11 min) — cognitive offloading before sleep

This is not optional. The science is clear: chronic cognitive overload without recovery periods leads to **decision fatigue**, **immune suppression**, and in athletes, **overtraining syndrome**.

### Sunday Is Sacred

ChronoLife enforces a protected Sunday recovery protocol:
- Light aerobic activity only (Zone 2, < 65% max HR)
- Meal prep for the week (reduces decision fatigue Mon–Fri)
- No new cognitive loading — only review, no acquisition
- Sleep extension of +60min vs weekday schedule

Research on high-performing student-athletes consistently shows that **one full recovery day produces more performance gains than an additional training day**.

### Commute Time = Dead Time? Wrong.

ChronoLife reframes the 6.5h/week Paris commute as **structured low-intensity learning time**:
- Audio cybersecurity podcasts (Darknet Diaries, Security Now)
- Language learning for technical certifications (CompTIA English)
- Flashcard review for algorithms and network protocols

At Zone 2 mental effort, commute learning doesn't drain cognitive reserves. It fills them.

---

## 🚀 Getting Started

### Prerequisites
- Python 3.12+
- pip

### Installation

```bash
# Clone the repo
git clone https://github.com/yourusername/chronolife.git
cd chronolife

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Launch
streamlit run main.py
```

The app will open at `http://localhost:8501`

---

## 🖥️ Features

| Feature | Description |
|---------|-------------|
| **Smart Scheduler** | Constraint-satisfaction engine with immutable/flexible block types |
| **Wellness Dashboard** | Recovery Score, Cognitive Load, Physical Load, Balance Score |
| **Deep Recovery Injection** | Automatic rest block insertion on overloaded days |
| **Paris Mobility Optimizer** | Commute matrix with stress factors and buffered travel times |
| **Conflict Detection** | Real-time overlap detection across all 7 days |
| **Pydantic Validation** | All data strictly validated — no silent failures |
| **Glassmorphism UI** | Cyber-Performance dark theme with pulse animations |

---

## 📊 Weekly Snapshot (Sample Profile)

```
Profile: Bachelor Cybersécurité B1 | TKD Black Belt | BK Part-time
──────────────────────────────────────────────────────────────────
School hours/week:      40h (fixed, Mon–Fri 09:00–17:00)
Taekwondo/week:          5h (Tue/Wed/Fri evenings)
Burger King/week:       20h (Mon/Thu evenings + Sat)
Commute/week:          ~6.5h (La Défense ↔ Paris 8 ↔ Paris 18)
Personal study/week:     4h (Lunch breaks + Sunday)
Recovery/week:           3h (Post-TKD + Sunday protocol)
──────────────────────────────────────────────────────────────────
Total structured:      ~78.5h / 168h available
Sleep (8h × 7):         56h
Free time remaining:   ~33.5h
```

---

## 🔒 Cybersecurity Learning Integration

This project deliberately demonstrates cybersecurity engineering principles:

- **Defense in depth**: Pydantic validators at every data layer
- **Fail-safe defaults**: Missing routes return gracefully, never crash
- **Principle of least privilege**: Each engine method has a single responsibility
- **Auditability**: Full conflict log, insertion log, wellness report

---

## 🛣️ Roadmap

- [ ] `v1.1` — Google Calendar API export (`.ics`)
- [ ] `v1.2` — RATP/Navigo API integration for real-time commute data
- [ ] `v1.3` — Competition calendar import (TKD federation feed)
- [ ] `v1.4` — PWA with push notifications for recovery alerts
- [ ] `v1.5` — HRV integration (Garmin / Apple Watch) for dynamic recovery scoring
- [ ] `v2.0` — Multi-profile support + team scheduling for training partners

---

## 📄 License

MIT License — Free to use, modify, and distribute.

---

<div align="center">

*Built with precision for athletes who code and coders who fight.*

**ChronoLife** — Because 24 hours is enough, if you architect them right.

</div>
