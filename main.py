"""
ChronoLife :: main.py
Streamlit application entry point — Cyber-Performance Dashboard

Run:
    streamlit run main.py

Author: ChronoLife Core Team
Python: 3.12+
"""

import json
import os
import sys
from pathlib import Path

# ── Streamlit must import first ───────────────────────────────────
import streamlit as st
import streamlit.components.v1 as components

# Project path
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from engine.models import (
    ActivityCategory, Location, UserProfile, Weekday,
    WeeklyWellnessReport, DayLoad,
)
from engine.scheduler import CATEGORY_COLORS, SchedulerEngine

# ─────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────

st.set_page_config(
    page_title="ChronoLife — Cyber Performance",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ─────────────────────────────────────────────
# GLOBAL CSS — Cyber-Performance Design System
# ─────────────────────────────────────────────

st.markdown("""
<style>
/* ── Google Fonts ── */
@import url('https://fonts.googleapis.com/css2?family=Fira+Code:wght@300;400;500;600;700&family=Exo+2:wght@300;400;600;700;900&display=swap');

/* ── Root Variables ── */
:root {
    --bg-primary:     #0a0e17;
    --bg-secondary:   #0f1520;
    --bg-card:        rgba(15, 21, 32, 0.85);
    --bg-glass:       rgba(0, 255, 255, 0.04);
    --cyan:           #00ffff;
    --cyan-dim:       rgba(0, 255, 255, 0.15);
    --cyan-glow:      rgba(0, 255, 255, 0.4);
    --orange:         #ff6600;
    --orange-dim:     rgba(255, 102, 0, 0.15);
    --orange-glow:    rgba(255, 102, 0, 0.4);
    --text-primary:   #e0f0ff;
    --text-secondary: #6b8aaa;
    --text-muted:     #2a4060;
    --border-cyan:    rgba(0, 255, 255, 0.2);
    --border-orange:  rgba(255, 102, 0, 0.2);
    --success:        #00ff88;
    --warning:        #ffcc00;
    --danger:         #ff3355;
    --font-mono:      'Fira Code', 'Cascadia Code', monospace;
    --font-display:   'Exo 2', sans-serif;
}

/* ── Global Reset ── */
html, body, [class*="css"] {
    background-color: var(--bg-primary) !important;
    color: var(--text-primary);
    font-family: var(--font-mono);
}

/* ── Streamlit overrides ── */
.stApp { background: var(--bg-primary); }
header[data-testid="stHeader"] { background: var(--bg-secondary); border-bottom: 1px solid var(--border-cyan); }
.block-container { padding-top: 1rem !important; max-width: 1400px !important; }
section[data-testid="stSidebar"] {
    background: var(--bg-secondary) !important;
    border-right: 1px solid var(--border-cyan);
}

/* ── Typography ── */
h1, h2, h3 { font-family: var(--font-display) !important; }
code { font-family: var(--font-mono) !important; background: var(--bg-card); }

/* ── Cards & Glass ── */
.cl-card {
    background: var(--bg-glass);
    border: 1px solid var(--border-cyan);
    border-radius: 10px;
    padding: 16px 20px;
    margin-bottom: 12px;
    backdrop-filter: blur(8px);
    transition: border-color 0.3s, box-shadow 0.3s;
}
.cl-card:hover {
    border-color: var(--cyan);
    box-shadow: 0 0 20px var(--cyan-dim);
}
.cl-card-orange {
    border-color: var(--border-orange);
}
.cl-card-orange:hover {
    border-color: var(--orange);
    box-shadow: 0 0 20px var(--orange-dim);
}

/* ── Activity blocks in timeline ── */
.act-block {
    display: flex;
    align-items: flex-start;
    gap: 12px;
    padding: 10px 14px;
    border-radius: 8px;
    margin-bottom: 6px;
    border-left: 3px solid;
    background: rgba(255,255,255,0.03);
    font-family: var(--font-mono);
    font-size: 0.78rem;
}
.act-block .act-time {
    color: var(--text-secondary);
    font-size: 0.72rem;
    min-width: 100px;
    font-weight: 300;
    padding-top: 2px;
}
.act-block .act-name { font-weight: 500; color: var(--text-primary); flex: 1; }
.act-block .act-dur  { color: var(--text-secondary); font-size: 0.70rem; }

/* ── Pulse animation for critical blocks ── */
@keyframes pulse-cyan {
    0%, 100% { box-shadow: 0 0 8px var(--cyan-glow); }
    50%       { box-shadow: 0 0 20px var(--cyan-glow), 0 0 40px rgba(0,255,255,0.15); }
}
@keyframes pulse-orange {
    0%, 100% { box-shadow: 0 0 8px var(--orange-glow); }
    50%       { box-shadow: 0 0 20px var(--orange-glow), 0 0 40px rgba(255,102,0,0.15); }
}
.act-block.pulse-cyan   { animation: pulse-cyan 2.5s ease-in-out infinite; }
.act-block.pulse-orange { animation: pulse-orange 2.5s ease-in-out infinite; }

/* ── Metric cards ── */
.metric-card {
    background: var(--bg-glass);
    border: 1px solid var(--border-cyan);
    border-radius: 10px;
    padding: 18px;
    text-align: center;
    backdrop-filter: blur(8px);
}
.metric-value {
    font-family: var(--font-display);
    font-size: 2.2rem;
    font-weight: 700;
    line-height: 1;
    margin-bottom: 4px;
}
.metric-label {
    font-size: 0.68rem;
    color: var(--text-secondary);
    letter-spacing: 0.08em;
    text-transform: uppercase;
}

/* ── Gauge bar ── */
.gauge-track {
    height: 8px;
    background: var(--bg-secondary);
    border-radius: 4px;
    overflow: hidden;
    margin-top: 6px;
    border: 1px solid var(--text-muted);
}
.gauge-fill { height: 100%; border-radius: 4px; transition: width 0.8s ease; }

/* ── Status badges ── */
.badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 0.68rem;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    font-family: var(--font-mono);
}
.badge-cyan   { background: var(--cyan-dim);   color: var(--cyan);    border: 1px solid var(--border-cyan);   }
.badge-orange { background: var(--orange-dim); color: var(--orange);  border: 1px solid var(--border-orange); }
.badge-green  { background: rgba(0,255,136,0.1); color: var(--success); border: 1px solid rgba(0,255,136,0.3); }
.badge-red    { background: rgba(255,51,85,0.1);  color: var(--danger);  border: 1px solid rgba(255,51,85,0.3);  }
.badge-yellow { background: rgba(255,204,0,0.1);  color: var(--warning); border: 1px solid rgba(255,204,0,0.3); }

/* ── Sidebar nav ── */
.sidebar-profile {
    text-align: center;
    padding: 20px 0 16px;
    border-bottom: 1px solid var(--border-cyan);
    margin-bottom: 16px;
}
.sidebar-avatar {
    width: 72px; height: 72px;
    border-radius: 50%;
    background: linear-gradient(135deg, var(--cyan), #0044aa);
    display: flex; align-items: center; justify-content: center;
    font-size: 2rem;
    margin: 0 auto 10px;
    border: 2px solid var(--cyan);
    box-shadow: 0 0 16px var(--cyan-dim);
}
.sidebar-name {
    font-family: var(--font-display);
    font-weight: 700;
    font-size: 1rem;
    color: var(--text-primary);
}
.sidebar-role {
    font-size: 0.65rem;
    color: var(--text-secondary);
    letter-spacing: 0.06em;
    text-transform: uppercase;
    margin-top: 4px;
}

/* ── Section headers ── */
.section-header {
    display: flex; align-items: center; gap: 10px;
    padding: 10px 0 14px;
    border-bottom: 1px solid var(--border-cyan);
    margin-bottom: 20px;
}
.section-header h2 {
    font-family: var(--font-display) !important;
    font-size: 1.1rem !important;
    font-weight: 700 !important;
    color: var(--cyan) !important;
    margin: 0 !important;
    letter-spacing: 0.05em;
    text-transform: uppercase;
}

/* ── Alert boxes ── */
.alert-box {
    padding: 10px 14px;
    border-radius: 8px;
    font-size: 0.78rem;
    margin-bottom: 8px;
    border-left: 3px solid;
}
.alert-danger  { background: rgba(255,51,85,0.08);  border-color: var(--danger);  color: #ff8899; }
.alert-warning { background: rgba(255,204,0,0.08);  border-color: var(--warning); color: #ffdd55; }
.alert-success { background: rgba(0,255,136,0.08);  border-color: var(--success); color: #55ffaa; }
.alert-info    { background: var(--cyan-dim);        border-color: var(--cyan);    color: var(--cyan); }

/* ── Scrollbar ── */
::-webkit-scrollbar       { width: 5px; }
::-webkit-scrollbar-track { background: var(--bg-secondary); }
::-webkit-scrollbar-thumb { background: var(--border-cyan); border-radius: 3px; }

/* ── Streamlit element overrides ── */
div[data-testid="stSelectbox"] label,
div[data-testid="stSlider"] label,
div[data-testid="stCheckbox"] label {
    color: var(--text-secondary) !important;
    font-family: var(--font-mono) !important;
    font-size: 0.8rem !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
.stButton button {
    background: var(--cyan-dim) !important;
    border: 1px solid var(--border-cyan) !important;
    color: var(--cyan) !important;
    font-family: var(--font-mono) !important;
    font-weight: 600 !important;
    letter-spacing: 0.05em;
    transition: all 0.2s !important;
}
.stButton button:hover {
    background: var(--cyan) !important;
    color: var(--bg-primary) !important;
    box-shadow: 0 0 16px var(--cyan-glow) !important;
}

/* ── Day load status colors ── */
.status-balanced { color: #00ff88; }
.status-moderate { color: #ffcc00; }
.status-heavy    { color: #ff9900; }
.status-overload { color: #ff3355; }

/* ── Commute card ── */
.commute-card {
    display: flex; align-items: center; gap: 12px;
    padding: 10px 14px;
    background: rgba(0, 255, 255, 0.03);
    border: 1px solid var(--text-muted);
    border-radius: 8px;
    margin-bottom: 6px;
    font-size: 0.78rem;
}
.commute-line { color: var(--cyan); font-weight: 600; }
.commute-dur  { color: var(--text-secondary); font-size: 0.7rem; margin-left: auto; }

/* ── Terminal-style header ── */
.terminal-header {
    background: var(--bg-secondary);
    border: 1px solid var(--border-cyan);
    border-radius: 10px;
    padding: 20px 28px;
    margin-bottom: 24px;
    position: relative;
    overflow: hidden;
}
.terminal-header::before {
    content: '';
    position: absolute; top: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--cyan), transparent);
}
.terminal-dots { display: flex; gap: 6px; margin-bottom: 12px; }
.terminal-dot  { width: 10px; height: 10px; border-radius: 50%; }
.dot-red       { background: #ff5f57; }
.dot-yellow    { background: #ffbd2e; }
.dot-green     { background: #28c840; }
.terminal-title {
    font-family: var(--font-display);
    font-size: 1.8rem;
    font-weight: 900;
    color: var(--text-primary);
    letter-spacing: -0.02em;
}
.terminal-title span { color: var(--cyan); }
.terminal-sub {
    font-size: 0.72rem;
    color: var(--text-secondary);
    margin-top: 4px;
    letter-spacing: 0.08em;
}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def color_for_category(cat: ActivityCategory) -> str:
    return CATEGORY_COLORS.get(cat, "#4a5f7a")


def gauge_html(label: str, value: int, color: str, max_val: int = 100) -> str:
    pct = min(100, int((value / max_val) * 100))
    return f"""
<div style="margin-bottom:14px;">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
    <span style="font-size:0.72rem;color:var(--text-secondary);text-transform:uppercase;letter-spacing:0.06em;">{label}</span>
    <span style="font-size:0.85rem;font-weight:700;color:{color};font-family:var(--font-display);">{value}</span>
  </div>
  <div class="gauge-track">
    <div class="gauge-fill" style="width:{pct}%;background:linear-gradient(90deg,{color}88,{color});"></div>
  </div>
</div>"""


def activity_block_html(a) -> str:
    color = a.color_override or color_for_category(a.category)
    pulse  = ""
    if a.category == ActivityCategory.TAEKWONDO:
        pulse = "pulse-orange"
    elif a.category in (ActivityCategory.DEEP_WORK,) and a.difficulty.value == "critical":
        pulse = "pulse-cyan"

    cat_label = a.category.value.replace("_", " ").upper()
    badge_class = "badge-orange" if a.category == ActivityCategory.TAEKWONDO else \
                  "badge-cyan"  if a.category in (ActivityCategory.SCHOOL, ActivityCategory.DEEP_WORK) else \
                  "badge-yellow" if a.category == ActivityCategory.JOB else "badge-green"

    notes_html = f'<div style="font-size:0.65rem;color:var(--text-muted);margin-top:3px;">{a.notes[:80]}…</div>' \
                 if a.notes and len(a.notes) > 10 else ""

    return f"""
<div class="act-block {pulse}" style="border-left-color:{color};">
  <div class="act-time">{a.slot.label}</div>
  <div style="flex:1;">
    <div class="act-name">{a.name}</div>
    {notes_html}
  </div>
  <div style="display:flex;flex-direction:column;align-items:flex-end;gap:3px;">
    <span class="badge {badge_class}">{cat_label}</span>
    <span class="act-dur">{a.slot.duration_min}min · E:{a.energy_score}</span>
  </div>
</div>"""


def status_color(status: str) -> str:
    if "Balanced" in status:  return "#00ff88"
    if "Moderate" in status:  return "#ffcc00"
    if "Heavy"    in status:  return "#ff9900"
    if "Overload" in status:  return "#ff3355"
    return "#6b8aaa"


# ─────────────────────────────────────────────
# BUILD PROFILE & SCHEDULE (cached)
# ─────────────────────────────────────────────

@st.cache_resource
def build_schedule():
    """Build and cache the full schedule."""
    profile = UserProfile(
        name="Étudiant ChronoLife",
        age=20,
        chronotype="intermediate",
        school_location=Location(
            name="ESIEA La Défense",
            address="9 Rue Vésale, La Défense",
            zone="La Défense", lat=48.896, lng=2.234,
        ),
        sport_location=Location(
            name="Club TKD Paris 18e",
            address="Paris 18ème",
            zone="Paris 18", lat=48.892, lng=2.348,
        ),
        job_location=Location(
            name="Burger King Paris 8e",
            address="Champs-Élysées, Paris 8e",
            zone="Paris 8", lat=48.870, lng=2.308,
        ),
        home_location=Location(
            name="Domicile Paris 18e",
            address="Paris 18ème",
            zone="Paris 18", lat=48.892, lng=2.347,
        ),
        job_hours_week=20,
    )
    engine = SchedulerEngine(profile)
    week   = engine.build()
    return profile, week


# ─────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────

def render_sidebar(profile: UserProfile, week):
    with st.sidebar:
        st.markdown("""
        <div class="sidebar-profile">
          <div class="sidebar-avatar">⚡</div>
          <div class="sidebar-name">ChronoLife</div>
          <div class="sidebar-role">Cyber · Sport · Performance</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div style="font-size:0.65rem;color:var(--text-muted);letter-spacing:0.08em;
                    text-transform:uppercase;margin-bottom:8px;">Navigation</div>
        """, unsafe_allow_html=True)

        page = st.radio(
            "", ["📅 Chronogramme", "📊 Wellness Report", "🗺️ Mobilité Paris", "⚙️ Profil"],
            label_visibility="collapsed"
        )

        st.markdown("<hr style='border-color:var(--text-muted);margin:16px 0;'>", unsafe_allow_html=True)

        # Quick stats
        w = week.wellness
        st.markdown(f"""
        <div style="font-size:0.65rem;color:var(--text-muted);letter-spacing:0.08em;
                    text-transform:uppercase;margin-bottom:10px;">Métriques Rapides</div>
        """, unsafe_allow_html=True)

        metrics = [
            ("Recovery", w.recovery_score, "#00ff88"),
            ("Cognitif", w.cognitive_load_score, "#00ffff"),
            ("Physique", w.physical_load_score, "#ff6600"),
            ("Balance", w.balance_score, "#ffcc00"),
        ]
        for label, val, color in metrics:
            st.markdown(gauge_html(label, val, color), unsafe_allow_html=True)

        st.markdown("<hr style='border-color:var(--text-muted);margin:16px 0;'>", unsafe_allow_html=True)

        total_acts = sum(len(v) for v in week.activities.values())
        st.markdown(f"""
        <div style="font-size:0.7rem;color:var(--text-secondary);line-height:2;">
          <div>📦 <span style="color:var(--cyan);">{total_acts}</span> blocs planifiés</div>
          <div>⚡ <span style="color:var(--orange);">{w.total_weekly_energy:.0f}</span> énergie totale</div>
          <div>⚠️ <span style="color:var(--warning);">{len(week.conflicts)}</span> conflits détectés</div>
          <div>🔋 <span style="color:#00ff88;">{len(week.inserted_blocks)}</span> deep recovery injectés</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<hr style='border-color:var(--text-muted);margin:16px 0;'>", unsafe_allow_html=True)
        st.markdown("""
        <div style="font-size:0.6rem;color:var(--text-muted);text-align:center;">
          ChronoLife v1.0<br>Built with 🖤 for performance
        </div>
        """, unsafe_allow_html=True)

    return page


# ─────────────────────────────────────────────
# PAGE: CHRONOGRAMME
# ─────────────────────────────────────────────

def render_schedule(week):
    st.markdown("""
    <div class="section-header">
      <span style="font-size:1.4rem;">📅</span>
      <h2>Chronogramme Hebdomadaire</h2>
    </div>
    """, unsafe_allow_html=True)

    # Conflicts banner
    if week.conflicts:
        for c in week.conflicts[:3]:
            st.markdown(f'<div class="alert-box alert-warning">⚠️ {c}</div>', unsafe_allow_html=True)

    # Inserted blocks info
    if week.inserted_blocks:
        for b in week.inserted_blocks:
            st.markdown(f'<div class="alert-box alert-info">🔋 Deep Recovery auto-injecté — {b}</div>', unsafe_allow_html=True)

    # Legend
    cat_display = [
        (ActivityCategory.SCHOOL,    "École / Cours"),
        (ActivityCategory.DEEP_WORK, "Lab Cyber"),
        (ActivityCategory.TAEKWONDO, "Taekwondo"),
        (ActivityCategory.JOB,       "Burger King"),
        (ActivityCategory.STUDY,     "Révisions"),
        (ActivityCategory.COMMUTE,   "Trajet"),
        (ActivityCategory.RECOVERY,  "Récupération"),
        (ActivityCategory.NUTRITION, "Nutrition"),
    ]
    legend_html = '<div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:20px;">'
    for cat, label in cat_display:
        color = color_for_category(cat)
        legend_html += f'<span class="badge" style="background:{color}22;color:{color};border:1px solid {color}44;">{label}</span>'
    legend_html += '</div>'
    st.markdown(legend_html, unsafe_allow_html=True)

    # Day filter
    selected_days = st.multiselect(
        "Filtrer les jours",
        options=[d.value for d in Weekday],
        default=[d.value for d in Weekday],
        label_visibility="collapsed",
    )

    # Render each day
    all_days = list(Weekday)
    cols_per_row = 2
    for row_start in range(0, len(all_days), cols_per_row):
        row_days = all_days[row_start:row_start + cols_per_row]
        cols = st.columns(len(row_days))
        for col, day in zip(cols, row_days):
            if day.value not in selected_days:
                continue
            activities = week.sorted_day(day)
            load       = week.day_loads.get(day)

            with col:
                load_color = status_color(load.status) if load else "#6b8aaa"
                load_html  = f'<span style="color:{load_color};font-size:0.75rem;">{load.status if load else ""}</span>'

                st.markdown(f"""
                <div style="display:flex;align-items:center;justify-content:space-between;
                            padding:8px 0 10px;border-bottom:1px solid var(--border-cyan);margin-bottom:10px;">
                  <span style="font-family:var(--font-display);font-weight:700;
                               font-size:1rem;color:var(--text-primary);">{day.value}</span>
                  {load_html}
                </div>
                """, unsafe_allow_html=True)

                if not activities:
                    st.markdown("""
                    <div style="text-align:center;padding:30px 0;color:var(--text-muted);font-size:0.8rem;">
                      🌿 Jour Libre
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    blocks_html = "".join(activity_block_html(a) for a in activities)
                    st.markdown(blocks_html, unsafe_allow_html=True)

                if load:
                    st.markdown(
                        gauge_html("Énergie", int(load.total_energy), load_color, max_val=25),
                        unsafe_allow_html=True
                    )

        st.markdown("<div style='margin-bottom:16px;'></div>", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# PAGE: WELLNESS REPORT
# ─────────────────────────────────────────────

def render_wellness(week):
    w: WeeklyWellnessReport = week.wellness

    st.markdown("""
    <div class="section-header">
      <span style="font-size:1.4rem;">📊</span>
      <h2>Wellness & Performance Report</h2>
    </div>
    """, unsafe_allow_html=True)

    # Top score cards
    score_data = [
        ("Recovery Score", w.recovery_score, "#00ff88", "Équilibre repos / activité"),
        ("Charge Cognitive", w.cognitive_load_score, "#00ffff", "École + Labs + Révisions"),
        ("Charge Physique", w.physical_load_score, "#ff6600", "Taekwondo + Mobilité"),
        ("Équilibre Global", w.balance_score, "#ffcc00", "Uniformité sur 7 jours"),
    ]

    cols = st.columns(4)
    for col, (label, val, color, sub) in zip(cols, score_data):
        with col:
            ring_pct = val
            st.markdown(f"""
            <div class="metric-card">
              <div class="metric-value" style="color:{color};">{val}</div>
              <div style="font-size:0.72rem;font-weight:600;color:{color};
                          letter-spacing:0.06em;text-transform:uppercase;margin-bottom:4px;">
                {label}
              </div>
              <div class="gauge-track">
                <div class="gauge-fill" style="width:{ring_pct}%;background:{color};"></div>
              </div>
              <div style="font-size:0.62rem;color:var(--text-muted);margin-top:6px;">{sub}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<div style='margin:20px 0;'></div>", unsafe_allow_html=True)

    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown("""
        <div class="section-header" style="border-color:var(--border-orange);">
          <span>⚡</span>
          <h2 style="color:var(--orange) !important;">Charge Journalière</h2>
        </div>
        """, unsafe_allow_html=True)

        for day in Weekday:
            load = week.day_loads.get(day)
            if not load:
                continue
            color = status_color(load.status)
            bar_w = min(100, int((load.total_energy / 25) * 100))
            badge_map = {
                "🟢": "badge-green", "🟡": "badge-yellow",
                "🟠": "badge-yellow", "🔴": "badge-red",
            }
            emoji = load.status[0]
            badge_cls = badge_map.get(emoji, "badge-cyan")

            st.markdown(f"""
            <div style="display:flex;align-items:center;gap:10px;margin-bottom:10px;">
              <span style="font-size:0.75rem;font-weight:600;width:95px;
                           font-family:var(--font-display);">{day.value[:3].upper()}</span>
              <div style="flex:1;">
                <div class="gauge-track">
                  <div class="gauge-fill" style="width:{bar_w}%;background:linear-gradient(90deg,{color}88,{color});"></div>
                </div>
              </div>
              <span class="badge {badge_cls}" style="width:32px;text-align:center;">{load.total_energy:.0f}</span>
              {'<span style="font-size:0.7rem;color:#00ff88;">🔋</span>' if load.recovery_block_inserted else ''}
            </div>
            """, unsafe_allow_html=True)

        # Weekly totals
        st.markdown(f"""
        <div class="cl-card" style="margin-top:16px;">
          <div style="font-size:0.65rem;color:var(--text-muted);text-transform:uppercase;
                      letter-spacing:0.08em;margin-bottom:10px;">Bilan Hebdomadaire</div>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">
            <div>
              <div style="font-size:1.4rem;font-weight:700;color:var(--cyan);font-family:var(--font-display);">
                {w.total_weekly_energy:.0f}
              </div>
              <div style="font-size:0.65rem;color:var(--text-muted);">Énergie totale</div>
            </div>
            <div>
              <div style="font-size:1.4rem;font-weight:700;color:var(--orange);font-family:var(--font-display);">
                {w.avg_daily_energy:.1f}
              </div>
              <div style="font-size:0.65rem;color:var(--text-muted);">Moyenne/jour</div>
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        # Alerts
        if w.alerts:
            st.markdown("""
            <div class="section-header">
              <span>⚠️</span>
              <h2>Alertes</h2>
            </div>
            """, unsafe_allow_html=True)
            for alert in w.alerts:
                lvl = "alert-danger" if "🔴" in alert else \
                      "alert-warning" if "🟠" in alert else "alert-warning"
                st.markdown(
                    f'<div class="alert-box {lvl}">{alert}</div>',
                    unsafe_allow_html=True
                )
        else:
            st.markdown("""
            <div class="alert-box alert-success">
              ✅ Aucune alerte critique — programme bien équilibré.
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<div style='margin-top:16px;'></div>", unsafe_allow_html=True)

        # Recommendations
        st.markdown("""
        <div class="section-header">
          <span>💡</span>
          <h2>Recommandations</h2>
        </div>
        """, unsafe_allow_html=True)
        for rec in w.recommendations:
            st.markdown(
                f'<div class="alert-box alert-info">→ {rec}</div>',
                unsafe_allow_html=True
            )

        # Wellness protocols
        st.markdown("""
        <div class="section-header" style="margin-top:20px;">
          <span>🧬</span>
          <h2>Protocoles Performance</h2>
        </div>
        """, unsafe_allow_html=True)

        protocols = [
            ("😴", "Sommeil", "22:30 → 06:30 | Coucher constant même le week-end"),
            ("🥊", "Pré-TKD", "Repas glucides+protéines 90min avant | Hydratation 500ml"),
            ("🧠", "Focus Cyber", "Pomodoro 25/5 | Téléphone avion | Casque antibruit"),
            ("🚇", "Commute", "RER A = podcast technique | Dead time → learning time"),
            ("🌊", "Dimanche", "Jour sacré : course légère + sommeil + meal prep seulement"),
        ]
        for icon, title, desc in protocols:
            st.markdown(f"""
            <div style="display:flex;gap:10px;padding:8px 0;
                        border-bottom:1px solid var(--text-muted);margin-bottom:4px;">
              <span style="font-size:1.1rem;">{icon}</span>
              <div>
                <div style="font-size:0.78rem;font-weight:600;
                            color:var(--text-primary);margin-bottom:2px;">{title}</div>
                <div style="font-size:0.68rem;color:var(--text-secondary);">{desc}</div>
              </div>
            </div>
            """, unsafe_allow_html=True)


# ─────────────────────────────────────────────
# PAGE: MOBILITÉ PARIS
# ─────────────────────────────────────────────

def render_mobility(week):
    st.markdown("""
    <div class="section-header">
      <span style="font-size:1.4rem;">🗺️</span>
      <h2>Mobilité Paris — Optimisation Trajets</h2>
    </div>
    """, unsafe_allow_html=True)

    # Triangle zones
    st.markdown("""
    <div class="cl-card" style="margin-bottom:20px;">
      <div style="font-size:0.65rem;color:var(--text-muted);text-transform:uppercase;
                  letter-spacing:0.08em;margin-bottom:14px;">Triangle de Déplacement</div>
      <div style="display:flex;justify-content:space-around;text-align:center;">
        <div>
          <div style="font-size:2rem;margin-bottom:4px;">🎓</div>
          <div style="font-size:0.8rem;font-weight:700;color:var(--cyan);">La Défense</div>
          <div style="font-size:0.65rem;color:var(--text-secondary);">ESIEA · École</div>
        </div>
        <div style="display:flex;align-items:center;color:var(--text-muted);font-size:1.5rem;">↔</div>
        <div>
          <div style="font-size:2rem;margin-bottom:4px;">💼</div>
          <div style="font-size:0.8rem;font-weight:700;color:var(--orange);">Paris 8e</div>
          <div style="font-size:0.65rem;color:var(--text-secondary);">Burger King · Job</div>
        </div>
        <div style="display:flex;align-items:center;color:var(--text-muted);font-size:1.5rem;">↔</div>
        <div>
          <div style="font-size:2rem;margin-bottom:4px;">🥋</div>
          <div style="font-size:0.8rem;font-weight:700;color:#ff4488;">Paris 18e</div>
          <div style="font-size:0.65rem;color:var(--text-secondary);">TKD Club · Domicile</div>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # Route table
    from engine.scheduler import PARIS_COMMUTE_MATRIX

    st.markdown("""
    <div style="font-size:0.65rem;color:var(--text-muted);text-transform:uppercase;
                letter-spacing:0.08em;margin-bottom:10px;">Matrice de Trajets</div>
    """, unsafe_allow_html=True)

    total_commute_min = 0
    for (src, dst), data in PARIS_COMMUTE_MATRIX.items():
        dur_buffered = data["duration_min"] + 15
        total_commute_min += dur_buffered
        stress_color = "#00ff88" if data["stress_factor"] < 1.1 else \
                       "#ffcc00" if data["stress_factor"] < 1.3 else "#ff6600"
        src_label = src.replace("_", " ").replace("home p18", "🏠 Paris 18").replace("school ladefense", "🎓 La Défense").replace("job p8", "💼 Paris 8").replace("sport p18", "🥋 Paris 18")
        dst_label = dst.replace("_", " ").replace("home p18", "🏠 Paris 18").replace("school ladefense", "🎓 La Défense").replace("job p8", "💼 Paris 8").replace("sport p18", "🥋 Paris 18")

        st.markdown(f"""
        <div class="commute-card">
          <div style="flex:1;">
            <span style="font-size:0.78rem;font-weight:600;color:var(--text-primary);">
              {src_label} → {dst_label}
            </span>
            <div class="commute-line" style="font-size:0.68rem;margin-top:2px;">
              {data['line']}
            </div>
          </div>
          <div style="text-align:right;">
            <div style="font-size:0.85rem;font-weight:700;color:var(--cyan);">
              {dur_buffered}min
            </div>
            <div style="font-size:0.65rem;color:{stress_color};">
              stress ×{data['stress_factor']}
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)

    # Weekly commute summary
    st.markdown(f"""
    <div class="cl-card cl-card-orange" style="margin-top:16px;">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <div>
          <div style="font-size:0.65rem;color:var(--text-muted);text-transform:uppercase;">
            Temps trajet hebdomadaire estimé
          </div>
          <div style="font-size:1.8rem;font-weight:700;color:var(--orange);
                      font-family:var(--font-display);margin-top:4px;">
            ~{total_commute_min // 60}h{total_commute_min % 60:02d}min
          </div>
        </div>
        <div style="text-align:right;">
          <div style="font-size:0.65rem;color:var(--text-muted);">Hack productivité</div>
          <div style="font-size:0.78rem;color:var(--cyan);margin-top:4px;">
            📱 Podcasts Cyber<br>📖 Flashcards Algo<br>🎧 Anglais Tech
          </div>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # Google Maps deeplinks
    st.markdown("""
    <div style="font-size:0.65rem;color:var(--text-muted);text-transform:uppercase;
                letter-spacing:0.08em;margin:16px 0 10px;">Liens Google Maps</div>
    """, unsafe_allow_html=True)

    routes = [
        ("Paris 18e → La Défense", "Paris+18,Paris", "La+Defense,Paris"),
        ("La Défense → Paris 8e", "La+Defense,Paris", "Champs+Elysees,Paris+8"),
        ("Paris 8e → Paris 18e", "Paris+8,Paris", "Paris+18,Paris"),
    ]
    for label, src_q, dst_q in routes:
        url = f"https://www.google.com/maps/dir/{src_q}/{dst_q}/"
        st.markdown(
            f'<a href="{url}" target="_blank" style="display:inline-block;margin-right:8px;margin-bottom:6px;'
            f'padding:6px 12px;background:var(--cyan-dim);border:1px solid var(--border-cyan);'
            f'border-radius:6px;color:var(--cyan);text-decoration:none;font-size:0.72rem;">'
            f'🗺️ {label}</a>',
            unsafe_allow_html=True
        )


# ─────────────────────────────────────────────
# PAGE: PROFIL
# ─────────────────────────────────────────────

def render_profile(profile: UserProfile, week):
    st.markdown("""
    <div class="section-header">
      <span style="font-size:1.4rem;">⚙️</span>
      <h2>Profil Utilisateur</h2>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"""
        <div class="cl-card">
          <div style="font-size:0.65rem;color:var(--text-muted);text-transform:uppercase;
                      letter-spacing:0.08em;margin-bottom:12px;">Identité & Formation</div>
          <table style="width:100%;font-size:0.78rem;border-collapse:collapse;">
            <tr><td style="color:var(--text-secondary);padding:4px 0;width:40%;">Nom</td>
                <td style="color:var(--text-primary);font-weight:600;">{profile.name}</td></tr>
            <tr><td style="color:var(--text-secondary);padding:4px 0;">Programme</td>
                <td style="color:var(--cyan);font-weight:600;">{profile.program}</td></tr>
            <tr><td style="color:var(--text-secondary);padding:4px 0;">École</td>
                <td style="color:var(--text-primary);">{profile.school_location.name}</td></tr>
            <tr><td style="color:var(--text-secondary);padding:4px 0;">Chronotype</td>
                <td style="color:var(--text-primary);">{profile.chronotype.capitalize()}</td></tr>
            <tr><td style="color:var(--text-secondary);padding:4px 0;">Sommeil cible</td>
                <td style="color:var(--text-primary);">{profile.sleep_goal_h}h / nuit</td></tr>
          </table>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="cl-card cl-card-orange">
          <div style="font-size:0.65rem;color:var(--text-muted);text-transform:uppercase;
                      letter-spacing:0.08em;margin-bottom:12px;">Sport & Emploi</div>
          <table style="width:100%;font-size:0.78rem;border-collapse:collapse;">
            <tr><td style="color:var(--text-secondary);padding:4px 0;width:40%;">Sport</td>
                <td style="color:var(--orange);font-weight:600;">{profile.sport}</td></tr>
            <tr><td style="color:var(--text-secondary);padding:4px 0;">Niveau</td>
                <td style="color:var(--text-primary);">{profile.sport_level}</td></tr>
            <tr><td style="color:var(--text-secondary);padding:4px 0;">Club</td>
                <td style="color:var(--text-primary);">{profile.sport_location.name}</td></tr>
            <tr><td style="color:var(--text-secondary);padding:4px 0;">Employeur</td>
                <td style="color:var(--text-primary);">{profile.employer}</td></tr>
            <tr><td style="color:var(--text-secondary);padding:4px 0;">Heures/sem</td>
                <td style="color:var(--orange);font-weight:600;">{profile.job_hours_week}h</td></tr>
          </table>
        </div>
        """, unsafe_allow_html=True)

    # Load JSON
    json_path = ROOT / "data" / "sample_profile.json"
    if json_path.exists():
        with open(json_path) as f:
            raw = f.read()
        with st.expander("📄 sample_profile.json — Voir la source", expanded=False):
            st.code(raw, language="json")


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():
    # Load data
    try:
        profile, week = build_schedule()
    except Exception as e:
        st.error(f"Engine error: {e}")
        st.exception(e)
        return

    # Terminal header
    st.markdown(f"""
    <div class="terminal-header">
      <div class="terminal-dots">
        <div class="terminal-dot dot-red"></div>
        <div class="terminal-dot dot-yellow"></div>
        <div class="terminal-dot dot-green"></div>
      </div>
      <div class="terminal-title">
        Chrono<span>Life</span>
        <span style="font-size:1rem;color:var(--text-secondary);margin-left:12px;
                     font-weight:400;font-family:var(--font-mono);">
          v1.0 // {profile.name}
        </span>
      </div>
      <div class="terminal-sub">
        {profile.program} &nbsp;·&nbsp; {profile.sport} Haut Niveau &nbsp;·&nbsp; {profile.employer}
        &nbsp;&nbsp;|&nbsp;&nbsp;
        Wellness: <span style="color:{'#00ff88' if week.wellness.recovery_score >= 60 else '#ff9900'};">
          {week.wellness.recovery_score}/100
        </span>
        &nbsp;&nbsp;
        Status: <span style="color:var(--cyan);">
          {week.wellness.recovery_status.value.upper()}
        </span>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # Sidebar + navigation
    page = render_sidebar(profile, week)

    # Page routing
    if "Chronogramme" in page:
        render_schedule(week)
    elif "Wellness" in page:
        render_wellness(week)
    elif "Mobilité" in page:
        render_mobility(week)
    elif "Profil" in page:
        render_profile(profile, week)


if __name__ == "__main__":
    main()
