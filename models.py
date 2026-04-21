"""
ChronoLife :: engine/models.py
Pydantic v2 data models — validated, typed, production-ready.

Author: ChronoLife Core Team
Python: 3.12+
"""

from __future__ import annotations

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, field_validator, model_validator


# ─────────────────────────────────────────────
# ENUMERATIONS
# ─────────────────────────────────────────────

class ActivityCategory(str, Enum):
    SCHOOL      = "school"       # Cours magistraux, labs, TD
    TAEKWONDO   = "taekwondo"    # Entraînements, combats
    JOB         = "job"          # Burger King
    STUDY       = "study"        # Révisions personnelles
    RECOVERY    = "recovery"     # Sommeil, récupération active
    COMMUTE     = "commute"      # Trajets optimisés
    DEEP_WORK   = "deep_work"    # Cyber labs, CTF sessions
    NUTRITION   = "nutrition"    # Repas, meal prep
    FREE        = "free"         # Temps libre


class DifficultyLevel(str, Enum):
    LOW      = "low"
    MEDIUM   = "medium"
    HIGH     = "high"
    CRITICAL = "critical"   # Exam, compétition, CTF


class RecoveryStatus(str, Enum):
    OPTIMAL    = "optimal"      # Score > 75
    ADEQUATE   = "adequate"     # Score 50–75
    DEGRADED   = "degraded"     # Score 30–50
    CRITICAL   = "critical"     # Score < 30


class Weekday(str, Enum):
    MONDAY    = "Monday"
    TUESDAY   = "Tuesday"
    WEDNESDAY = "Wednesday"
    THURSDAY  = "Thursday"
    FRIDAY    = "Friday"
    SATURDAY  = "Saturday"
    SUNDAY    = "Sunday"


# ─────────────────────────────────────────────
# CORE ACTIVITY BLOCK
# ─────────────────────────────────────────────

class TimeSlot(BaseModel):
    """A precise time window within a day."""
    start_hour:   int = Field(..., ge=0, le=23)
    start_minute: int = Field(0,   ge=0, le=59)
    duration_min: int = Field(..., ge=5, le=720)

    @property
    def end_hour(self) -> int:
        total = self.start_hour * 60 + self.start_minute + self.duration_min
        return total // 60

    @property
    def end_minute(self) -> int:
        total = self.start_hour * 60 + self.start_minute + self.duration_min
        return total % 60

    @property
    def label(self) -> str:
        return (
            f"{self.start_hour:02d}:{self.start_minute:02d}"
            f" → {self.end_hour:02d}:{self.end_minute:02d}"
        )

    def overlaps(self, other: "TimeSlot") -> bool:
        """Returns True if two TimeSlots overlap (including buffer)."""
        s1 = self.start_hour * 60 + self.start_minute
        e1 = s1 + self.duration_min
        s2 = other.start_hour * 60 + other.start_minute
        e2 = s2 + other.duration_min
        return s1 < e2 and s2 < e1


class Activity(BaseModel):
    """A single schedulable activity block."""
    id:          str
    name:        str             = Field(..., min_length=2, max_length=80)
    category:    ActivityCategory
    day:         Weekday
    slot:        TimeSlot
    location:    Optional[str]   = None
    difficulty:  DifficultyLevel = DifficultyLevel.MEDIUM
    is_fixed:    bool            = False   # Immutable (school, TKD competition)
    energy_score: int            = Field(..., ge=1, le=10,
        description="EnergyIntensityScore — 1 (passive) to 10 (maximum effort)")
    notes:       Optional[str]   = None
    color_override: Optional[str] = None   # Hex, overrides category default

    @field_validator("energy_score")
    @classmethod
    def validate_energy(cls, v: int) -> int:
        if v < 1 or v > 10:
            raise ValueError("energy_score must be between 1 and 10")
        return v


# ─────────────────────────────────────────────
# LOCATION & COMMUTE
# ─────────────────────────────────────────────

class Location(BaseModel):
    """A named geographic point."""
    name:    str
    address: str
    zone:    Optional[str] = None   # Paris zone (e.g., "La Défense", "P18")
    lat:     Optional[float] = None
    lng:     Optional[float] = None


class CommuteRoute(BaseModel):
    """A computed commute segment."""
    from_location:  str
    to_location:    str
    duration_min:   int   = Field(..., ge=1)
    mode:           str   = "transit"   # transit | walk | bike
    stress_factor:  float = Field(1.0, ge=0.5, le=3.0,
        description="Multiplier applied to energy cost during peak hours")

    @property
    def effective_cost(self) -> float:
        """Energy cost factoring in stress (rush hour, etc.)."""
        return round(self.duration_min * self.stress_factor * 0.05, 2)


# ─────────────────────────────────────────────
# WELLNESS METRICS
# ─────────────────────────────────────────────

class DayLoad(BaseModel):
    """Computed cognitive & physical load for a single day."""
    day:                  Weekday
    total_energy:         float  = 0.0
    cognitive_load:       float  = 0.0    # School + Deep Work
    physical_load:        float  = 0.0    # TKD + Sport
    active_hours:         float  = 0.0
    recovery_minutes:     int    = 0
    requires_deep_recovery: bool = False   # Triggered when total_energy > 18
    recovery_block_inserted: bool = False

    @property
    def status(self) -> str:
        if self.total_energy <= 10:
            return "🟢 Balanced"
        elif self.total_energy <= 16:
            return "🟡 Moderate"
        elif self.total_energy <= 20:
            return "🟠 Heavy"
        else:
            return "🔴 Overload"


class WeeklyWellnessReport(BaseModel):
    """Aggregate wellness analysis for the full week."""
    total_weekly_energy:      float
    avg_daily_energy:         float
    recovery_score:           int    = Field(..., ge=0, le=100)
    cognitive_load_score:     int    = Field(..., ge=0, le=100)
    physical_load_score:      int    = Field(..., ge=0, le=100)
    balance_score:            int    = Field(..., ge=0, le=100)
    recovery_status:          RecoveryStatus
    alerts:                   list[str]  = []
    recommendations:          list[str]  = []
    deep_recovery_days:       list[str]  = []

    @model_validator(mode="after")
    def compute_status(self) -> "WeeklyWellnessReport":
        score = self.recovery_score
        if score >= 75:
            self.recovery_status = RecoveryStatus.OPTIMAL
        elif score >= 50:
            self.recovery_status = RecoveryStatus.ADEQUATE
        elif score >= 30:
            self.recovery_status = RecoveryStatus.DEGRADED
        else:
            self.recovery_status = RecoveryStatus.CRITICAL
        return self


# ─────────────────────────────────────────────
# USER PROFILE
# ─────────────────────────────────────────────

class UserProfile(BaseModel):
    """Complete athlete-student-employee profile."""

    # Identity
    name:           str
    age:            int           = Field(..., ge=16, le=35)
    chronotype:     str           = "intermediate"  # morning | intermediate | evening

    # Academic
    school:         str           = "École de Cybersécurité"
    school_location: Location
    program:        str           = "Bachelor Cybersécurité — B1"
    school_days:    list[Weekday] = [
        Weekday.MONDAY, Weekday.TUESDAY, Weekday.WEDNESDAY,
        Weekday.THURSDAY, Weekday.FRIDAY
    ]
    school_hours:   dict          = {"start": "09:00", "end": "17:00"}

    # Sport
    sport:          str           = "Taekwondo"
    sport_location: Location
    sport_level:    str           = "Compétiteur Haut Niveau"
    belt_rank:      Optional[str] = None

    # Job
    employer:       str           = "Burger King"
    job_location:   Location
    job_hours_week: int           = Field(..., ge=0, le=24)

    # Home
    home_location:  Location
    sleep_goal_h:   float         = Field(8.0, ge=6.0, le=10.0)

    # Wellness targets
    weekly_recovery_days: int     = Field(1, ge=1, le=2)
    max_daily_energy:     int     = Field(18, ge=10, le=25)
    commute_buffer_min:   int     = Field(15, ge=5, le=30)

    @field_validator("chronotype")
    @classmethod
    def validate_chronotype(cls, v: str) -> str:
        valid = {"morning", "intermediate", "evening"}
        if v not in valid:
            raise ValueError(f"chronotype must be one of {valid}")
        return v
