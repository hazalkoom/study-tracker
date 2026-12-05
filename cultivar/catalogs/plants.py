"""Botanarium plant definitions, harvest economy, collections, and passive yields."""
from cultivar.catalogs.balance import ECON_COST_MULT, STUDY_NERDS_MULT

# ── Botanarium (plants) ──
# A plant is acquired from a seed (bought in the Market, or found via a
# plant's own "Seedy"-style trait). It grows from Level 1 to
# PLANT_MAX_LEVEL purely from hours of studying/working - no separate
# "watering" action - optionally sped up by Fertilizer (bought with
# Nerds, stacks). Levels are deliberately reachable in a medium-term
# timeframe (weeks, not months); Prestige tiers ABOVE max level are the
# actual long-term sink, growing steeper forever like the XP curve.
#
# Sprite stage N (watermelonN.png) maps directly to Level N+1 - e.g.
# watermelon0.png (a freshly-planted seed) IS Level 1; watermelon4.png
# (full maturity) IS Level 5. sprites[level-1] always gives the right file.
PLANT_MAX_LEVEL = 5   # legacy ceiling - kept only as the array size for PLANT_LEVEL_COLORS.
                       # Actual per-plant max level is plant_max_level(plant_def)
                       # (= len(level_bonus_defs)). Watermelon has 5 levels; every
                       # plant added since has 4 - both work through the same code.

def plant_max_level(plant_def):
    return len(plant_def["level_bonus_defs"])

# Visual/identity color per growth level (1..PLANT_MAX_LEVEL) - used on
# every plant card, the level chip, and the Book of Wonders so the same
# color always means the same level at a glance, across every plant.
PLANT_LEVEL_COLORS = ["#8bc34a", "#5a9e3d", "#2e7d32", "#f9a825", "#e64a19"]

# ── Harvest system (max-level plants only) ──
# Once a plant reaches its max level, it can additionally be HARVESTED
# for a text-only Fruit item (separate from passive Nerds yield) every
# HARVEST_GROWTH_HOURS_INTERVAL growth-hours it accrues past reaching
# max level. Harvesting locks that plant's growth-hour accrual (toward
# its NEXT harvest only - passive Nerds yield keeps working normally)
# for HARVEST_LOCKOUT_HOURS, during which its sprite swaps to
# "<sprites_dir>/<id>h.png" (the depleted/fruit-less look) instead of
# its normal max-level sprite. A harvest is REFUSED (not queued, not
# overflowed) if there's no inventory slot free for a brand new fruit
# type - see the inventory-slot economy below.
HARVEST_GROWTH_HOURS_INTERVAL = 5.0
HARVEST_LOCKOUT_HOURS = 1.0

# Prestige tiers (past PLANT_MAX_LEVEL) reuse the SAME 10-tier color
# ladder as badges/mastery - one consistent "achievement color" language
# across the whole app, rather than inventing a second palette.
PLANT_PRESTIGE_COLORS = ["#8a8a8a", "#a3672f", "#b9c2cc", "#e0b23a", "#4fd6c4",
                          "#2ecc71", "#5fc9f8", "#c9a4ff", "#ff6ec7", "#ffd700"]
PLANT_PRESTIGE_NAMES = ["Prestige I", "Prestige II", "Prestige III", "Prestige IV", "Prestige V",
                         "Prestige VI", "Prestige VII", "Prestige VIII", "Prestige IX", "Prestige X"]
# Cumulative growth-hours needed, ABOVE the hours required for max level,
# to reach prestige tier n: int(PLANT_PRESTIGE_HOURS_BASE * n ** PLANT_PRESTIGE_HOURS_EXPONENT).
# Tier 1 lands at a real but reachable "next big goal"; each tier after
# that costs meaningfully more, uncapped - the actual long-term sink.
PLANT_PRESTIGE_HOURS_BASE = 40
PLANT_PRESTIGE_HOURS_EXPONENT = 1.5

# Each Prestige tier reached grants ONE buff point, spendable on any ONE
# of a plant's 5 level-bonuses to permanently increase its magnitude by
# the increment below. Points can stack into the same bonus repeatedly.
PRESTIGE_BUFF_POINT_INCREMENTS = {
    "refreshing": 1.0,      # +1% XP (on top of the base 5%) per point
    "voluminous": 0.5,      # +0.5% claimable Nerds per point
    "seedy": 0.5,           # +0.5% seed-drop chance per point
    "fast_grower": 1.0,     # +1% passive yield rate per point
    "hydration": 1.0,       # +1% XP&Nerds (summer) per point
    "frosty": 1.0,          # +1% XP&Nerds (winter) per point - real cold-storage/frost-sweetened crops only
    "dawn_grower": 1.0,     # +1% XP&Nerds (sessions started before DAWN_GROWER_HOUR_CUTOFF) per point
    "dusk_grower": 1.0,     # +1% XP&Nerds (sessions started at/after DUSK_GROWER_HOUR_CUTOFF) per point
    "spicy": 0.15,          # +0.15% XP&Nerds PER DIFFICULTY POINT (so effectively up to +1.5% at difficulty 10) per prestige point
    "bountiful": 0.5,       # +0.5% reduction to this plant's harvest-hours requirement per point
    "hardy": 1.0,           # +1% softening of this plant's specific-neglect yield penalty per point
    "warden": 0.5,          # +0.5 extra day added to this plant's specific-neglect window per point
    "fruitful": 0.5,        # +0.5% chance of a bonus second fruit on harvest per point
    "stocky": 0.5,          # +0.5 extra passive-yield storage-cap hour for this plant per point
    "thrifty": 1.0,         # +1% Fertilizer cost reduction for this plant per point
    "richseed": 1.0,        # +1% seed sell-price bonus for this plant's seed per point
}

# Fertilizer - bought with Nerds, a TEMPORARY buff (not a permanent
# stack). One application boosts THIS plant's growth-hour accrual rate
# for FERTILIZER_DURATION_HOURS from the moment it's bought; after that
# window it reverts to normal speed and can be bought again any time
# there's no cap and no escalating cost, since it's not accumulating
# anything permanent. Applying it again while still active just
# refreshes the window back to a full FERTILIZER_DURATION_HOURS from
# now (not additive/stacking on top of itself). Affects LEVELING UP
# only - not the passive yield rate (that's what Fast Grower is for).
FERTILIZER_GROWTH_BONUS_PCT = 20         # +20% growth-hour rate while active
FERTILIZER_DURATION_HOURS = 24           # how long one application lasts
FERTILIZER_COST = int(45 * ECON_COST_MULT)                     # flat Nerds cost, every time

# Seeds - the Market's entry item. First seed of a given plant type
# plants it (if not already owned); any seed after that can only be
# spent on that plant's seed-upgrade track (see FAST_GROWER_* below) or
# sold back. Priced to be a real, but reachable, first goal.
SEED_SHOP_BUY_PRICE = int(750 * ECON_COST_MULT)
SEED_SHOP_SELL_PRICE = 120
# Fallback fruit sell price used when a plant def somehow omits its own
# fruit_sell_price (every PLANT_DEFS entry currently sets one explicitly,
# but botanarium_catalog/shop_catalog/shop_sell all reference this name
# as a safety-net default, so it must exist).
FRUIT_SELL_PRICE = 80

# Fast Grower (the Level 4 bonus) is upgraded with SEEDS, not Nerds
# each tier doubles the seed cost of the last (1,2,4,8,16 = 31 seeds to
# fully max). It boosts this plant's PASSIVE YIELD RATE (see below)
# "faster yield" means "produces its passive Nerds faster," stacking
# multiplicatively with Voluminous.
SEED_DROP_COOLDOWN_HOURS = 1.0   # at most one bonus-seed drop per plant per hour
FAST_GROWER_BASE_PCT = 1.0
FAST_GROWER_SEED_UPGRADE_PCT = 1.0      # + per seed-upgrade tier
FAST_GROWER_MAX_SEED_TIERS = 5
FAST_GROWER_SEED_TIER_BASE_COST = 1

# "Summer" for summer-conditional bonuses (Refreshing, Hydration)
# calendar months, Northern-hemisphere default. Adjust freely per your
# own hemisphere/preference.
SUMMER_MONTHS = [6, 7, 8]
WINTER_MONTHS = [12, 1, 2]
SPRING_MONTHS = [3, 4, 5]
AUTUMN_MONTHS = [9, 10, 11]              # adjust freely per hemisphere/preference, same note as SUMMER_MONTHS
REFRESHING_MIN_SESSION_MINUTES = 90     # Refreshing only applies to sessions at/above this length
DAWN_GROWER_HOUR_CUTOFF = 8              # sessions STARTING before this hour count as "dawn"
DUSK_GROWER_HOUR_CUTOFF = 20             # sessions STARTING at/after this hour count as "dusk"

# ── Plant Collections ──
# A "collection" is a themed group of plant IDs (e.g. every potato
# variety). When EVERY plant in a collection is owned AND at/above the
# collection's required_level, the collection grants a flat, YEAR-ROUND
# (not season-gated) XP%/Nerds% bonus to every focus session
# stacking additively with any active seasonal plant bonuses. Multiple
# completed collections stack.
PLANT_COLLECTIONS = [
    {
        "id": "potato_collection", "label": "Potato Cellar",
        "plant_ids": ['russetpotato', 'yukongoldpotato', 'peruvianpurplepotato', 'sweetpotato', 'cassava'],
        "required_level": 4,
        "domain_bonus_ids": ['voluminous', 'bountiful', 'hardy'], "domain_boost_pct": 25,
        "desc": "All 5 potato-family plants at max level. Amplifies EVERY owned potato-family plant's own Voluminous, Bountiful, and Hardy bonus values by +25% - the whole cellar reinforces each plant's bulk yield and keeping quality.",
    },
    {
        "id": "root_collection", "label": "Root Cellar",
        "plant_ids": ['daikonradish', 'carrot', 'parsnip', 'radish', 'beet', 'turnip', 'rutabaga'],
        "required_level": 4,
        "domain_bonus_ids": ['frosty', 'hardy', 'warden'], "domain_boost_pct": 25,
        "desc": "All 7 root vegetables at max level. Amplifies every owned root vegetable's own Frosty, Hardy, and Warden bonus values by +25% - a full winter cellar keeps every root colder and longer.",
    },
    {
        "id": "allium_collection", "label": "Allium Braid",
        "plant_ids": ['garlic', 'sweetonion', 'redonion', 'whiteonion', 'greenonion'],
        "required_level": 4,
        "domain_bonus_ids": ['hardy', 'thrifty', 'richseed'], "domain_boost_pct": 25,
        "desc": "All 5 alliums at max level. Amplifies every owned allium's own Hardy, Thrifty, and Richseed bonus values by +25% - a full braid of alliums keeps and multiplies together.",
    },
    {
        "id": "pepper_collection", "label": "Pepper Rack",
        "plant_ids": ['habanero', 'greenbellpepper', 'redbellpepper', 'orangebellpepper', 'yellowbellpepper', 'hotpepper'],
        "required_level": 4,
        "domain_bonus_ids": ['spicy', 'seedy', 'hydration'], "domain_boost_pct": 25,
        "desc": "All 6 peppers at max level. Amplifies every owned pepper's own Spicy, Seedy, and Hydration bonus values by +25% (bell peppers have no Spicy bonus to amplify, so they benefit through Hydration/Seedy instead).",
    },
    {
        "id": "melon_collection", "label": "Melon Patch",
        "plant_ids": ['honeydewmelon', 'cantaloupemelon', 'watermelon'],
        "required_level": 4,
        "domain_bonus_ids": ['hydration', 'fruitful'], "domain_boost_pct": 25,
        "desc": "Both melons AND Watermelon (at its own max, Level 5) all at max level. Amplifies each melon's own Hydration and Fruitful bonus values by +25% - Watermelon shares the same botanical family (Cucurbitaceae) and the same real-world identity as an exceptionally water-rich fruit.",
    },
    {
        "id": "squash_collection", "label": "Squash Harvest",
        "plant_ids": ['acornsquash', 'crooknecksquash', 'pumpkin', 'butternutsquash'],
        "required_level": 4,
        "domain_bonus_ids": ['hardy', 'stocky', 'bountiful'], "domain_boost_pct": 25,
        "desc": "All 4 squashes at max level. Amplifies every owned squash's own Hardy, Stocky, and Bountiful bonus values by +25%.",
    },
    {
        "id": "corn_collection", "label": "Corn Crib",
        "plant_ids": ['sweetcorn', 'flintcorn'],
        "required_level": 4,
        "domain_bonus_ids": ['fast_grower', 'fruitful', 'richseed'], "domain_boost_pct": 25,
        "desc": "Both corn varieties at max level. Amplifies both corn plants' own Fast Grower, Fruitful, and Richseed bonus values by +25%.",
    },
    {
        "id": "full_garden", "label": "The Full Garden",
        "plant_ids": ['russetpotato', 'yukongoldpotato', 'peruvianpurplepotato', 'sweetpotato', 'cassava', 'daikonradish', 'carrot', 'parsnip', 'radish', 'beet', 'turnip', 'rutabaga', 'garlic', 'sweetonion', 'redonion', 'whiteonion', 'greenonion', 'habanero', 'greenbellpepper', 'redbellpepper', 'orangebellpepper', 'yellowbellpepper', 'hotpepper', 'honeydewmelon', 'cantaloupemelon', 'acornsquash', 'crooknecksquash', 'pumpkin', 'butternutsquash', 'sweetcorn', 'flintcorn', 'watermelon'],
        "required_level": 4,
        "flat_xp_pct": 10.0, "flat_nerds_pct": 10.0,
        "desc": "Every single plant in the Botanarium at max level (Watermelon counts at its own max, Level 5). The one universal capstone reward, since it spans every domain at once: a flat +10% XP and +10% Nerds on every focus session, stacking on top of every active family collection.",
    },
]

# ── Inventory slot economy ──
# Starts at INVENTORY_SLOT_COUNT free slots. Additional slots are
# purchased with Nerds, each one progressively more expensive than the
# last (same "everything derived from an event log, nothing a mutable
# counter" philosophy as the rest of the economy - purchased slot count
# is simply the count of "inventory_slot" entries in nerds_spent).
# When inventory is full and something NEW would need its own new slot
# (a fresh item type never held before), that action is REFUSED outright
# - buying a seed, a passive Seedy-bonus seed-drop, or a Harvest all
# check for space first and do not silently overflow or discard.
INVENTORY_SLOT_BASE_COST = int(500 * ECON_COST_MULT)
INVENTORY_SLOT_COST_GROWTH = 1.35
INVENTORY_SLOT_MAX_PURCHASES = 59

# ── Passive Yield (every plant/tree, at every level, generates Nerds
# passively over real time - this is the "Claim" button on each card) ──
# Base rate is a shared curve indexed by level (not per-species - a
# plant's personality comes from its bonuses, not its raw yield rate).
# Deliberately modest relative to active studying (~45 Nerds/hour): even
# a maxed Level-5 plant claimed like clockwork every 24h caps out well
# under what an active study habit earns in the same day.
PLANT_YIELD_NERDS_PER_HOUR_BY_LEVEL = [0.5, 1.0, 1.75, 2.75, 4.0]

# Nerds don't accumulate forever - claiming after a longer gap only ever
# banks up to this many hours' worth; the rest is lost. This is the
# "log back in or lose it" incentive.
PASSIVE_YIELD_MAX_STORAGE_HOURS = 24

# The passive RATE (not the storage cap) is modulated by how much you've
# actually studied THIS ISO week: 0 hours studied -> a trickle
# (WEEKLY_YIELD_MIN_MULTIPLIER); studying up to WEEKLY_YIELD_LOWER_LIMIT_HOURS
# ramps linearly up to a full 1.0x; studying BEYOND that keeps climbing
# (WEEKLY_YIELD_OVER_LIMIT_GROWTH_RATE per extra hour), capped at
# WEEKLY_YIELD_MAX_MULTIPLIER so passive income can never spiral. The
# lower limit intentionally matches the existing "hours5" weekly quest
# threshold - the same "solid study week" benchmark used everywhere else.
WEEKLY_YIELD_LOWER_LIMIT_HOURS = 5
WEEKLY_YIELD_MAX_MULTIPLIER = 2.0
WEEKLY_YIELD_OVER_LIMIT_GROWTH_RATE = 0.1   # +10% multiplier per hour studied beyond the lower limit

# Neglect/withering, two independent signals:
#
# 1) GLOBAL: no focus logged at all in
#    PLANT_GLOBAL_NEGLECT_DAYS_THRESHOLD days. Soft penalty, applies
#    equally to every plant.
#
# 2) PLANT-SPECIFIC: this plant hasn't accrued
#    PLANT_SPECIFIC_NEGLECT_MIN_HOURS of growth within its own rolling
#    window. Harsher, visible as a wither sprite. The window scales with
#    how many plants you own (1 plant ~2 weeks, 3 plants ~3 weeks each,
#    30 plants ~4 months each), so a big collection doesn't require
#    weekly attention on every single plant. Reaching the minimum hours
#    (not just any session) stops gaming it with a token check-in.
PLANT_GLOBAL_NEGLECT_DAYS_THRESHOLD = 14
PLANT_GLOBAL_NEGLECT_YIELD_FRACTION = 0.25

PLANT_SPECIFIC_NEGLECT_MIN_HOURS = 1.0
PLANT_SPECIFIC_NEGLECT_YIELD_FRACTION = 0.05   # stacks multiplicatively with the global fraction above
PLANT_SPECIFIC_NEGLECT_BASE_DAYS = 10
PLANT_SPECIFIC_NEGLECT_PER_PLANT_DAYS = 3.6667  # -> ~14d @ 1 plant, ~21d @ 3, ~120d @ 30

# The Botanarium Bank - a separate, PERMANENT progression track (not
# weekly, never resets) that raises how many Nerds can be claimed in
# any rolling 24h window, across ALL plants combined. Upgrading a tier
# requires both LIFETIME study hours and a Nerds payment - so the
# ceiling itself is only ever raised through real invested effort, but
# once raised it stays raised, including through vacations, slow weeks,
# or a burst of newly-acquired plants that would otherwise all sit
# capped and useless on a quiet week. Copy-paste a tier to extend it
# further; the shape (steadily more of both currencies) can continue
# indefinitely, matching the rest of this app's uncapped philosophy.
BOTANARIUM_BANK_LEVELS = [
    {"level": 1, "hours_required": 0,   "nerds_cost": 0,     "daily_claim_cap": 30},
    {"level": 2, "hours_required": 10,  "nerds_cost": 1000,  "daily_claim_cap": 170},
    {"level": 3, "hours_required": 30,  "nerds_cost": 2500,  "daily_claim_cap": 370},
    {"level": 4, "hours_required": 60,  "nerds_cost": 5000,  "daily_claim_cap": 650},
    {"level": 5, "hours_required": 100, "nerds_cost": 9000,  "daily_claim_cap": 1050},
    {"level": 6, "hours_required": 150, "nerds_cost": 15000, "daily_claim_cap": 1610},
    {"level": 7, "hours_required": 220, "nerds_cost": 24000, "daily_claim_cap": 2390},
    {"level": 8, "hours_required": 320, "nerds_cost": 38000, "daily_claim_cap": 3510},
]

for _b in BOTANARIUM_BANK_LEVELS:
    _b["nerds_cost"] = int(_b["nerds_cost"] * ECON_COST_MULT)

# ── Plant catalog - copy-paste a block below to add a new plant. Each
# entry's `level_bonus_defs` must have exactly PLANT_MAX_LEVEL entries,
# one per level, each with a stable `id` used by prestige allocations
# and (for fast_grower) the seed-upgrade track above. `sprites` must
# have exactly PLANT_MAX_LEVEL filenames living in /sprites/<sprite_dir>/. ──
PLANT_DEFS = [
    {
        "id": "watermelon",
        "name": "Watermelon",
        "scientific_name": "Citrullus lanatus",
        "sprite_dir": "crops",
        "sprites": ["watermelon0.png", "watermelon1.png", "watermelon2.png", "watermelon3.png", "watermelon4.png"],
        # NOTE: withering no longer swaps to a separate sprite file (the
        # old watermelonh.png approach) - that asset is reserved for a
        # future harvest system instead. A withered plant now shows its
        # normal current-level sprite with a grayscale CSS filter applied
        # client-side (see .plant-card.plant-withered .pixel-sprite in
        # styles.css), so "withered seed" still looks like a seed, just
        # drained of color, and likewise at every other level.
        "seed_item": "watermelon_seed",
        "fruit_name": "Watermelon Fruit",
        "seed_buy_price": 1000, "seed_sell_price": 170, "fruit_sell_price": 140,
        # Cumulative growth-hours (since acquired, Fertilizer applied)
        # needed to REACH each level. Level 1 is immediate - the plant
        # starts there the moment it's planted. ~100h total to fully
        # mature: a real, felt, medium-to-long-term goal (a few months
        # of steady studying) - tedious enough to stay meaningful, not
        # so long it feels pointless to pursue.
        "level_hours_thresholds": [0, 12, 30, 58, 100],
        "level_bonus_defs": [
            {"level": 1, "id": "refreshing", "label": "Refreshing", "base_value": 5.0, "unit": "%",
             "desc": "Triggers only on focus sessions of 90+ minutes, and only in June, July, or August. Adds +5% to that single session's earned XP (does not affect Nerds)."},
            {"level": 2, "id": "voluminous", "label": "Voluminous", "base_value": 2.0, "unit": "%",
             "desc": "Applies every time you press Claim on this plant. Multiplies the final claimable Nerds amount by +2%."},
            {"level": 3, "id": "seedy", "label": "Seedy", "base_value": 4.0, "unit": "%",
             "desc": "Rolled independently on every Claim of this plant's passive yield: a 4% chance to also add 1 Watermelon Seed to your inventory, on top of the Nerds claimed."},
            {"level": 4, "id": "fast_grower", "label": "Fast Grower", "base_value": 1.0, "unit": "%",
             "desc": "Adds +1% to this plant's base passive Nerds-per-hour rate. Stacks additively with each Fast Grower seed-upgrade tier bought on the plant's card (up to 5 tiers, +1% each)."},
            {"level": 5, "id": "hydration", "label": "Hydration", "base_value": 5.0, "unit": "%",
             "desc": "Triggers on every focus session regardless of length, but only in June, July, or August. Adds +5% to BOTH the XP and the Nerds earned from that session."},
        ],
    },

    {
        "id": "russetpotato", "name": "Russet Potato", "scientific_name": "Solanum tuberosum",
        "sprite_dir": "crops",
        "sprites": ["russetpotato1.png", "russetpotato2.png", "russetpotato3.png", "russetpotato4.png"],
        "seed_item": "russetpotato_seed", "fruit_name": "Russet Potato",
        "seed_buy_price": 600, "seed_sell_price": 95, "fruit_sell_price": 65,
        "level_hours_thresholds": [0, 7.8, 20.8, 65.0],
        "level_bonus_defs": [
            {"level": 1, "id": "voluminous", "label": "Starchy Bulk", "base_value": 3.0, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +3% - Russets are bred specifically for high starch mass per tuber."},
            {"level": 2, "id": "bountiful", "label": "Many Tubers Per Hill", "base_value": 4.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 4% (rounded, floor 1h) - a single seed potato produces several tubers underground."},
            {"level": 3, "id": "hardy", "label": "Root Cellar Classic", "base_value": 15.0, "unit": "%", "desc": "Softens (never removes) this plant's plant-specific neglect penalty. Multiplies the neglect yield fraction by +15% relative to the base."},
            {"level": 4, "id": "fast_grower", "label": "Field Crop", "base_value": 1.5, "unit": "%", "desc": "Adds +1.5% to this plant's base passive Nerds-per-hour rate."},
        ],
    },
    {
        "id": "yukongoldpotato", "name": "Yukon Gold Potato", "scientific_name": "Solanum tuberosum",
        "sprite_dir": "crops",
        "sprites": ["yukongoldpotato1.png", "yukongoldpotato2.png", "yukongoldpotato3.png", "yukongoldpotato4.png"],
        "seed_item": "yukongoldpotato_seed", "fruit_name": "Yukon Gold Potato",
        "seed_buy_price": 630, "seed_sell_price": 100, "fruit_sell_price": 68,
        "level_hours_thresholds": [0, 7.2, 19.2, 60.0],
        "level_bonus_defs": [
            {"level": 1, "id": "voluminous", "label": "Buttery Flesh", "base_value": 3.5, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +3.5%."},
            {"level": 2, "id": "bountiful", "label": "Reliable Cropper", "base_value": 5.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 5% (rounded, floor 1h) - bred specifically for consistent, heavy yields."},
            {"level": 3, "id": "fast_grower", "label": "Early Maturing", "base_value": 3.0, "unit": "%", "desc": "Adds +3% to this plant's base passive Nerds-per-hour rate - Yukon Gold is a genuinely early-maturing cultivar compared to most potatoes."},
            {"level": 4, "id": "stocky", "label": "Long Keeper", "base_value": 4.0, "unit": "hours", "desc": "Adds +4.0 hours to this plant's own passive-yield storage cap."},
        ],
    },
    {
        "id": "peruvianpurplepotato", "name": "Peruvian Purple Potato", "scientific_name": "Solanum tuberosum",
        "sprite_dir": "crops",
        "sprites": ["peruvianpurplepotato1.png", "peruvianpurplepotato2.png", "peruvianpurplepotato3.png", "peruvianpurplepotato4.png"],
        "seed_item": "peruvianpurplepotato_seed", "fruit_name": "Peruvian Purple Potato",
        "seed_buy_price": 720, "seed_sell_price": 115, "fruit_sell_price": 80,
        "level_hours_thresholds": [0, 8.4, 22.4, 70.0],
        "level_bonus_defs": [
            {"level": 1, "id": "seedy", "label": "Andean Genetic Diversity", "base_value": 5.0, "unit": "%", "desc": "Rolled independently on every Claim of this plant's passive yield: a 5% chance to also add 1 seed of this plant's type to your inventory - reflecting the thousands of native Andean potato landraces still maintained today."},
            {"level": 2, "id": "voluminous", "label": "Anthocyanin-Dense", "base_value": 3.0, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +3%."},
            {"level": 3, "id": "hardy", "label": "High-Altitude Hardiness", "base_value": 20.0, "unit": "%", "desc": "Softens this plant's plant-specific neglect penalty substantially. Multiplies the neglect yield fraction by +20% relative to the base - bred for millennia against frost and poor Andean soils."},
            {"level": 4, "id": "bountiful", "label": "Terraced Cultivar", "base_value": 3.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 3% (rounded, floor 1h)."},
        ],
    },
    {
        "id": "sweetpotato", "name": "Sweet Potato", "scientific_name": "Ipomoea batatas",
        "sprite_dir": "crops",
        "sprites": ["sweetpotato1.png", "sweetpotato2.png", "sweetpotato3.png", "sweetpotato4.png"],
        "seed_item": "sweetpotato_seed", "fruit_name": "Sweet Potato",
        "seed_buy_price": 650, "seed_sell_price": 105, "fruit_sell_price": 72,
        "level_hours_thresholds": [0, 8.2, 21.8, 68.0],
        "level_bonus_defs": [
            {"level": 1, "id": "hydration", "label": "Warm-Season Grower", "base_value": 4.0, "unit": "%", "desc": "Triggers on every focus session regardless of length, but only in June, July, or August. Adds +4% to both the XP and the Nerds earned - sweet potato is a genuine warm-season crop, planted after the last frost and grown through peak summer heat, unlike a true potato."},
            {"level": 2, "id": "fruitful", "label": "Twin Tuber", "base_value": 3.5, "unit": "%", "desc": "On harvest, an independent 3.5% chance to yield a bonus SECOND fruit - a single sweet potato plant commonly produces multiple tubers of harvestable size."},
            {"level": 3, "id": "bountiful", "label": "Generous Vine", "base_value": 4.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 4% (rounded, floor 1h)."},
            {"level": 4, "id": "fast_grower", "label": "Vigorous Vine", "base_value": 2.0, "unit": "%", "desc": "Adds +2% to this plant's base passive Nerds-per-hour rate."},
        ],
    },
    {
        "id": "cassava", "name": "Cassava", "scientific_name": "Manihot esculenta",
        "sprite_dir": "crops",
        "sprites": ["cassava1.png", "cassava2.png", "cassava3.png", "cassava4.png"],
        "seed_item": "cassava_seed", "fruit_name": "Cassava Root",
        "seed_buy_price": 560, "seed_sell_price": 90, "fruit_sell_price": 60,
        "level_hours_thresholds": [0, 10.2, 27.2, 85.0],
        "level_bonus_defs": [
            {"level": 1, "id": "hardy", "label": "Drought Tolerant", "base_value": 30.0, "unit": "%", "desc": "Softens this plant's plant-specific neglect penalty by far the most of any plant in the Botanarium. Multiplies the neglect yield fraction by +30% relative to the base - cassava genuinely survives drought and poor soil better than nearly any other staple crop."},
            {"level": 2, "id": "thrifty", "label": "Minimal-Input Crop", "base_value": 20.0, "unit": "%", "desc": "Reduces this plant's Fertilizer cost by 20% - cassava is famously grown with little agricultural input, thriving where other staples fail."},
            {"level": 3, "id": "bountiful", "label": "Staple Root Crop", "base_value": 4.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 4% (rounded, floor 1h)."},
            {"level": 4, "id": "voluminous", "label": "Calorie-Dense Tuber", "base_value": 2.5, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +2.5%."},
        ],
    },
    {
        "id": "daikonradish", "name": "Daikon Radish", "scientific_name": "Raphanus sativus",
        "sprite_dir": "crops",
        "sprites": ["daikonradish1.png", "daikonradish2.png", "daikonradish3.png", "daikonradish4.png"],
        "seed_item": "daikonradish_seed", "fruit_name": "Daikon Radish",
        "seed_buy_price": 480, "seed_sell_price": 80, "fruit_sell_price": 55,
        "level_hours_thresholds": [0, 5.4, 15.7, 45.0],
        "level_bonus_defs": [
            {"level": 1, "id": "fast_grower", "label": "Quick Sprouter", "base_value": 3.5, "unit": "%", "desc": "Adds +3.5% to this plant's base passive Nerds-per-hour rate - one of the fastest passive-ramp bonuses in the Botanarium."},
            {"level": 2, "id": "bountiful", "label": "Fast Turnaround", "base_value": 6.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 6% (rounded, floor 1h)."},
            {"level": 3, "id": "frosty", "label": "Cold-Sweetened", "base_value": 4.0, "unit": "%", "desc": "Triggers on every focus session regardless of length, but only in December, January, or February. Adds +4% to both the XP and the Nerds earned."},
            {"level": 4, "id": "dawn_grower", "label": "Morning Harvest", "base_value": 2.0, "unit": "%", "desc": "Triggers on every focus session STARTING before 08:00, any time of year. Adds +2% to both the XP and the Nerds earned - daikon is traditionally pulled in the cool early morning before the soil warms."},
        ],
    },
    {
        "id": "carrot", "name": "Carrot", "scientific_name": "Daucus carota subsp. sativus",
        "sprite_dir": "crops",
        "sprites": ["carrot1.png", "carrot2.png", "carrot3.png", "carrot4.png"],
        "seed_item": "carrot_seed", "fruit_name": "Carrot",
        "seed_buy_price": 500, "seed_sell_price": 85, "fruit_sell_price": 58,
        "level_hours_thresholds": [0, 6.6, 19.2, 55.0],
        "level_bonus_defs": [
            {"level": 1, "id": "frosty", "label": "Sweetens After Frost", "base_value": 4.5, "unit": "%", "desc": "Triggers on every focus session regardless of length, but only in December, January, or February. Adds +4.5% to both the XP and the Nerds earned - cold genuinely converts a carrot's stored starch into sugar."},
            {"level": 2, "id": "fast_grower", "label": "Reliable Grower", "base_value": 1.5, "unit": "%", "desc": "Adds +1.5% to this plant's base passive Nerds-per-hour rate."},
            {"level": 3, "id": "bountiful", "label": "Root Cluster", "base_value": 4.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 4% (rounded, floor 1h)."},
            {"level": 4, "id": "stocky", "label": "Long Keeper", "base_value": 4.0, "unit": "hours", "desc": "Adds +4.0 hours to this plant's own passive-yield storage cap."},
        ],
    },
    {
        "id": "parsnip", "name": "Parsnip", "scientific_name": "Pastinaca sativa",
        "sprite_dir": "crops",
        "sprites": ["parsnip1.png", "parsnip2.png", "parsnip3.png", "parsnip4.png"],
        "seed_item": "parsnip_seed", "fruit_name": "Parsnip",
        "seed_buy_price": 560, "seed_sell_price": 95, "fruit_sell_price": 65,
        "level_hours_thresholds": [0, 7.4, 21.7, 62.0],
        "level_bonus_defs": [
            {"level": 1, "id": "frosty", "label": "True Winter Root", "base_value": 6.5, "unit": "%", "desc": "Triggers on every focus session regardless of length, but only in December, January, or February. Adds +6.5% to both the XP and the Nerds earned - the strongest winter bonus of any plant, reflecting parsnip's tradition of being deliberately left in the ground until AFTER the first hard frost."},
            {"level": 2, "id": "warden", "label": "Overwintered In Ground", "base_value": 4.0, "unit": "days", "desc": "Adds 4 flat extra days to this plant's specific-neglect window before yield starts dipping - parsnips are traditionally left untouched in the soil for weeks at a time through winter."},
            {"level": 3, "id": "hardy", "label": "Cellar-Stored", "base_value": 12.0, "unit": "%", "desc": "Softens this plant's plant-specific neglect penalty. Multiplies the neglect yield fraction by +12% relative to the base."},
            {"level": 4, "id": "voluminous", "label": "Nutty Sweetness", "base_value": 2.0, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +2%."},
        ],
    },
    {
        "id": "radish", "name": "Radish", "scientific_name": "Raphanus sativus",
        "sprite_dir": "crops",
        "sprites": ["radish1.png", "radish2.png", "radish3.png", "radish4.png"],
        "seed_item": "radish_seed", "fruit_name": "Radish",
        "seed_buy_price": 420, "seed_sell_price": 70, "fruit_sell_price": 48,
        "level_hours_thresholds": [0, 4.8, 14.0, 40.0],
        "level_bonus_defs": [
            {"level": 1, "id": "fast_grower", "label": "Fastest Grower", "base_value": 4.5, "unit": "%", "desc": "Adds +4.5% to this plant's base passive Nerds-per-hour rate - the single fastest passive-ramp bonus of any plant in the Botanarium, reflecting the radish's real-world speed to harvest (as little as 3-4 weeks)."},
            {"level": 2, "id": "bountiful", "label": "Rapid Cycle", "base_value": 8.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 8% (rounded, floor 1h) - the strongest harvest-hour reduction of any plant."},
            {"level": 3, "id": "seedy", "label": "Prolific Bolt-to-Seed", "base_value": 3.5, "unit": "%", "desc": "Rolled independently on every Claim of this plant's passive yield: a 3.5% chance to also add 1 Radish Seed to your inventory - radishes bolt to seed notoriously fast if left unharvested."},
            {"level": 4, "id": "voluminous", "label": "Crisp Bite", "base_value": 1.5, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +1.5%."},
        ],
    },
    {
        "id": "beet", "name": "Beet", "scientific_name": "Beta vulgaris",
        "sprite_dir": "crops",
        "sprites": ["beet1.png", "beet2.png", "beet3.png", "beet4.png"],
        "seed_item": "beet_seed", "fruit_name": "Beet",
        "seed_buy_price": 540, "seed_sell_price": 90, "fruit_sell_price": 62,
        "level_hours_thresholds": [0, 7.0, 20.3, 58.0],
        "level_bonus_defs": [
            {"level": 1, "id": "voluminous", "label": "Deep Pigment", "base_value": 3.5, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +3.5% - reflecting the dense betalain pigments beets are prized for."},
            {"level": 2, "id": "hardy", "label": "Root Cellar Storage", "base_value": 12.0, "unit": "%", "desc": "Softens this plant's plant-specific neglect penalty. Multiplies the neglect yield fraction by +12% relative to the base."},
            {"level": 3, "id": "bountiful", "label": "Dual Harvest", "base_value": 4.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 4% (rounded, floor 1h) - both root and greens are traditionally harvested from a single plant."},
            {"level": 4, "id": "frosty", "label": "Cold-Tolerant Root", "base_value": 3.0, "unit": "%", "desc": "Triggers on every focus session regardless of length, but only in December, January, or February. Adds +3% to both the XP and the Nerds earned."},
        ],
    },
    {
        "id": "turnip", "name": "Turnip", "scientific_name": "Brassica rapa",
        "sprite_dir": "crops",
        "sprites": ["turnip1.png", "turnip2.png", "turnip3.png", "turnip4.png"],
        "seed_item": "turnip_seed", "fruit_name": "Turnip",
        "seed_buy_price": 470, "seed_sell_price": 78, "fruit_sell_price": 54,
        "level_hours_thresholds": [0, 6.0, 17.5, 50.0],
        "level_bonus_defs": [
            {"level": 1, "id": "frosty", "label": "Frost-Hardy", "base_value": 5.0, "unit": "%", "desc": "Triggers on every focus session regardless of length, but only in December, January, or February. Adds +5% to both the XP and the Nerds earned."},
            {"level": 2, "id": "fast_grower", "label": "Quick Root", "base_value": 2.5, "unit": "%", "desc": "Adds +2.5% to this plant's base passive Nerds-per-hour rate."},
            {"level": 3, "id": "bountiful", "label": "Ancient Staple", "base_value": 4.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 4% (rounded, floor 1h)."},
            {"level": 4, "id": "warden", "label": "Livestock Fodder Reserve", "base_value": 2.5, "unit": "days", "desc": "Adds 2.5 flat extra days to this plant's specific-neglect window - turnips were historically stockpiled as an emergency winter food/fodder reserve."},
        ],
    },
    {
        "id": "rutabaga", "name": "Rutabaga", "scientific_name": "Brassica napus",
        "sprite_dir": "crops",
        "sprites": ["rutabaga1.png", "rutabaga2.png", "rutabaga3.png", "rutabaga4.png"],
        "seed_item": "rutabaga_seed", "fruit_name": "Rutabaga",
        "seed_buy_price": 590, "seed_sell_price": 98, "fruit_sell_price": 68,
        "level_hours_thresholds": [0, 7.2, 21.0, 60.0],
        "level_bonus_defs": [
            {"level": 1, "id": "frosty", "label": "Swede's Chill", "base_value": 5.5, "unit": "%", "desc": "Triggers on every focus session regardless of length, but only in December, January, or February. Adds +5.5% to both the XP and the Nerds earned."},
            {"level": 2, "id": "hardy", "label": "Sub-Zero Survivor", "base_value": 18.0, "unit": "%", "desc": "Softens this plant's plant-specific neglect penalty. Multiplies the neglect yield fraction by +18% relative to the base."},
            {"level": 3, "id": "stocky", "label": "Exceptional Keeper", "base_value": 6.0, "unit": "hours", "desc": "Adds +6 hours to this plant's own passive-yield storage cap (on top of the shared 24h default) - rutabaga is one of the longest-storing root vegetables that exists."},
            {"level": 4, "id": "bountiful", "label": "Slow-Grown Yield", "base_value": 3.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 3% (rounded, floor 1h)."},
        ],
    },
    {
        "id": "garlic", "name": "Garlic", "scientific_name": "Allium sativum",
        "sprite_dir": "crops",
        "sprites": ["garlic1.png", "garlic2.png", "garlic3.png", "garlic4.png"],
        "seed_item": "garlic_seed", "fruit_name": "Garlic",
        "seed_buy_price": 820, "seed_sell_price": 140, "fruit_sell_price": 95,
        "level_hours_thresholds": [0, 8.6, 25.2, 72.0],
        "level_bonus_defs": [
            {"level": 1, "id": "hardy", "label": "Antimicrobial Bulb", "base_value": 28.0, "unit": "%", "desc": "Softens this plant's plant-specific neglect penalty substantially. Multiplies the neglect yield fraction by +28% relative to the base - garlic's real-world reputation for keeping (and repelling pests) shows up here as the strongest Hardy bonus of any allium."},
            {"level": 2, "id": "thrifty", "label": "Low-Maintenance Crop", "base_value": 15.0, "unit": "%", "desc": "Reduces this plant's Fertilizer cost by 15% - garlic is traditionally planted and largely left alone until harvest."},
            {"level": 3, "id": "richseed", "label": "Prized Seed Cloves", "base_value": 8.0, "unit": "%", "desc": "This plant's seeds sell for +8% more in the Market - garlic 'seed' (cloves reserved for replanting) has always commanded a premium over eating garlic."},
            {"level": 4, "id": "seedy", "label": "Bulb Division", "base_value": 4.0, "unit": "%", "desc": "Rolled independently on every Claim of this plant's passive yield: a 4% chance to also add 1 Garlic Seed to your inventory."},
        ],
    },
    {
        "id": "sweetonion", "name": "Sweet Onion", "scientific_name": "Allium cepa",
        "sprite_dir": "crops",
        "sprites": ["sweetonion1.png", "sweetonion2.png", "sweetonion3.png", "sweetonion4.png"],
        "seed_item": "sweetonion_seed", "fruit_name": "Sweet Onion",
        "seed_buy_price": 700, "seed_sell_price": 118, "fruit_sell_price": 80,
        "level_hours_thresholds": [0, 7.0, 20.3, 58.0],
        "level_bonus_defs": [
            {"level": 1, "id": "voluminous", "label": "Layered Bulb", "base_value": 3.0, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +3%."},
            {"level": 2, "id": "fast_grower", "label": "Mild Cultivar", "base_value": 2.5, "unit": "%", "desc": "Adds +2.5% to this plant's base passive Nerds-per-hour rate."},
            {"level": 3, "id": "bountiful", "label": "Field-Grown", "base_value": 3.5, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 3.5% (rounded, floor 1h)."},
            {"level": 4, "id": "dusk_grower", "label": "Evening-Cured Bulb", "base_value": 2.0, "unit": "%", "desc": "Triggers on every focus session STARTING at/after 20:00, any time of year. Adds +2% to both the XP and the Nerds earned - sweet onions are traditionally topped and cured in the cooler evening air to avoid sunscald on their thin skin, since (unlike other onions) they don't store well enough to be casual about harvest timing."},
        ],
    },
    {
        "id": "redonion", "name": "Red Onion", "scientific_name": "Allium cepa",
        "sprite_dir": "crops",
        "sprites": ["redonion1.png", "redonion2.png", "redonion3.png", "redonion4.png"],
        "seed_item": "redonion_seed", "fruit_name": "Red Onion",
        "seed_buy_price": 680, "seed_sell_price": 112, "fruit_sell_price": 76,
        "level_hours_thresholds": [0, 7.2, 21.0, 60.0],
        "level_bonus_defs": [
            {"level": 1, "id": "voluminous", "label": "Anthocyanin Layers", "base_value": 3.5, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +3.5%."},
            {"level": 2, "id": "hardy", "label": "Firm Storage", "base_value": 14.0, "unit": "%", "desc": "Softens this plant's plant-specific neglect penalty. Multiplies the neglect yield fraction by +14% relative to the base."},
            {"level": 3, "id": "richseed", "label": "Pungent Seed Value", "base_value": 5.0, "unit": "%", "desc": "This plant's seeds sell for +5% more in the Market."},
            {"level": 4, "id": "bountiful", "label": "Reliable Bulb", "base_value": 3.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 3% (rounded, floor 1h)."},
        ],
    },
    {
        "id": "whiteonion", "name": "White Onion", "scientific_name": "Allium cepa",
        "sprite_dir": "crops",
        "sprites": ["whiteonion1.png", "whiteonion2.png", "whiteonion3.png", "whiteonion4.png"],
        "seed_item": "whiteonion_seed", "fruit_name": "White Onion",
        "seed_buy_price": 650, "seed_sell_price": 108, "fruit_sell_price": 74,
        "level_hours_thresholds": [0, 6.6, 19.2, 55.0],
        "level_bonus_defs": [
            {"level": 1, "id": "fast_grower", "label": "Crisp Layers", "base_value": 3.0, "unit": "%", "desc": "Adds +3% to this plant's base passive Nerds-per-hour rate."},
            {"level": 2, "id": "voluminous", "label": "Sharp Bite", "base_value": 2.5, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +2.5%."},
            {"level": 3, "id": "bountiful", "label": "Papery Skin", "base_value": 4.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 4% (rounded, floor 1h)."},
            {"level": 4, "id": "thrifty", "label": "Low-Input Crop", "base_value": 10.0, "unit": "%", "desc": "Reduces this plant's Fertilizer cost by 10.0%."},
        ],
    },
    {
        "id": "greenonion", "name": "Green Onion", "scientific_name": "Allium fistulosum",
        "sprite_dir": "crops",
        "sprites": ["greenonion1.png", "greenonion2.png", "greenonion3.png", "greenonion4.png"],
        "seed_item": "greenonion_seed", "fruit_name": "Green Onion",
        "seed_buy_price": 430, "seed_sell_price": 72, "fruit_sell_price": 50,
        "level_hours_thresholds": [0, 4.6, 13.3, 38.0],
        "level_bonus_defs": [
            {"level": 1, "id": "fast_grower", "label": "Fastest Allium", "base_value": 5.0, "unit": "%", "desc": "Adds +5% to this plant's base passive Nerds-per-hour rate - the fastest-ramping allium bonus, reflecting how quickly green onion regrows after cutting."},
            {"level": 2, "id": "bountiful", "label": "Cut-and-Come-Again", "base_value": 9.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 9% (rounded, floor 1h) - the strongest reduction among alliums, echoing the real plant's ability to regrow from its base after trimming."},
            {"level": 3, "id": "dawn_grower", "label": "Fresh-Cut Morning Stalks", "base_value": 2.0, "unit": "%", "desc": "Triggers on every focus session STARTING before 08:00, any time of year. Adds +2% to both the XP and the Nerds earned."},
            {"level": 4, "id": "voluminous", "label": "Mild Stalk", "base_value": 1.5, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +1.5%."},
        ],
    },
    {
        "id": "habanero", "name": "Habanero Pepper", "scientific_name": "Capsicum chinense",
        "sprite_dir": "crops",
        "sprites": ["habanero1.png", "habanero2.png", "habanero3.png", "habanero4.png"],
        "seed_item": "habanero_seed", "fruit_name": "Habanero Fruit",
        "seed_buy_price": 900, "seed_sell_price": 150, "fruit_sell_price": 105,
        "level_hours_thresholds": [0, 7.9, 21.1, 66.0],
        "level_bonus_defs": [
            {"level": 1, "id": "spicy", "label": "Scoville Peak", "base_value": 0.5, "unit": "% per difficulty point", "desc": "Adds +0.5% XP AND +0.5% Nerds to a session PER POINT of that session's difficulty rating (so +5% at difficulty 10/10, +2.5% at difficulty 5/10) - habanero is among the hottest commonly cultivated peppers, and this scales with how 'hard' the session was rather than its length or the calendar."},
            {"level": 2, "id": "voluminous", "label": "Concentrated Oils", "base_value": 4.0, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +4%."},
            {"level": 3, "id": "seedy", "label": "Prolific Seed Pod", "base_value": 4.0, "unit": "%", "desc": "Rolled independently on every Claim of this plant's passive yield: a 4% chance to also add 1 Habanero Seed to your inventory."},
            {"level": 4, "id": "hydration", "label": "Warm-Season Fruit", "base_value": 3.0, "unit": "%", "desc": "Triggers on every focus session regardless of length, but only in June, July, or August. Adds +3% to both the XP and the Nerds earned - peppers are a genuine warm-season crop."},
        ],
    },
    {
        "id": "greenbellpepper", "name": "Green Bell Pepper", "scientific_name": "Capsicum annuum",
        "sprite_dir": "crops",
        "sprites": ["greenbellpepper1.png", "greenbellpepper2.png", "greenbellpepper3.png", "greenbellpepper4.png"],
        "seed_item": "greenbellpepper_seed", "fruit_name": "Green Bell Pepper",
        "seed_buy_price": 620, "seed_sell_price": 100, "fruit_sell_price": 68,
        "level_hours_thresholds": [0, 6.6, 17.6, 55.0],
        "level_bonus_defs": [
            {"level": 1, "id": "fast_grower", "label": "Early Harvest", "base_value": 3.0, "unit": "%", "desc": "Adds +3% to this plant's base passive Nerds-per-hour rate - green bells are simply an unripe harvest of the same fruit that becomes red/yellow/orange later, so this plant matures its yield fastest of the bell pepper family."},
            {"level": 2, "id": "voluminous", "label": "Crisp Flesh", "base_value": 2.0, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +2%."},
            {"level": 3, "id": "bountiful", "label": "Unripe Harvest", "base_value": 5.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 5% (rounded, floor 1h) - picked before full ripeness, exactly like the real fruit."},
            {"level": 4, "id": "richseed", "label": "Seed Stock Value", "base_value": 4.0, "unit": "%", "desc": "This plant's seeds sell for +4.0% more in the Market."},
        ],
    },
    {
        "id": "redbellpepper", "name": "Red Bell Pepper", "scientific_name": "Capsicum annuum",
        "sprite_dir": "crops",
        "sprites": ["redbellpepper1.png", "redbellpepper2.png", "redbellpepper3.png", "redbellpepper4.png"],
        "seed_item": "redbellpepper_seed", "fruit_name": "Red Bell Pepper",
        "seed_buy_price": 720, "seed_sell_price": 120, "fruit_sell_price": 82,
        "level_hours_thresholds": [0, 7.4, 19.8, 62.0],
        "level_bonus_defs": [
            {"level": 1, "id": "voluminous", "label": "Sweet & Sugar-Rich", "base_value": 4.0, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +4% - reflecting the roughly doubled sugar content a fully ripened pepper develops versus its green, unripe form."},
            {"level": 2, "id": "hydration", "label": "Fully Ripened", "base_value": 4.0, "unit": "%", "desc": "Triggers on every focus session regardless of length, but only in June, July, or August. Adds +4% to both the XP and the Nerds earned."},
            {"level": 3, "id": "seedy", "label": "Vitamin-Dense Seed Pod", "base_value": 3.0, "unit": "%", "desc": "Rolled independently on every Claim of this plant's passive yield: a 3% chance to also add 1 Red Bell Pepper Seed to your inventory."},
            {"level": 4, "id": "bountiful", "label": "Patient Ripening", "base_value": 2.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 2% (rounded, floor 1h) - the smallest reduction of any bell pepper, since a fully red pepper is deliberately left longer on the vine."},
        ],
    },
    {
        "id": "orangebellpepper", "name": "Orange Bell Pepper", "scientific_name": "Capsicum annuum",
        "sprite_dir": "crops",
        "sprites": ["orangebellpepper1.png", "orangebellpepper2.png", "orangebellpepper3.png", "orangebellpepper4.png"],
        "seed_item": "orangebellpepper_seed", "fruit_name": "Orange Bell Pepper",
        "seed_buy_price": 700, "seed_sell_price": 116, "fruit_sell_price": 78,
        "level_hours_thresholds": [0, 7.2, 19.2, 60.0],
        "level_bonus_defs": [
            {"level": 1, "id": "hydration", "label": "Sun-Ripened", "base_value": 4.5, "unit": "%", "desc": "Triggers on every focus session regardless of length, but only in June, July, or August. Adds +4.5% to both the XP and the Nerds earned."},
            {"level": 2, "id": "voluminous", "label": "Balanced Sweetness", "base_value": 3.0, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +3%."},
            {"level": 3, "id": "bountiful", "label": "Mid-Ripening", "base_value": 3.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 3% (rounded, floor 1h)."},
            {"level": 4, "id": "fast_grower", "label": "Vivid Carotenoids", "base_value": 1.5, "unit": "%", "desc": "Adds +1.5% to this plant's base passive Nerds-per-hour rate."},
        ],
    },
    {
        "id": "yellowbellpepper", "name": "Yellow Bell Pepper", "scientific_name": "Capsicum annuum",
        "sprite_dir": "crops",
        "sprites": ["yellowbellpepper1.png", "yellowbellpepper2.png", "yellowbellpepper3.png", "yellowbellpepper4.png"],
        "seed_item": "yellowbellpepper_seed", "fruit_name": "Yellow Bell Pepper",
        "seed_buy_price": 680, "seed_sell_price": 112, "fruit_sell_price": 76,
        "level_hours_thresholds": [0, 7.0, 18.6, 58.0],
        "level_bonus_defs": [
            {"level": 1, "id": "hydration", "label": "Golden Ripeness", "base_value": 4.0, "unit": "%", "desc": "Triggers on every focus session regardless of length, but only in June, July, or August. Adds +4% to both the XP and the Nerds earned."},
            {"level": 2, "id": "fast_grower", "label": "Bright Carotenoids", "base_value": 2.0, "unit": "%", "desc": "Adds +2% to this plant's base passive Nerds-per-hour rate."},
            {"level": 3, "id": "voluminous", "label": "Mild Sweetness", "base_value": 2.5, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +2.5%."},
            {"level": 4, "id": "stocky", "label": "Long Keeper", "base_value": 4.0, "unit": "hours", "desc": "Adds +4.0 hours to this plant's own passive-yield storage cap."},
        ],
    },
    {
        "id": "hotpepper", "name": "Hot Pepper", "scientific_name": "Capsicum annuum",
        "sprite_dir": "crops",
        "sprites": ["hotpepper1.png", "hotpepper2.png", "hotpepper3.png", "hotpepper4.png"],
        "seed_item": "hotpepper_seed", "fruit_name": "Hot Pepper",
        "seed_buy_price": 820, "seed_sell_price": 138, "fruit_sell_price": 95,
        "level_hours_thresholds": [0, 7.7, 20.5, 64.0],
        "level_bonus_defs": [
            {"level": 1, "id": "spicy", "label": "Genuine Heat", "base_value": 0.3, "unit": "% per difficulty point", "desc": "Adds +0.3% XP AND +0.3% Nerds to a session PER POINT of that session's difficulty rating (so +3% at difficulty 10/10) - a real cayenne/serrano-type heat, milder than habanero's, so this scales more gently."},
            {"level": 2, "id": "seedy", "label": "Heat-Concentrated Seeds", "base_value": 4.5, "unit": "%", "desc": "Rolled independently on every Claim of this plant's passive yield: a 4.5% chance to also add 1 Hot Pepper Seed to your inventory."},
            {"level": 3, "id": "voluminous", "label": "Fiery Yield", "base_value": 3.0, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +3%."},
            {"level": 4, "id": "stocky", "label": "Long Keeper", "base_value": 4.0, "unit": "hours", "desc": "Adds +4.0 hours to this plant's own passive-yield storage cap."},
        ],
    },
    {
        "id": "honeydewmelon", "name": "Honeydew Melon", "scientific_name": "Cucumis melo",
        "sprite_dir": "crops",
        "sprites": ["honeydewmelon1.png", "honeydewmelon2.png", "honeydewmelon3.png", "honeydewmelon4.png"],
        "seed_item": "honeydewmelon_seed", "fruit_name": "Honeydew Melon",
        "seed_buy_price": 950, "seed_sell_price": 160, "fruit_sell_price": 130,
        "level_hours_thresholds": [0, 9.4, 25.0, 78.0],
        "level_bonus_defs": [
            {"level": 1, "id": "hydration", "label": "Near-Pure Water Content", "base_value": 6.5, "unit": "%", "desc": "Triggers on every focus session regardless of length, but only in June, July, or August. Adds +6.5% to both the XP and the Nerds earned - honeydew is roughly 90% water, giving it the strongest hydration bonus of any melon."},
            {"level": 2, "id": "fruitful", "label": "Vining Abundance", "base_value": 3.0, "unit": "%", "desc": "On harvest, an independent 3% chance to yield a bonus SECOND fruit alongside the normal one."},
            {"level": 3, "id": "voluminous", "label": "Pale Sweet Flesh", "base_value": 2.5, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +2.5%."},
            {"level": 4, "id": "stocky", "label": "Waxy Skin Seal", "base_value": 4.0, "unit": "hours", "desc": "Adds +4 hours to this plant's own passive-yield storage cap - honeydew's smooth, waxy rind slows moisture loss better than a netted melon's."},
        ],
    },
    {
        "id": "cantaloupemelon", "name": "Cantaloupe Melon", "scientific_name": "Cucumis melo",
        "sprite_dir": "crops",
        "sprites": ["cantaloupemelon1.png", "cantaloupemelon2.png", "cantaloupemelon3.png", "cantaloupemelon4.png"],
        "seed_item": "cantaloupemelon_seed", "fruit_name": "Cantaloupe Melon",
        "seed_buy_price": 980, "seed_sell_price": 165, "fruit_sell_price": 135,
        "level_hours_thresholds": [0, 9.1, 24.3, 76.0],
        "level_bonus_defs": [
            {"level": 1, "id": "hydration", "label": "Netted Ripeness", "base_value": 5.5, "unit": "%", "desc": "Triggers on every focus session regardless of length, but only in June, July, or August. Adds +5.5% to both the XP and the Nerds earned."},
            {"level": 2, "id": "fruitful", "label": "Musky Abundance", "base_value": 3.5, "unit": "%", "desc": "On harvest, an independent 3.5% chance to yield a bonus SECOND fruit alongside the normal one - the strongest bonus-fruit chance among melons."},
            {"level": 3, "id": "voluminous", "label": "Orange Flesh", "base_value": 3.5, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +3.5% - reflecting cantaloupe's dense beta-carotene concentration."},
            {"level": 4, "id": "bountiful", "label": "Aromatic Ripening", "base_value": 3.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 3% (rounded, floor 1h)."},
        ],
    },
    {
        "id": "acornsquash", "name": "Acorn Squash", "scientific_name": "Cucurbita pepo",
        "sprite_dir": "crops",
        "sprites": ["acornsquash1.png", "acornsquash2.png", "acornsquash3.png", "acornsquash4.png"],
        "seed_item": "acornsquash_seed", "fruit_name": "Acorn Squash",
        "seed_buy_price": 830, "seed_sell_price": 135, "fruit_sell_price": 105,
        "level_hours_thresholds": [0, 9.6, 25.6, 80.0],
        "level_bonus_defs": [
            {"level": 1, "id": "hardy", "label": "Thick Rind Storage", "base_value": 20.0, "unit": "%", "desc": "Softens this plant's plant-specific neglect penalty. Multiplies the neglect yield fraction by +20% relative to the base - acorn squash is a classic long-storing winter squash."},
            {"level": 2, "id": "stocky", "label": "Hard-Shell Reserve", "base_value": 5.0, "unit": "hours", "desc": "Adds +5 hours to this plant's own passive-yield storage cap."},
            {"level": 3, "id": "voluminous", "label": "Nutty Flesh", "base_value": 3.0, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +3%."},
            {"level": 4, "id": "bountiful", "label": "Ribbed Fruit", "base_value": 3.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 3% (rounded, floor 1h)."},
        ],
    },
    {
        "id": "crooknecksquash", "name": "Crookneck Squash", "scientific_name": "Cucurbita pepo",
        "sprite_dir": "crops",
        "sprites": ["crooknecksquash1.png", "crooknecksquash2.png", "crooknecksquash3.png", "crooknecksquash4.png"],
        "seed_item": "crooknecksquash_seed", "fruit_name": "Crookneck Squash",
        "seed_buy_price": 700, "seed_sell_price": 115, "fruit_sell_price": 88,
        "level_hours_thresholds": [0, 6.2, 16.6, 52.0],
        "level_bonus_defs": [
            {"level": 1, "id": "fast_grower", "label": "Prolific Summer Squash", "base_value": 4.5, "unit": "%", "desc": "Adds +4.5% to this plant's base passive Nerds-per-hour rate - summer squash varieties are famous for outproducing nearly every other home garden crop."},
            {"level": 2, "id": "bountiful", "label": "Rapid Regrowth", "base_value": 7.5, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 7.5% (rounded, floor 1h)."},
            {"level": 3, "id": "fruitful", "label": "Overproducing Vine", "base_value": 4.0, "unit": "%", "desc": "On harvest, an independent 4% chance to yield a bonus SECOND fruit - the highest bonus-fruit chance of any plant, matching crookneck's real reputation for burying gardeners in squash."},
            {"level": 4, "id": "voluminous", "label": "Curved Neck", "base_value": 1.5, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +1.5%."},
        ],
    },
    {
        "id": "pumpkin", "name": "Pumpkin", "scientific_name": "Cucurbita pepo",
        "sprite_dir": "crops",
        "sprites": ["pumpkin1.png", "pumpkin2.png", "pumpkin3.png", "pumpkin4.png"],
        "seed_item": "pumpkin_seed", "fruit_name": "Pumpkin",
        "seed_buy_price": 1100, "seed_sell_price": 180, "fruit_sell_price": 150,
        "level_hours_thresholds": [0, 11.4, 30.4, 95.0],
        "level_bonus_defs": [
            {"level": 1, "id": "hardy", "label": "Hard Rind", "base_value": 24.0, "unit": "%", "desc": "Softens this plant's plant-specific neglect penalty substantially. Multiplies the neglect yield fraction by +24% relative to the base - pumpkins are among the best-storing squash varieties, keeping for months."},
            {"level": 2, "id": "bountiful", "label": "Massive Fruit", "base_value": 5.0, "unit": "%", "desc": "Reduces this plant's harvest-hours requirement by 5% (rounded, floor 1h)."},
            {"level": 3, "id": "stocky", "label": "Autumn Harvest Reserve", "base_value": 6.0, "unit": "hours", "desc": "Adds +6 hours to this plant's own passive-yield storage cap - the largest Stocky bonus of any plant, matching real pumpkin's exceptional keeping ability."},
            {"level": 4, "id": "fruitful", "label": "Vine-Sprawling", "base_value": 2.0, "unit": "%", "desc": "On harvest, an independent 2% chance to yield a bonus SECOND fruit alongside the normal one."},
        ],
    },
    {
        "id": "butternutsquash", "name": "Butternut Squash", "scientific_name": "Cucurbita moschata",
        "sprite_dir": "crops",
        "sprites": ["butternutsquash1.png", "butternutsquash2.png", "butternutsquash3.png", "butternutsquash4.png"],
        "seed_item": "butternutsquash_seed", "fruit_name": "Butternut Squash",
        "seed_buy_price": 900, "seed_sell_price": 148, "fruit_sell_price": 115,
        "level_hours_thresholds": [0, 9.8, 26.2, 82.0],
        "level_bonus_defs": [
            {"level": 1, "id": "hardy", "label": "Excellent Keeper", "base_value": 22.0, "unit": "%", "desc": "Softens this plant's plant-specific neglect penalty. Multiplies the neglect yield fraction by +22% relative to the base - butternut squash is famous for storing many months without spoiling."},
            {"level": 2, "id": "voluminous", "label": "Dense Sweet Flesh", "base_value": 3.5, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +3.5%."},
            {"level": 3, "id": "stocky", "label": "Smooth-Rind Reserve", "base_value": 5.0, "unit": "hours", "desc": "Adds +5 hours to this plant's own passive-yield storage cap."},
            {"level": 4, "id": "warden", "label": "Cellar Reserve", "base_value": 2.0, "unit": "days", "desc": "Adds 2.0 flat extra days to this plant's specific-neglect window before yield starts dipping."},
        ],
    },
    {
        "id": "sweetcorn", "name": "Sweet Corn", "scientific_name": "Zea mays subsp. mays (saccharata group)",
        "sprite_dir": "crops",
        "sprites": ["sweetcorn1.png", "sweetcorn2.png", "sweetcorn3.png", "sweetcorn4.png"],
        "seed_item": "sweetcorn_seed", "fruit_name": "Sweet Corn",
        "seed_buy_price": 720, "seed_sell_price": 118, "fruit_sell_price": 85,
        "level_hours_thresholds": [0, 8.9, 23.7, 74.0],
        "level_bonus_defs": [
            {"level": 1, "id": "hydration", "label": "Milky Kernels", "base_value": 5.0, "unit": "%", "desc": "Triggers on every focus session regardless of length, but only in June, July, or August. Adds +5% to both the XP and the Nerds earned - sweet corn is famously a peak-summer crop, best eaten within hours of picking."},
            {"level": 2, "id": "fast_grower", "label": "Rapid Stalk Growth", "base_value": 3.0, "unit": "%", "desc": "Adds +3% to this plant's base passive Nerds-per-hour rate."},
            {"level": 3, "id": "fruitful", "label": "Twin Ears", "base_value": 2.5, "unit": "%", "desc": "On harvest, an independent 2.5% chance to yield a bonus SECOND fruit alongside the normal one - some corn stalks genuinely produce a second, smaller ear."},
            {"level": 4, "id": "voluminous", "label": "Sugar-Rich", "base_value": 3.0, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +3%."},
        ],
    },
    {
        "id": "flintcorn", "name": "Flint Corn", "scientific_name": "Zea mays subsp. mays (indurata group)",
        "sprite_dir": "crops",
        "sprites": ["flintcorn1.png", "flintcorn2.png", "flintcorn3.png", "flintcorn4.png"],
        "seed_item": "flintcorn_seed", "fruit_name": "Flint Corn",
        "seed_buy_price": 760, "seed_sell_price": 125, "fruit_sell_price": 90,
        "level_hours_thresholds": [0, 10.8, 28.8, 90.0],
        "level_bonus_defs": [
            {"level": 1, "id": "hardy", "label": "Hard Outer Shell", "base_value": 26.0, "unit": "%", "desc": "Softens this plant's plant-specific neglect penalty substantially. Multiplies the neglect yield fraction by +26% relative to the base - the hardest kernel of any plant here, and the most storage-resistant."},
            {"level": 2, "id": "richseed", "label": "Historic Seed Grain", "base_value": 6.0, "unit": "%", "desc": "This plant's seeds sell for +6% more in the Market - flint corn (Indian corn) has long been valued and carefully selected as seed stock."},
            {"level": 3, "id": "voluminous", "label": "Colorful Kernels", "base_value": 3.0, "unit": "%", "desc": "Applies on every Claim of this plant's passive yield. Multiplies the claimable Nerds amount by +3%."},
            {"level": 4, "id": "stocky", "label": "Long Keeper", "base_value": 4.0, "unit": "hours", "desc": "Adds +4.0 hours to this plant's own passive-yield storage cap."},
        ],
    },
]
