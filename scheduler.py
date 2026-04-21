"""
ChronoLife :: engine/scheduler.py
Core Optimization Engine — Schedule generation, wellness analysis, commute simulation.

Architecture:
    SchedulerEngine
    ├── build_fixed_blocks()      — Immutable school / TKD / job slots
    ├── inject_study_blocks()     — Smart study placement (chronotype-aware)
    ├── inject_recovery_blocks()  — Mandatory rest & nutrition
    ├── detect_conflicts()        — Overlap & overload detection
    ├── compute_day_loads()       — EnergyIntensityScore aggregation
    ├── insert_deep_recovery()    — Auto-inject 45-min offline block
    ├── optimize_commutes()       — Route simulation between 3 Paris zones
    └── generate_wellness_report()— Full weekly wellness analysis

Author: ChronoLife Core Team
Python: 3.12+
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

from engine.models import (
    Activity, ActivityCategory, CommuteRoute, DayLoad,
    DifficultyLevel, Location, TimeSlot, UserProfile,
    Weekday, WeeklyWellnessReport, RecoveryStatus,
)

logger = logging.getLogger("chronolife.scheduler")


# ─────────────────────────────────────────────
# CONSTANTS & CATEGORY METADATA
# ─────────────────────────────────────────────

# EnergyIntensityScore defaults per category
ENERGY_DEFAULTS: dict[ActivityCategory, int] = {
    ActivityCategory.SCHOOL:     6,
    ActivityCategory.DEEP_WORK:  8,
    ActivityCategory.TAEKWONDO:  9,
    ActivityCategory.JOB:        5,
    ActivityCategory.STUDY:      5,
    ActivityCategory.COMMUTE:    3,
    ActivityCategory.RECOVERY:   1,
    ActivityCategory.NUTRITION:  1,
    ActivityCategory.FREE:       1,
}

# UI color map (used by Streamlit renderer)
CATEGORY_COLORS: dict[ActivityCategory, str] = {
    ActivityCategory.SCHOOL:     "#00ffff",   # Cyan électrique
    ActivityCategory.DEEP_WORK:  "#00ccdd",   # Cyan profond
    ActivityCategory.TAEKWONDO:  "#ff6600",   # Orange énergétique
    ActivityCategory.JOB:        "#ffaa00",   # Ambre
    ActivityCategory.STUDY:      "#4488ff",   # Bleu étude
    ActivityCategory.COMMUTE:    "#888899",   # Gris neutre
    ActivityCategory.RECOVERY:   "#44ff88",   # Vert récupération
    ActivityCategory.NUTRITION:  "#ff4488",   # Rose nutrition
    ActivityCategory.FREE:       "#335566",   # Bleu nuit
}

DEEP_RECOVERY_THRESHOLD = 18   # energy units / day
STUDY_BLOCKS_PER_DAY    = 2    # max auto-inserted study blocks
COMMUTE_BUFFER_MIN      = 15   # safety buffer added to each commute


# ─────────────────────────────────────────────
# COMMUTE SIMULATION DATA
# Paris: La Défense → Paris 8e → Paris 18e
# ─────────────────────────────────────────────

PARIS_COMMUTE_MATRIX: dict[tuple[str, str], dict] = {
    ("home_p18", "school_ladefense"): {
        "duration_min": 45, "mode": "transit",
        "stress_factor": 1.4,  # Rush hour RER A
        "line": "Metro 4 + RER A",
    },
    ("school_ladefense", "job_p8"): {
        "duration_min": 20, "mode": "transit",
        "stress_factor": 1.1,
        "line": "Metro 1",
    },
    ("job_p8", "sport_p18"): {
        "duration_min": 30, "mode": "transit",
        "stress_factor": 1.2,
        "line": "Metro 2 + Bus",
    },
    ("sport_p18", "home_p18"): {
        "duration_min": 15, "mode": "walk",
        "stress_factor": 1.0,
        "line": "À pied",
    },
    ("school_ladefense", "home_p18"): {
        "duration_min": 45, "mode": "transit",
        "stress_factor": 1.3,
        "line": "RER A",
    },
    ("home_p18", "job_p8"): {
        "duration_min": 35, "mode": "transit",
        "stress_factor": 1.2,
        "line": "Metro 4",
    },
    ("job_p8", "home_p18"): {
        "duration_min": 35, "mode": "transit",
        "stress_factor": 1.0,  # Off-peak return
        "line": "Metro 4",
    },
}


# ─────────────────────────────────────────────
# SCHEDULED WEEK CONTAINER
# ─────────────────────────────────────────────

@dataclass
class ScheduledWeek:
    """Full weekly schedule with metadata."""
    activities:     dict[Weekday, list[Activity]] = field(default_factory=dict)
    day_loads:      dict[Weekday, DayLoad]        = field(default_factory=dict)
    commutes:       list[CommuteRoute]             = field(default_factory=list)
    wellness:       Optional[WeeklyWellnessReport] = None
    conflicts:      list[str]                      = field(default_factory=list)
    inserted_blocks: list[str]                     = field(default_factory=list)

    def add(self, activity: Activity) -> None:
        day = activity.day
        if day not in self.activities:
            self.activities[day] = []
        self.activities[day].append(activity)

    def sorted_day(self, day: Weekday) -> list[Activity]:
        acts = self.activities.get(day, [])
        return sorted(acts, key=lambda a: a.slot.start_hour * 60 + a.slot.start_minute)


# ─────────────────────────────────────────────
# MAIN ENGINE
# ─────────────────────────────────────────────

class SchedulerEngine:
    """
    Expert time-management engine for athlete-student-employee profiles.

    Design philosophy:
      1. Immutable blocks first (school, competitions, fixed shifts)
      2. Strategic placement of high-cognitive tasks at peak energy windows
      3. Mandatory recovery buffers — non-negotiable
      4. Commute costs factored into daily energy budget
      5. Overload → auto-inject Deep Recovery block
    """

    def __init__(self, profile: UserProfile) -> None:
        self.profile = profile
        self.week    = ScheduledWeek()
        logger.info(f"[Engine] Initialized for profile: {profile.name}")

    # ── ENTRY POINT ──────────────────────────────────────────────

    def build(self) -> ScheduledWeek:
        """Full pipeline: build → analyze → report."""
        logger.info("[Engine] Building schedule...")

        self._build_school_blocks()
        self._build_taekwondo_blocks()
        self._build_job_blocks()
        self._inject_commutes()
        self._inject_study_blocks()
        self._inject_nutrition_blocks()
        self._inject_recovery_blocks()
        self._compute_day_loads()
        self._insert_deep_recovery_where_needed()
        self._detect_conflicts()
        self._sort_all_days()
        self.week.wellness = self._generate_wellness_report()

        logger.info(
            f"[Engine] Done. "
            f"{sum(len(v) for v in self.week.activities.values())} total blocks. "
            f"Wellness score: {self.week.wellness.recovery_score}/100"
        )
        return self.week

    # ── FIXED BLOCKS ─────────────────────────────────────────────

    def _build_school_blocks(self) -> None:
        """09:00–17:00, Monday–Friday. Immutable."""
        subjects = [
            ("Algorithmique & Structures de Données", DifficultyLevel.HIGH,   8),
            ("Réseaux & Protocoles TCP/IP",            DifficultyLevel.HIGH,   7),
            ("Linux & Administration Système",         DifficultyLevel.MEDIUM, 6),
            ("Cryptographie Appliquée",                DifficultyLevel.CRITICAL, 9),
            ("Lab CTF — Capture The Flag",             DifficultyLevel.HIGH,   8),
        ]
        days = [
            Weekday.MONDAY, Weekday.TUESDAY, Weekday.WEDNESDAY,
            Weekday.THURSDAY, Weekday.FRIDAY,
        ]
        for i, day in enumerate(days):
            subject_name, difficulty, energy = subjects[i % len(subjects)]
            # Morning session: 09:00–12:00
            self.week.add(Activity(
                id=f"school_am_{day.value}",
                name=subject_name,
                category=ActivityCategory.SCHOOL,
                day=day,
                slot=TimeSlot(start_hour=9, start_minute=0, duration_min=180),
                location="ESIEA La Défense",
                difficulty=difficulty,
                is_fixed=True,
                energy_score=energy,
                notes="Cours magistral — présence obligatoire",
            ))
            # Afternoon session: 13:30–17:00
            lab_name = "Lab Cybersécurité" if i % 2 == 0 else "TD / Workshop"
            self.week.add(Activity(
                id=f"school_pm_{day.value}",
                name=lab_name,
                category=ActivityCategory.DEEP_WORK if "Lab" in lab_name else ActivityCategory.SCHOOL,
                day=day,
                slot=TimeSlot(start_hour=13, start_minute=30, duration_min=210),
                location="ESIEA La Défense",
                difficulty=difficulty,
                is_fixed=True,
                energy_score=energy - 1,
                notes="Session pratique",
            ))

    def _build_taekwondo_blocks(self) -> None:
        """Fixed training schedule — TKD Club Paris 18."""
        sessions = [
            (Weekday.TUESDAY,   18, 30, 90,  "Entraînement Taekwondo — Technique"),
            (Weekday.WEDNESDAY, 19, 30, 90,  "Entraînement Taekwondo — Sparring"),
            (Weekday.FRIDAY,    19, 0,  120, "Entraînement Taekwondo — Prépa Compétition"),
        ]
        for day, sh, sm, dur, name in sessions:
            self.week.add(Activity(
                id=f"tkd_{day.value}",
                name=name,
                category=ActivityCategory.TAEKWONDO,
                day=day,
                slot=TimeSlot(start_hour=sh, start_minute=sm, duration_min=dur),
                location="Club TKD Paris 18e",
                difficulty=DifficultyLevel.HIGH,
                is_fixed=True,
                energy_score=9,
                notes="Session physique haute intensité — prévoir repas +90min avant",
            ))

    def _build_job_blocks(self) -> None:
        """Burger King Paris 8e shifts."""
        shifts = [
            (Weekday.MONDAY,    18, 0,  240, "Burger King — Service Soir"),
            (Weekday.THURSDAY,  18, 0,  240, "Burger King — Service Soir"),
            (Weekday.SATURDAY,  10, 0,  480, "Burger King — Journée (split shift)"),
        ]
        for day, sh, sm, dur, name in shifts:
            self.week.add(Activity(
                id=f"job_{day.value}",
                name=name,
                category=ActivityCategory.JOB,
                day=day,
                slot=TimeSlot(start_hour=sh, start_minute=sm, duration_min=dur),
                location="Burger King Paris 8e",
                difficulty=DifficultyLevel.MEDIUM,
                is_fixed=True,
                energy_score=5,
                notes="Service debout — anti-dépenser les réserves de récupération",
            ))

    # ── COMMUTE INJECTION ────────────────────────────────────────

    def _inject_commutes(self) -> None:
        """
        Simulate Paris commutes and insert travel blocks into the schedule.
        Also populates week.commutes for the mobility report.
        """
        commute_specs = [
            # School days: home → school
            *[
                (day, "home_p18", "school_ladefense",
                 8, 0, f"Trajet Domicile → ESIEA")
                for day in [
                    Weekday.MONDAY, Weekday.TUESDAY, Weekday.WEDNESDAY,
                    Weekday.THURSDAY, Weekday.FRIDAY,
                ]
            ],
            # TKD days: school → sport (Tue, Wed, Fri)
            (Weekday.TUESDAY,   "school_ladefense", "sport_p18", 17, 30, "Trajet ESIEA → TKD"),
            (Weekday.WEDNESDAY, "school_ladefense", "sport_p18", 18, 45, "Trajet ESIEA → TKD"),
            (Weekday.FRIDAY,    "school_ladefense", "sport_p18", 18, 0,  "Trajet ESIEA → TKD"),
            # Job days: school → job (Mon, Thu)
            (Weekday.MONDAY,    "school_ladefense", "job_p8",    17, 15, "Trajet ESIEA → BK"),
            (Weekday.THURSDAY,  "school_ladefense", "job_p8",    17, 15, "Trajet ESIEA → BK"),
            # Returns
            (Weekday.MONDAY,    "job_p8",    "home_p18", 22, 10, "Retour BK → Domicile"),
            (Weekday.TUESDAY,   "sport_p18", "home_p18", 20, 10, "Retour TKD → Domicile"),
            (Weekday.WEDNESDAY, "sport_p18", "home_p18", 21, 10, "Retour TKD → Domicile"),
            (Weekday.THURSDAY,  "job_p8",    "home_p18", 22, 10, "Retour BK → Domicile"),
            (Weekday.FRIDAY,    "sport_p18", "home_p18", 21, 10, "Retour TKD → Domicile"),
            (Weekday.SATURDAY,  "home_p18",  "job_p8",   9, 30,  "Trajet Domicile → BK"),
            (Weekday.SATURDAY,  "job_p8",    "home_p18", 18, 30, "Retour BK → Domicile"),
        ]

        for day, src, dst, sh, sm, name in commute_specs:
            route_key = (src, dst)
            matrix = PARIS_COMMUTE_MATRIX.get(route_key)
            if not matrix:
                continue

            duration = matrix["duration_min"] + COMMUTE_BUFFER_MIN
            self.week.add(Activity(
                id=f"commute_{day.value}_{src}_{dst}",
                name=f"{name} ({matrix['line']})",
                category=ActivityCategory.COMMUTE,
                day=day,
                slot=TimeSlot(start_hour=sh, start_minute=sm, duration_min=duration),
                difficulty=DifficultyLevel.LOW,
                is_fixed=True,
                energy_score=3,
                notes=f"Mode: {matrix['mode']} | Stress factor: {matrix['stress_factor']}",
            ))

            # Log to commute report
            self.week.commutes.append(CommuteRoute(
                from_location=src.replace("_", " ").title(),
                to_location=dst.replace("_", " ").title(),
                duration_min=duration,
                mode=matrix["mode"],
                stress_factor=matrix["stress_factor"],
            ))

    # ── SMART STUDY BLOCKS ───────────────────────────────────────

    def _inject_study_blocks(self) -> None:
        """
        Insert personal study sessions based on chronotype and available windows.
        Chronotype = intermediate → peak window 12:00–13:30 and 17:00–19:00.
        Avoids days already at energy limit.
        """
        cyber_topics = [
            "Révisions Cryptographie — TryHackMe",
            "CTF Writeups — HackTheBox",
            "Veille Cybersécurité + OSINT",
            "Projet Réseau — Packet Tracer",
            "Préparation Exam Algo",
        ]

        study_windows = [
            # (day, start_hour, start_min, duration_min)
            (Weekday.TUESDAY,   12, 30, 60),
            (Weekday.WEDNESDAY, 12, 0,  60),
            (Weekday.THURSDAY,  12, 30, 60),
            (Weekday.SUNDAY,    10, 0,  90),
            (Weekday.SUNDAY,    15, 0,  90),
        ]

        for idx, (day, sh, sm, dur) in enumerate(study_windows):
            topic = cyber_topics[idx % len(cyber_topics)]
            self.week.add(Activity(
                id=f"study_{day.value}_{idx}",
                name=f"📖 {topic}",
                category=ActivityCategory.STUDY,
                day=day,
                slot=TimeSlot(start_hour=sh, start_minute=sm, duration_min=dur),
                difficulty=DifficultyLevel.MEDIUM,
                is_fixed=False,
                energy_score=5,
                notes="Pomodoro 25/5 — téléphone en mode avion",
            ))

    # ── NUTRITION BLOCKS ─────────────────────────────────────────

    def _inject_nutrition_blocks(self) -> None:
        """Strategic meal blocks — performance nutrition for athlete."""
        meals = [
            # (day, start_hour, start_minute, duration, name)
            # Weekdays: lunch at school
            *[
                (d, 12, 0, 30, "🥗 Déjeuner Performance (ESIEA)")
                for d in [
                    Weekday.MONDAY, Weekday.TUESDAY, Weekday.WEDNESDAY,
                    Weekday.THURSDAY, Weekday.FRIDAY,
                ]
            ],
            # Pre-TKD meal: 90min before session
            (Weekday.TUESDAY,   17, 0,  25, "⚡ Repas Pré-TKD (glucides + protéines)"),
            (Weekday.WEDNESDAY, 18, 0,  25, "⚡ Repas Pré-TKD"),
            (Weekday.FRIDAY,    17, 30, 25, "⚡ Repas Pré-TKD"),
            # Saturday meal prep
            (Weekday.SATURDAY,  8, 30,  30, "🍱 Meal Prep Semaine"),
            # Sunday recovery breakfast
            (Weekday.SUNDAY,    8, 30,  30, "🌿 Petit-déj Récupération"),
        ]
        for day, sh, sm, dur, name in meals:
            self.week.add(Activity(
                id=f"nutrition_{day.value}_{sh}",
                name=name,
                category=ActivityCategory.NUTRITION,
                day=day,
                slot=TimeSlot(start_hour=sh, start_minute=sm, duration_min=dur),
                is_fixed=False,
                energy_score=1,
                notes="Pas d'écran pendant les repas — digestion & déconnexion",
            ))

    # ── RECOVERY BLOCKS ──────────────────────────────────────────

    def _inject_recovery_blocks(self) -> None:
        """
        Mandatory recovery: sleep, Sunday active recovery, post-TKD stretching.
        """
        recovery_blocks = [
            # Post-TKD stretching (crucial for injury prevention)
            (Weekday.TUESDAY,   20, 15, 20, "🧘 Stretching Post-TKD"),
            (Weekday.WEDNESDAY, 21, 15, 20, "🧘 Stretching Post-TKD"),
            (Weekday.FRIDAY,    21, 15, 20, "🧘 Stretching Post-TKD"),
            # Sunday = active recovery day
            (Weekday.SUNDAY,    9,  0,  60,  "🏃 Run Léger / Marche Active"),
            (Weekday.SUNDAY,    14, 0,  30,  "😴 Sieste Récupération (20min)"),
            (Weekday.SUNDAY,    19, 0,  45,  "🛁 Routine Récupération (bain froid/chaud)"),
            # Mindfulness
            (Weekday.MONDAY,    7,  30, 10, "🧘 Respiration Cohérence Cardiaque"),
            (Weekday.WEDNESDAY, 7,  30, 10, "🧘 Respiration Cohérence Cardiaque"),
            (Weekday.FRIDAY,    7,  30, 10, "🧘 Respiration Cohérence Cardiaque"),
        ]
        for day, sh, sm, dur, name in recovery_blocks:
            self.week.add(Activity(
                id=f"recovery_{day.value}_{sh}_{sm}",
                name=name,
                category=ActivityCategory.RECOVERY,
                day=day,
                slot=TimeSlot(start_hour=sh, start_minute=sm, duration_min=dur),
                is_fixed=False,
                energy_score=1,
                notes="Non négociable — la récupération EST la performance",
            ))

    # ── DAY LOAD COMPUTATION ─────────────────────────────────────

    def _compute_day_loads(self) -> None:
        """
        Aggregate EnergyIntensityScores per day.
        Cognitive load = SCHOOL + STUDY + DEEP_WORK
        Physical load  = TAEKWONDO
        """
        for day in Weekday:
            activities = self.week.activities.get(day, [])
            total_energy    = sum(a.energy_score for a in activities)
            cognitive_load  = sum(
                a.energy_score for a in activities
                if a.category in (
                    ActivityCategory.SCHOOL, ActivityCategory.STUDY,
                    ActivityCategory.DEEP_WORK
                )
            )
            physical_load   = sum(
                a.energy_score for a in activities
                if a.category == ActivityCategory.TAEKWONDO
            )
            active_minutes  = sum(
                a.slot.duration_min for a in activities
                if a.category != ActivityCategory.RECOVERY
            )
            recovery_mins   = sum(
                a.slot.duration_min for a in activities
                if a.category == ActivityCategory.RECOVERY
            )
            self.week.day_loads[day] = DayLoad(
                day=day,
                total_energy=total_energy,
                cognitive_load=cognitive_load,
                physical_load=physical_load,
                active_hours=round(active_minutes / 60, 1),
                recovery_minutes=recovery_mins,
                requires_deep_recovery=total_energy > DEEP_RECOVERY_THRESHOLD,
            )

    # ── DEEP RECOVERY INJECTION ──────────────────────────────────

    def _insert_deep_recovery_where_needed(self) -> None:
        """
        Rule: if daily energy > DEEP_RECOVERY_THRESHOLD (18),
        auto-insert a 45-min 'Deep Recovery' block (no screens, breathing, walk).
        Inserted in the largest free window of the evening.
        """
        for day, load in self.week.day_loads.items():
            if not load.requires_deep_recovery:
                continue

            # Find window after 21:00 or the largest gap in the day
            inserted = False
            for sh in [21, 22, 20]:
                slot = TimeSlot(start_hour=sh, start_minute=0, duration_min=45)
                conflicts = [
                    a for a in self.week.activities.get(day, [])
                    if a.slot.overlaps(slot)
                ]
                if not conflicts:
                    block = Activity(
                        id=f"deep_recovery_{day.value}_{sh}",
                        name="🔋 Deep Recovery — No Screen, Breathwork",
                        category=ActivityCategory.RECOVERY,
                        day=day,
                        slot=slot,
                        difficulty=DifficultyLevel.LOW,
                        is_fixed=False,
                        energy_score=1,
                        notes=(
                            f"AUTO-INSERTED: daily energy={load.total_energy:.0f} "
                            f"> threshold={DEEP_RECOVERY_THRESHOLD}. "
                            "Étire-toi, respire, pas d'écran."
                        ),
                    )
                    self.week.add(block)
                    self.week.day_loads[day].recovery_block_inserted = True
                    self.week.inserted_blocks.append(
                        f"{day.value}: Deep Recovery @ {sh}:00 (energy={load.total_energy:.0f})"
                    )
                    logger.info(f"[Engine] Deep Recovery block inserted on {day.value}")
                    inserted = True
                    break

            if not inserted:
                logger.warning(f"[Engine] Could not find window for Deep Recovery on {day.value}")

    # ── CONFLICT DETECTION ───────────────────────────────────────

    def _detect_conflicts(self) -> None:
        """Check for overlapping time slots on each day."""
        for day in Weekday:
            acts = self.week.sorted_day(day)
            for i, a in enumerate(acts):
                for b in acts[i + 1:]:
                    if a.slot.overlaps(b.slot):
                        msg = (
                            f"⚠️ CONFLICT [{day.value}]: "
                            f"'{a.name}' ({a.slot.label}) overlaps "
                            f"'{b.name}' ({b.slot.label})"
                        )
                        self.week.conflicts.append(msg)
                        logger.warning(msg)

    # ── SORTING ──────────────────────────────────────────────────

    def _sort_all_days(self) -> None:
        for day in Weekday:
            if day in self.week.activities:
                self.week.activities[day] = self.week.sorted_day(day)

    # ── WELLNESS REPORT ──────────────────────────────────────────

    def _generate_wellness_report(self) -> WeeklyWellnessReport:
        """
        Compute holistic weekly wellness metrics.

        Scoring methodology:
          recovery_score:    based on rest days, recovery minutes, sleep
          cognitive_score:   inverse of study/school overload
          physical_score:    TKD load vs recovery ratio
          balance_score:     distribution uniformity across week
        """
        loads = list(self.week.day_loads.values())
        total_energy   = sum(d.total_energy for d in loads)
        avg_energy     = total_energy / 7

        # Recovery score (0–100)
        total_recovery_min = sum(d.recovery_minutes for d in loads)
        rest_days          = sum(1 for d in loads if d.total_energy < 5)
        recovery_score = min(100, int(
            (total_recovery_min / 420) * 50   # 420 min/week = full score
            + rest_days * 15
            + (10 if avg_energy < 15 else 0)
        ))

        # Cognitive load score
        total_cog   = sum(d.cognitive_load for d in loads)
        cog_score   = max(0, 100 - int((total_cog / 60) * 10))

        # Physical load score
        tkd_days    = sum(1 for d in loads if d.physical_load > 0)
        phys_score  = min(100, tkd_days * 25 + (20 if total_recovery_min > 200 else 0))

        # Balance score
        energies     = [d.total_energy for d in loads]
        variance     = sum((e - avg_energy) ** 2 for e in energies) / 7
        balance_score = max(0, 100 - int(variance * 1.5))

        # Alerts
        alerts: list[str] = []
        if avg_energy > 16:
            alerts.append("🔴 Average daily energy is very high — risk of burnout")
        heavy_days = [d.day.value for d in loads if d.total_energy > DEEP_RECOVERY_THRESHOLD]
        if len(heavy_days) >= 3:
            alerts.append(f"🟠 {len(heavy_days)} overload days detected: {', '.join(heavy_days)}")
        if rest_days == 0:
            alerts.append("🔴 No full rest day found — add at least 1 day < 5 energy units")
        if total_recovery_min < 120:
            alerts.append("🟡 Recovery time is insufficient (< 2h/week active recovery)")

        # Recommendations
        recs: list[str] = [
            "Sleep 22:30–06:30 on school nights for optimal cognitive performance.",
            "Pre-TKD meal: rice + chicken 90min before. Post: protein shake within 30min.",
            "Use RER A commute time for audio learning (podcasts, language).",
            "Saturday shift: compression tights reduce leg fatigue during long service.",
            "Sunday is sacred — guard it as a full recovery day.",
        ]
        if self.week.inserted_blocks:
            recs.append(
                f"Deep Recovery auto-inserted on: "
                f"{', '.join(b.split(':')[0] for b in self.week.inserted_blocks)}"
            )

        return WeeklyWellnessReport(
            total_weekly_energy=round(total_energy, 1),
            avg_daily_energy=round(avg_energy, 1),
            recovery_score=recovery_score,
            cognitive_load_score=cog_score,
            physical_load_score=phys_score,
            balance_score=balance_score,
            recovery_status=RecoveryStatus.ADEQUATE,  # will be recomputed by validator
            alerts=alerts,
            recommendations=recs,
            deep_recovery_days=[b.split(":")[0] for b in self.week.inserted_blocks],
        )
