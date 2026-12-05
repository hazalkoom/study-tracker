"""Economy, XP, themes, quests, badges, and recommendation balance constants."""
from datetime import datetime

# ── Economy balance knobs ──
# ECON_COST_MULT scales everything Nerds are SPENT on; STUDY_NERDS_MULT scales
# Nerds EARNED from studying, level-ups and mastery.
ECON_COST_MULT = 12.0
STUDY_NERDS_MULT = 6.0

# ── XP & Leveling curve ──
# xp_for_level(L) = int(XP_CURVE_BASE * (L ** XP_CURVE_EXPONENT)) + XP_CURVE_FLAT
# Uncapped, always costs a bit more per level. Current tuning: Lv5 ~7h,
# Lv10 ~34h, Lv15 ~82h, Lv20 ~150h, Lv30 ~375h, Lv50 ~1160h of study.
XP_CURVE_BASE = 35
XP_CURVE_EXPONENT = 1.22
XP_CURVE_FLAT = 40

# ── Focus XP (the primary/best-paying source - keep it that way) ──
# XP = minutes * (1 + difficulty / SELF_STUDY_DIFFICULTY_DIVISOR) * status_mult
# At difficulty 5/10 Done, this is 1.25 XP/min (75 XP/hour); at 10/10 Done,
# 1.5 XP/min (90 XP/hour). Raise SELF_STUDY_DIFFICULTY_DIVISOR to flatten
# the difficulty bonus, lower it to reward hard subjects more.
SELF_STUDY_DIFFICULTY_DIVISOR = 20.0
SELF_STUDY_STATUS_MULT_DONE = 1.0
SELF_STUDY_STATUS_MULT_PARTIAL = 0.5
SELF_STUDY_STATUS_MULT_SKIPPED = 0.0

# ── Attendance / Exam XP (flat, not time-scaled) ──
ATTENDANCE_XP_PRESENT = 8
ATTENDANCE_XP_PARTIAL = 4
EXAM_XP_BASE = 20            # awarded for any completed ("done") exam
EXAM_XP_SCORE_BONUS_MAX = 30 # additional, scaled by score/20 (a 20/20 exam gets the full bonus)

# Attendance statuses. "teacher_absent" (the lesson was cancelled/the
# teacher didn't show) is deliberately NOT "absent" - it earns no XP
# (no lesson happened) but also doesn't count against the student in
# attendance-rate stats/badges/recommendations, since it wasn't their
# doing. See REC_ATTENDANCE_RATE_WARNING_PCT usage in get_recommendations
# and the "attendance" badge in compute_badge_progress - both only look
# at the student's own present/partial/absent, teacher_absent is excluded
# from those denominators entirely.
ATTENDANCE_STATUSES = ["present", "partial", "absent", "teacher_absent"]

# Lesson/attendance type codes stay "C"/"TD"/"TP" in stored data (so
# existing records never need migrating), but display everywhere as
# Lesson / Guided Work / Lab.
LESSON_TYPE_LABELS = {"C": "Lesson", "TD": "Guided Work", "TP": "Lab"}

# ── Login / Streak XP ──
LOGIN_XP_DAILY = 10
LOGIN_XP_STREAK_BONUS = 50           # awarded INSTEAD of the daily amount every Nth day
LOGIN_XP_STREAK_BONUS_EVERY = 7      # ...on every 7th consecutive login day

# ── Achievement/Mastery Tiers (shared 10-tier ladder: Bachelor's I
# through Laureate) ──
TIERS = ["Bachelor's I", "Bachelor's II", "Bachelor's III", "Master's I", "Master's II",
         "Master's III", "PhD I", "PhD II", "PhD III", "Laureate"]
TIER_XP = [30, 80, 180, 350, 650, 1200, 2200, 4000, 7000, 12000]           # XP awarded per badge tier reached
MASTERY_TIER_XP = [20, 50, 120, 250, 500, 900, 1600, 3000, 5200, 9000]     # XP awarded per mastery tier reached
# Done-minutes needed (per subject/skill/category) to REACH each mastery
# tier - shared by compute_mastery() and the Finance Ledger's mastery-
# crossing simulation (compute_mastery_ledger_entries) so both agree on
# exactly which day a tier was reached.
MASTERY_MINUTE_THRESHOLDS = [60, 300, 900, 2400, 6000, 12000, 24000, 45000, 80000, 140000]

# ── Badge definitions - copy-paste a block below to add a new badge.
# thresholds_* must have exactly 10 ascending values (one per TIERS
# entry above). Pick ONE of thresholds_min / thresholds_count /
# thresholds_days depending on what the badge tracks. ──
BADGE_DEFS = [
    {"id": "hours", "label": "Study Hours", "icon": "", "thresholds_min": [60, 300, 900, 2400, 6000, 15000, 36000, 72000, 132000, 240000]},
    {"id": "streak", "label": "Study Streak", "icon": "", "thresholds_days": [2, 3, 5, 7, 14, 30, 60, 100, 180, 365]},
    {"id": "early_bird", "label": "Early Bird", "icon": "", "thresholds_count": [1, 3, 7, 15, 30, 60, 120, 250, 450, 800]},
    {"id": "night_owl", "label": "Night Owl", "icon": "", "thresholds_count": [1, 3, 7, 15, 30, 60, 120, 250, 450, 800]},
    {"id": "attendance", "label": "Perfect Attendance", "icon": "", "thresholds_count": [5, 15, 30, 60, 120, 250, 500, 1000, 1800, 3200]},
    {"id": "exam_ace", "label": "Exam Ace", "icon": "", "thresholds_count": [1, 2, 4, 7, 12, 20, 35, 60, 100, 160]},
    {"id": "comeback", "label": "Comeback Kid", "icon": "", "thresholds_count": [1, 2, 4, 7, 12, 20, 35, 50, 75, 110]},
    {"id": "well_rounded", "label": "Well-Rounded", "icon": "", "thresholds_count": [1, 2, 4, 8, 15, 25, 40, 60, 90, 130]},
    {"id": "variety", "label": "Subject Variety", "icon": "", "thresholds_count": [2, 4, 6, 9, 13, 18, 25, 35, 48, 65]},
    {"id": "weekend", "label": "Weekend Warrior", "icon": "", "thresholds_count": [1, 3, 7, 15, 30, 60, 120, 250, 450, 800]},
    {"id": "marathon", "label": "Marathoner", "icon": "", "thresholds_count": [1, 3, 6, 12, 20, 35, 60, 100, 150, 220]},
    {"id": "login_streak", "label": "Loyal Login", "icon": "", "thresholds_days": [3, 7, 14, 30, 60, 100, 180, 365, 600, 900]},
    # ── Activity-time badges - see activity_log/compute_activity_totals.
    # Deliberately smaller minute thresholds than "hours" (focus):
    # music/video are a genuinely optional, lighter-touch activity, and
    # app_time counts every minute the app is simply OPEN on any page
    # (not actively studying), which naturally accumulates much faster.
    {"id": "music_time", "label": "Melomaniac", "icon": "", "thresholds_min": [15, 60, 180, 420, 900, 1800, 3600, 7200, 14400, 28800]},
    {"id": "video_time", "label": "Cinephile", "icon": "", "thresholds_min": [15, 60, 180, 420, 900, 1800, 3600, 7200, 14400, 28800]},
    {"id": "app_time", "label": "Dedicated", "icon": "", "thresholds_min": [60, 300, 900, 2400, 6000, 15000, 36000, 72000, 132000, 240000]},
]
# Badge *behavior* thresholds - the raw definitions of what counts
# toward each badge above (as opposed to the tier thresholds, which
# are how MUCH of it earns which tier).
BADGE_EARLY_BIRD_HOUR_CUTOFF = 8     # sessions starting before this hour count as "early"
BADGE_NIGHT_OWL_HOUR_CUTOFF = 22     # sessions starting at/after this hour (or before 4am) count as "night"
BADGE_NIGHT_OWL_EARLY_MORNING_CUTOFF = 4
BADGE_MARATHON_MIN_MINUTES = 120     # a single session at/above this length counts as a "marathon"
BADGE_WEEKEND_WEEKDAY_CUTOFF = 5     # Python weekday() >= this is Sat/Sun
BADGE_COMEBACK_GAP_DAYS = 5          # gap between study days that counts as a "comeback"
BADGE_EXAM_ACE_MIN_SCORE = 16        # out of 20

# ── Weekly Quests - copy-paste a block below to add a new quest. Each
# quest's `id` must match a key computed in compute_quest_progress(). ──
QUEST_DEFS = [
    {"id": "days3", "label": "Study on 3+ different days this week", "xp": 40},
    {"id": "hours5", "label": "Log 5+ hours of focus this week", "xp": 60},
    {"id": "variety2", "label": "Study 2+ different subjects/skills this week", "xp": 40},
    {"id": "attendance3", "label": "Log attendance for 3+ classes this week", "xp": 30},
]
QUEST_DAYS3_MIN_DAYS = 3
QUEST_HOURS5_MIN_HOURS = 5
QUEST_VARIETY2_MIN_ITEMS = 2
QUEST_ATTENDANCE3_MIN_LOGGED = 3

# Cosmetic themes - copy a block below to add a new one. `id` must
# match a [data-theme="..."] block in styles.css. Unlocks by `level`,
# by `price` (purchasable in the Market), or both; level 0 means
# purchase-only. `background` is optional, skipped if missing on disk.
# `effect` applies a small animation class via body.theme-effect-<id>,
# see THEME_EFFECT_CLASSES below. Premium themes cost more, unlock
# later, and get richer bespoke effects. VAULT_THEME_CATALOG below
# holds the fully hidden top tier, granted only through a future Quest
# Book, never returned from here.
THEME_CATALOG = [
    {"id": "sakura", "label": "Sakura", "level": 1, "background": "sakurabackground", "effect": "particle-drift"},
    {"id": "light", "label": "Light", "level": 1, "background": "lightbackground", "effect": "sharp-snap"},
    {"id": "dark", "label": "Dark", "level": 1, "background": "darkbackground", "effect": "glow-breathe"},
    {"id": "breeze", "label": "Breeze", "level": 5, "background": "breezebackground", "effect": "sway-idle"},
    {"id": "midnight", "label": "Midnight", "level": 10, "background": "midnightbackground", "effect": "glow-breathe"},
    {"id": "forest", "label": "Forest", "level": 15, "background": "forestbackground", "effect": "sway-idle"},
    {"id": "sunset", "label": "Sunset", "level": 20, "background": "sunsetbackground", "effect": "warm-pulse"},
    {"id": "ocean", "label": "Ocean", "level": 25, "background": "oceanbackground", "effect": "ripple-fill"},
    {"id": "rosegold", "label": "Rose Gold", "level": 30, "background": "rosegoldbackground", "effect": "glow-breathe"},
    {"id": "autumn", "label": "Autumn", "level": 40, "background": "autumnbackground", "effect": "particle-drift"},
    {"id": "cyberpunk", "label": "Cyberpunk", "level": 50, "background": "cyberpunkbackground", "effect": "glitch-pulse"},
    {"id": "nord", "label": "Nord", "level": 65, "background": "nordbackground", "effect": "compact-density"},
    {"id": "mono", "label": "Mono", "level": 80, "background": "monobackground", "effect": "sharp-snap"},
    {"id": "candy", "label": "Candy", "level": 100, "background": "candybackground", "effect": "warm-pulse"},
    {"id": "coffee", "label": "Coffee", "level": 125, "background": "coffeebackground", "effect": "warm-pulse"},
    {"id": "aurora", "label": "Aurora", "level": 0, "price": 4000, "background": "aurorabackground", "effect": "ripple-fill"},
    {"id": "velvet", "label": "Velvet", "level": 0, "price": 5200, "background": "velvetbackground", "effect": "glow-breathe"},

    # ── New standard shop themes ──
    {"id": "obsidian", "label": "Obsidian Glass", "level": 0, "price": 3000, "background": "obsidianbackground", "effect": "sharp-snap"},
    {"id": "citrus", "label": "Citrus Grove", "level": 0, "price": 3000, "background": "citrusbackground", "effect": "particle-drift"},
    {"id": "copperline", "label": "Copperline", "level": 0, "price": 3500, "background": "copperlinebackground", "effect": "glow-breathe"},
    {"id": "orchard", "label": "Orchard", "level": 0, "price": 3800, "background": "orchardbackground", "effect": "sway-idle"},

    # ── Premium tier (4-5 truly special) - each carries its OWN unique
    # effect id (not one of the shared THEME_EFFECT_CLASSES) since these
    # are meant to feel like nothing else in the app; see the matching
    # bespoke .theme-effect-<id> block in styles.css for each.
    {"id": "wisteria_dream", "label": "Wisteria Dream", "level": 150, "background": "wisteriadreambackground", "effect": "wisteria_dream", "premium": True},
    {"id": "starfall", "label": "Starfall", "level": 180, "background": "starfallbackground", "effect": "starfall", "premium": True},
    {"id": "gilded_bloom", "label": "Gilded Bloom", "level": 0, "price": 18000, "background": "gildedbloombackground", "effect": "gilded_bloom", "premium": True},
    {"id": "void_bloom", "label": "Void Bloom", "level": 0, "price": 22000, "background": "voidbloombackground", "effect": "void_bloom", "premium": True},
    {"id": "phoenix_ember", "label": "Phoenix Ember", "level": 0, "price": 26000, "background": "phoenixemberbackground", "effect": "phoenix_ember", "premium": True},
]

for _t in THEME_CATALOG:
    if _t.get("price"):
        _t["price"] = int(_t["price"] * ECON_COST_MULT)

# Vault themes, the top hidden tier. Never included in unlocked_themes
# and can't be reached through leveling or the Market, only through a
# future Quest Book granting one directly. The id/label/background/
# effect listing is still returned as vault_theme_catalog in
# gamification_status() so it can be previewed (see startThemePreview
# in app.js), which never grants ownership, same as previewing any
# other locked theme. Copy a block to add a new one, no other code
# needs to change. Every vault theme gets its own bespoke effect (see
# styles.css), these are the rarest themes in the game.
VAULT_THEME_CATALOG = [
    {"id": "vault_eclipse_court", "label": "Eclipse Court", "background": "eclipsecourtbackground", "effect": "vault_eclipse_court"},
    {"id": "vault_marrow_garden", "label": "Marrow Garden", "background": "marrowgardenbackground", "effect": "vault_marrow_garden"},
    {"id": "vault_glass_monsoon", "label": "Monsoon", "background": "glassmonsoonbackground", "effect": "vault_glass_monsoon"},
    {"id": "vault_gold_leaf_requiem", "label": "Gold Leaf Requiem", "background": "goldleafrequiembackground", "effect": "vault_gold_leaf_requiem"},
    {"id": "vault_cathedral_static", "label": "Cathedral Static", "background": "cathedralstaticbackground", "effect": "vault_cathedral_static"},
    {"id": "vault_paper_lantern_sea", "label": "Paper Lantern Sea", "background": "paperlanternseabackground", "effect": "vault_paper_lantern_sea"},
    {"id": "vault_iron_orchid", "label": "Iron Orchid", "background": "ironorchidbackground", "effect": "vault_iron_orchid"},
    {"id": "vault_permafrost_atrium", "label": "Permafrost Atrium", "background": "permafrostatriumbackground", "effect": "vault_permafrost_atrium"},
    {"id": "vault_bioluminal_reef", "label": "Bioluminal Reef", "background": "bioluminalreefbackground", "effect": "vault_bioluminal_reef"},
    {"id": "vault_last_ember_kingdom", "label": "Last Ember Kingdom", "background": "lastemberkingdombackground", "effect": "vault_last_ember_kingdom"},
]

# Reusable "practical" per-theme behaviors - a small, closed set applied
# to existing UI elements client-side (see THEME_EFFECT_CLASSES / the
# theme-effect-* CSS rules) rather than a bespoke animation per theme.
# glitch-pulse: level-up/XP bar gets a brief digital-glitch flicker instead of a plain pulse
# ripple-fill: progress bars fill with a soft rippling wave instead of a flat sweep
# sway-idle: cards (esp. Botanarium plant cards) gently sway/idle
# glow-breathe: accent glows slowly breathe in/out instead of staying static
# warm-pulse: buttons/highlights pulse with a warm, slow heartbeat
# sharp-snap: transitions shorten and sharpen app-wide; minimal, snappy, no glow
# particle-drift: soft drifting particles (petals/leaves/embers) over the background layer
# compact-density: data-heavy pages (Stats/Finance) tighten spacing/padding
THEME_EFFECT_CLASSES = [
    "glitch-pulse", "ripple-fill", "sway-idle", "glow-breathe",
    "warm-pulse", "sharp-snap", "particle-drift", "compact-density",
]

# Theme perks, the mechanical (not visual) side of premium/vault
# themes. Applied like a Botanarium plant's session bonus (see
# compute_plant_session_multipliers), but each theme has its own
# trigger rather than a flat bonus. Only the currently active theme's
# perk applies (cfg["active_theme"]); switching away stops it
# immediately. Stacks with plant/collection bonuses, never with
# another theme.
#
# type values:
#   flat - always-on XP%/Nerds%, no condition
#   dawn - sessions STARTING before hour_cutoff
#   dusk - sessions STARTING at/after hour_cutoff
#   weekend - sessions logged on Sat/Sun
#   difficulty - scales with THIS session's own difficulty/10, per point
#   long_session - sessions at/above min_minutes
#   streak - scales with current study-day streak, per day, capped at max_days
THEME_PERKS = {
    "wisteria_dream":  {"name": "Dawnbound", "type": "dawn", "hour_cutoff": 8, "xp_pct": 8.0, "nerds_pct": 0.0,
                         "desc": "Dawnbound: +8% XP on sessions started before 08:00, while active."},
    "starfall":        {"name": "Starlit", "type": "dusk", "hour_cutoff": 22, "xp_pct": 0.0, "nerds_pct": 8.0,
                         "desc": "Starlit: +8% Nerds on sessions started at/after 22:00, while active."},
    "gilded_bloom":    {"name": "Gilded Devotion", "type": "streak", "xp_pct_per_day": 0.3, "nerds_pct_per_day": 0.3, "max_days": 20,
                         "desc": "Blooms with dedication: +0.3% XP and +0.3% Nerds per current study-streak day (caps at 20 days, +6%/+6% max), while active."},
    "void_bloom":      {"name": "Hunger of the Void", "type": "difficulty", "xp_pct_per_point": 0.4, "nerds_pct_per_point": 0.0,
                         "desc": "Feeds on hard subjects: +0.4% XP per point of that session's difficulty (up to +4% at difficulty 10/10), while active."},
    "phoenix_ember":   {"name": "Rekindled", "type": "long_session", "min_minutes": 90, "xp_pct": 0.0, "nerds_pct": 10.0,
                         "desc": "Rekindles on long sessions: +10% Nerds on sessions of 90+ minutes, while active."},

    "vault_eclipse_court":        {"name": "Court in Session", "type": "weekend", "xp_pct": 10.0, "nerds_pct": 10.0,
                                    "desc": "Court convenes on weekends: +10% XP and +10% Nerds on sessions logged Sat/Sun, while active."},
    "vault_marrow_garden":        {"name": "Deep Roots", "type": "difficulty", "xp_pct_per_point": 0.0, "nerds_pct_per_point": 0.5,
                                    "desc": "Grows richest from hard soil: +0.5% Nerds per point of session difficulty (up to +5% at 10/10), while active."},
    "vault_glass_monsoon":        {"name": "Stormfront", "type": "dusk", "hour_cutoff": 20, "xp_pct": 8.0, "nerds_pct": 8.0,
                                    "desc": "Storms roll in after dusk: +8% XP and +8% Nerds on sessions started at/after 20:00, while active."},
    "vault_gold_leaf_requiem":    {"name": "Gilded Chain", "type": "streak", "xp_pct_per_day": 0.4, "nerds_pct_per_day": 0.0, "max_days": 20,
                                    "desc": "Each unbroken day gilds it further: +0.4% XP per current study-streak day (caps at 20 days, +8% max), while active."},
    "vault_cathedral_static":     {"name": "First Light Toll", "type": "dawn", "hour_cutoff": 8, "xp_pct": 0.0, "nerds_pct": 10.0,
                                    "desc": "Rings loudest at first light: +10% Nerds on sessions started before 08:00, while active."},
    "vault_paper_lantern_sea":    {"name": "Night Drift", "type": "long_session", "min_minutes": 90, "xp_pct": 8.0, "nerds_pct": 8.0,
                                    "desc": "Drifts furthest on long nights: +8% XP and +8% Nerds on sessions of 90+ minutes, while active."},
    "vault_iron_orchid":          {"name": "Pressure Bloom", "type": "difficulty", "xp_pct_per_point": 0.5, "nerds_pct_per_point": 0.5,
                                    "desc": "Blooms under pressure: +0.5% XP and +0.5% Nerds per point of session difficulty (up to +5%/+5% at 10/10), while active."},
    "vault_permafrost_atrium":    {"name": "Permafrost Mind", "type": "flat", "xp_pct": 9.0, "nerds_pct": 0.0,
                                    "desc": "Unconditional +9% XP on every session while active - the strongest flat XP-only perk in the game."},
    "vault_bioluminal_reef":      {"name": "Deep Glow", "type": "flat", "xp_pct": 0.0, "nerds_pct": 9.0,
                                    "desc": "Unconditional +9% Nerds on every session while active - the strongest flat Nerds-only perk in the game."},
    "vault_last_ember_kingdom":   {"name": "Kingdom's Flame", "type": "streak", "xp_pct_per_day": 0.5, "nerds_pct_per_day": 0.5, "max_days": 20,
                                    "desc": "The kingdom's embers grow with every unbroken day: +0.5% XP and +0.5% Nerds per current study-streak day (caps at 20 days, +10%/+10% max) - the top vault all-rounder, while active."},
}

def compute_theme_session_multipliers(cfg, record_like, streak_current=0):
    """(xp_mult, nerds_mult) from the person's currently ACTIVE theme's
    perk (see THEME_PERKS), evaluated against ONE session (`record_like`
    needs minutes/difficulty/date/created, same shape used by
    compute_plant_session_multipliers) - unique per-theme trigger
    conditions, exactly like plant bonuses. `streak_current` (the
    person's current study-day streak - see compute_streak) is passed in
    by the caller rather than recomputed here, since several call sites
    apply this across many records in a loop and streak is the same
    value for all of them in a single pass."""
    theme_id = (cfg or {}).get("active_theme")
    perk = THEME_PERKS.get(theme_id)
    if not perk:
        return 1.0, 1.0
    ptype = perk.get("type", "flat")
    xp_pct = 0.0
    nerds_pct = 0.0
    if ptype == "flat":
        xp_pct, nerds_pct = perk.get("xp_pct", 0), perk.get("nerds_pct", 0)
    elif ptype == "dawn":
        created = record_like.get("created", "")
        hour = int(created[11:13]) if created and len(created) >= 13 else None
        if hour is not None and hour < perk.get("hour_cutoff", 8):
            xp_pct, nerds_pct = perk.get("xp_pct", 0), perk.get("nerds_pct", 0)
    elif ptype == "dusk":
        created = record_like.get("created", "")
        hour = int(created[11:13]) if created and len(created) >= 13 else None
        if hour is not None and hour >= perk.get("hour_cutoff", 20):
            xp_pct, nerds_pct = perk.get("xp_pct", 0), perk.get("nerds_pct", 0)
    elif ptype == "weekend":
        try:
            if datetime.strptime(record_like.get("date", ""), "%Y-%m-%d").weekday() >= 5:
                xp_pct, nerds_pct = perk.get("xp_pct", 0), perk.get("nerds_pct", 0)
        except Exception:
            pass
    elif ptype == "difficulty":
        diff = record_like.get("difficulty", 5)
        xp_pct = perk.get("xp_pct_per_point", 0) * diff
        nerds_pct = perk.get("nerds_pct_per_point", 0) * diff
    elif ptype == "long_session":
        if record_like.get("minutes", 0) >= perk.get("min_minutes", 90):
            xp_pct, nerds_pct = perk.get("xp_pct", 0), perk.get("nerds_pct", 0)
    elif ptype == "streak":
        days = min(max(0, streak_current), perk.get("max_days", 20))
        xp_pct = perk.get("xp_pct_per_day", 0) * days
        nerds_pct = perk.get("nerds_pct_per_day", 0) * days
    return 1.0 + xp_pct / 100.0, 1.0 + nerds_pct / 100.0

# ── Title Tiers - copy-paste a block below to add a new title. Must
# stay sorted ascending by level; the highest entry <= current level
# is used. ──
TITLE_TIERS = [
    (1, "Novice Scholar"), (5, "Diligent Student"), (10, "Focused Learner"),
    (20, "Dedicated Apprentice"), (30, "Skilled Researcher"), (45, "Adept Scholar"),
    (60, "Expert Analyst"), (80, "Master of Study"), (100, "Grandmaster Scholar"),
    (130, "Sage"), (160, "Luminary"), (200, "Archmage of Diligence"),
]

# ── Smart Recommendations thresholds ──
REC_MIN_EXAM_HISTORY_FOR_ML = 4            # fewer scored exams than this -> cold-start heuristic instead of regression
REC_SOON_MULTIPLIER_WITHIN_7_DAYS = 1.6
REC_SOON_MULTIPLIER_WITHIN_14_DAYS = 1.2
REC_PREDICTED_SCORE_WARNING = 12           # predicted score below this -> warning-level recommendation
REC_PREDICTED_SCORE_WARNING_URGENT = 10    # below this -> "warning" type instead of "info"
REC_PREDICTED_SCORE_SOON_THRESHOLD = 15    # within 5 days AND below this score also triggers a warning
REC_PREDICTED_SCORE_SOON_DAYS = 5
REC_NO_UPCOMING_EXAM_SCORE_THRESHOLD = 11  # no exam scheduled yet, but pace looks low for the subject's difficulty
REC_NO_UPCOMING_EXAM_MIN_DIFFICULTY = 6
REC_COLD_START_MIN_DIFFICULTY = 6          # cold-start warning only applies to subjects at/above this difficulty
REC_COLD_START_STUDY_RATIO = 0.65          # ...and only if studied less than this fraction of your own average
REC_ATTENDANCE_RATE_WARNING_PCT = 70       # attendance rate below this % triggers a warning
REC_SPACED_REPETITION_BASE_INTERVAL_DAYS = 10  # interval = max(MIN, BASE - difficulty)
REC_SPACED_REPETITION_MIN_INTERVAL_DAYS = 2
REC_MAX_RECOMMENDATIONS_SHOWN = 15

# ── Nerds Economy ──
# Nerds is the spendable currency (garden/zoo/cosmetics - not yet built).
# Kept deliberately grounded relative to XP: studying is, and must stay,
# the best Nerds-per-hour activity in the game. Everything below is
# priced/tuned against the anchor "1 hour of Done, difficulty-5 study ≈
# 36 Nerds" - future passive-income sources (plants/animals) should be
# capped well under that per hour, not compete with it.
#
# Focus Nerds mirror the XP formula's shape exactly (same
# minutes/difficulty/status structure) so the two currencies always move
# together - a session that earns more XP also earns more Nerds, never
# a mismatch.
NERDS_PER_MINUTE_BASE = 0.6 * STUDY_NERDS_MULT                 # at difficulty 5/10, Done: 0.6*1.25 = 0.75 Nerds/min = 45 Nerds/hour
NERDS_DIFFICULTY_DIVISOR = 20.0             # same shape as SELF_STUDY_DIFFICULTY_DIVISOR - harder subjects pay a bit more
NERDS_STATUS_MULT_DONE = 1.0
NERDS_STATUS_MULT_PARTIAL = 0.5
NERDS_STATUS_MULT_SKIPPED = 0.0

# Level-up Nerds - a one-time bonus awarded for EACH level reached
# (levels 2..current), same progressively-more-expensive shape as the
# XP curve. compute_levelup_nerds(level) is CUMULATIVE across every
# level-up from 2 up to `level` - e.g. reaching Lv20 nets ~160 Nerds
# for that specific level-up, but ~1,700 Nerds total when you sum every
# level-up bonus along the way from Lv1. That's intentionally a
# meaningful chunk, but still well under what studying itself pays to
# reach that level (~150h of study to reach Lv20 already earns ~6,750
# Nerds at the base study rate) - level-ups are a bonus layered on top
# of studying, never a replacement for it.
NERDS_LEVELUP_BASE = int(6 * STUDY_NERDS_MULT)
NERDS_LEVELUP_EXPONENT = 1.08
NERDS_LEVELUP_FLAT = int(8 * STUDY_NERDS_MULT)

# Mastery tier Nerds - awarded once per mastery tier reached, per
# subject/skill (mirrors MASTERY_TIER_XP's shape/scale, just converted
# to the Nerds side of the economy at roughly the same XP:Nerds ratio
# as studying itself, ~45:36 ≈ 0.8).
MASTERY_TIER_NERDS = [int(x * STUDY_NERDS_MULT) for x in [15, 40, 95, 200, 400, 720, 1280, 2400, 4160, 7200]]


# ── Misc / System ──
TRASH_MAX_ENTRIES = 20                     # how many recent deletions the undo trash keeps
INVENTORY_SLOT_COUNT = 1                   # fixed grid size shown in the Inventory page
DEFAULT_ATTENDANCE_MINUTES_FALLBACK = 90   # used when a schedule slot's start/end time can't be parsed
DEFAULT_ML_MIN_RECORDS = 30                # config default for a profile's "ml_min_records" field
