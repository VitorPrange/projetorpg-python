"""
GameLogic -- only game rules here, never creates a button/label/panel.
Kept pygame-free on purpose so it can be unit tested and reasoned about
without spinning up a display.

DECIMAL EVERYWHERE: hp/atk/qi/spirit_stones/reincarnation_points and every
stat-affecting multiplier (race/item hp_mult/atk_mult/qi_mult, realm
multipliers) are Decimal, not float or int. Two reasons:
  1. The realm curve now compounds real growth (~4-5% per breakthrough)
     across 500,000 breakthroughs -- that produces numbers with thousands
     of digits by realm 50,000, which float64 cannot represent (it
     overflows around ~1.8e308). Decimal has no such ceiling.
  2. Precision: float rounding errors compound over hundreds of thousands
     of multiplications; Decimal doesn't drift the same way.
RNG selection weights (item/race rarity rolls) are the one exception and
stay float -- they're bounded, fixed at generation time, and only ever
feed random.uniform(), never multiplied into a stat.

MULTIPLIERS EVERYWHERE INSTEAD OF %: race/item hp_mult/atk_mult/qi_mult
(formerly hp_bonus/atk_bonus/qi_bonus) are real multipliers (1.0 =
neutral) that get multiplied straight into the player's stats, instead of
being summed as a percentage and applied once as (1 + total). Per-level
upgrade bonuses (qi_gain, reinc_multi) work the same way now: each level
multiplies, it doesn't add.

CAPPED INVENTORY: to keep the inventory screen from lagging/crashing once
thousands of items have dropped, each of the 3 item categories
(Weapon/Armor/Qi Treasure) keeps at most MAX_ITEMS_PER_CATEGORY unique
entries. A new drop only takes a slot if it beats the weakest entry
already held in that category; otherwise it's discarded on the spot.

O(1) "BEST OF N ROLLS": race_luck and drop_luck used to roll N candidates
in a loop and keep the best, which lags/crashes once N gets huge from a
high upgrade level. weighted_pick_best_of_n() replaces the loop with a
single bisect using the max-of-N order-statistic trick (see its
docstring) -- same statistical result, independent of N.
"""

import os
import random
import json
import bisect
import functools
from decimal import (
    Decimal, getcontext, ROUND_FLOOR, InvalidOperation, Overflow,
    MAX_EMAX, MIN_EMIN,
)

getcontext().prec = 80

# DECIMAL.OVERFLOW FIX: the default context caps the exponent at
# Emax=999999 (numbers up to ~10^999999). The realm curve tops out around
# 10^10595 by realm 50,000 -- comfortably inside that. But
# qi_gain_level/reinc_multi_level are *unbounded* upgrade levels bought
# with reincarnation_points, which are themselves unbounded -- so
# QI_GAIN_PER_LEVEL**level or REINC_MULTI_PER_LEVEL**level keeps
# compounding forever and *will* eventually walk past any fixed Emax if a
# level gets big enough. That's what actually threw decimal.Overflow.
# Raising Emax/Emin to the true maximum the decimal module allows
# (~10^(10^18) instead of ~10^(10^6)) pushes that failure point out from
# "reachable by aggressively leveling reinc_multi" to "not reachable in
# any realistic amount of play". safe_pow() below is the backstop in case
# it's ever hit anyway, so nothing can crash even at the new ceiling.
getcontext().Emax = MAX_EMAX
getcontext().Emin = MIN_EMIN

SAVE_FILE = "cultivation_state.json"
STAGE_NAMES = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]

D0 = Decimal(0)
D1 = Decimal(1)


def D(value):
    """Convert anything (str/float/int/Decimal) to Decimal safely. Always
    go through str() for floats -- Decimal(0.1) keeps float's binary
    rounding error baked in, Decimal(str(0.1)) doesn't."""
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def safe_pow(base, exponent):
    """Decimal power that can never raise decimal.Overflow/InvalidOperation,
    no matter how huge `exponent` gets. Unbounded upgrade levels
    (qi_gain_level, reinc_multi_level) mean base**exponent has no natural
    ceiling -- it will eventually exceed even the raised Emax above given
    a big enough level (or a hand-edited save). Rather than crash, clamp
    to the largest value the current context can represent; format_big()
    displays that exactly like any other huge number, just with an
    enormous letter suffix, instead of the game locking up."""
    base = D(base)
    try:
        return base ** exponent
    except (Overflow, InvalidOperation):
        return Decimal(1).scaleb(getcontext().Emax)


# =============================================================================
# NUMBER FORMATTING -- letter-suffix notation for display only. Internal
# math always uses the full-precision Decimal; this is purely cosmetic.
# Scheme: <1000 raw, then a, b, ..., z, A, ..., Z, aa, ab, ..., aZ,
# ba, ..., ZZ, aaa, ... -- a BIJECTIVE BASE-52 numbering (52 symbols:
# a-z then A-Z), each tier still 1000x the previous.
#
# UNBOUNDED ON PURPOSE: the old version precomputed a fixed list of 2080
# suffixes (a..z, A..Z, aa..zz, Aa..ZZ) and fell back to scientific
# notation past it. That list caps out at 10^6240 -- but the realm curve
# (see generate_realms.py) compounds ~4-5% per breakthrough across up to
# 500,000 breakthroughs, which reaches ~10^10595 by the final realm. That
# blew straight through the old table, so most of a real playthrough
# never actually showed a letter suffix at all -- it silently fell back
# to "1.23E+8000"-style scientific notation instead. Suffixes are now
# generated algorithmically for any tier instead of looked up in a fixed
# table, so there is no ceiling to blow through, no matter how the growth
# rates above get tuned later.
# =============================================================================
SUFFIX_ALPHABET = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"  # 52 symbols


def _suffix_for_tier(tier):
    """1-indexed: tier=1 -> 'a', tier=52 -> 'Z', tier=53 -> 'aa', ...
    Bijective base-52 (like spreadsheet column letters, but with 52
    symbols instead of 26) -- every positive integer maps to a unique,
    ever-growing suffix, so this never runs out."""
    chars = []
    n = tier
    while n > 0:
        n, rem = divmod(n - 1, 52)
        chars.append(SUFFIX_ALPHABET[rem])
    return "".join(reversed(chars))


def _tier_for_suffix(suffix):
    """Inverse of _suffix_for_tier(). Raises ValueError on any character
    outside a-z/A-Z."""
    tier = 0
    for ch in suffix:
        idx = SUFFIX_ALPHABET.find(ch)
        if idx == -1:
            raise ValueError(f"unknown suffix character '{ch}'")
        tier = tier * 52 + (idx + 1)
    return tier


def format_big(value, decimals=2):
    """Formats a Decimal/int/float for display: '742', '1.05a', '3.20Z',
    '9.87aB'. No ceiling -- see module notes above."""
    value = D(value)
    thousand = Decimal(1000)
    if value < thousand:
        quant = Decimal(1).scaleb(-decimals)
        if value.quantize(quant) < thousand:
            if value == value.to_integral_value():
                return str(value.to_integral_value())
            return f"{value:.{decimals}f}"
        # rounds up to 1000 at this precision (e.g. 999.999) -- fall
        # through to the suffix path so it reads "1.00a", not "1000.00"

    # Jump straight to the right tier via the value's decimal exponent
    # instead of looping one division at a time -- tiers can now run into
    # the thousands (see module notes), so this keeps format_big() O(1)
    # instead of O(tier), and avoids compounding rounding error over
    # thousands of divisions.
    exponent = value.adjusted()  # floor(log10(value)), value >= 1000 here
    tier = exponent // 3
    v = value.scaleb(-3 * tier)

    # rounding to `decimals` places can push v up to 1000.00 (e.g. 999999
    # rounds to "1000.00a" instead of "1.00b") -- bump the tier once more
    # when that happens so the displayed number always stays < 1000.
    quant = Decimal(1).scaleb(-decimals)
    rounded = v.quantize(quant)
    if rounded >= thousand:
        tier += 1
        v = value.scaleb(-3 * tier)

    suffix = _suffix_for_tier(tier)
    return f"{v:.{decimals}f}{suffix}"


def parse_big(text):
    """Inverse of format_big(): turns a string like '1a', '3.5zz', '999aB',
    or a plain '4200' back into a Decimal. Used by the manual battle-tier
    picker so the player can type the exact same notation the game
    displays everywhere else. Raises ValueError on anything it can't
    parse (bad number, unknown suffix)."""
    text = text.strip()
    if not text:
        raise ValueError("empty tier")

    split = len(text)
    while split > 0 and text[split - 1].isalpha():
        split -= 1
    number_part, suffix_part = text[:split], text[split:]

    if not number_part:
        raise ValueError(f"'{text}' has no numeric part")
    value = D(number_part)  # Decimal() raises InvalidOperation on garbage

    if suffix_part:
        tier = _tier_for_suffix(suffix_part)  # raises ValueError on bad chars
        value *= Decimal(1000) ** tier

    return value


# =============================================================================
# WEIGHTED RNG HELPERS (float on purpose -- see module docstring)
# =============================================================================
def weighted_choice(entries):
    """Fine for small lists (ENEMY_TIERS, DROP_COUNT_WEIGHTS -- a handful of
    entries), scans the whole list every call."""
    total_weight = sum(entry["weight"] for entry in entries)
    roll = random.uniform(0, total_weight)

    running_total = 0
    for entry in entries:
        running_total += entry["weight"]
        if roll <= running_total:
            return entry
    return entries[-1]


def build_cumulative_weights(entries):
    """Precomputes a running-total array once, so picking a weighted entry
    later is a binary search (bisect) instead of scanning all 50000
    entries every single roll."""
    cum = []
    running = 0
    for entry in entries:
        running += entry.get("weight", 1)
        cum.append(running)
    return cum, running


def weighted_pick(entries, cum_weights, total_weight):
    roll = random.uniform(0, total_weight)
    idx = bisect.bisect_left(cum_weights, roll)
    if idx >= len(entries):
        idx = len(entries) - 1
    return entries[idx]


def weighted_pick_best_of_n(entries, cum_weights, total_weight, n):
    """Statistically equivalent to rolling weighted_pick() n times and
    keeping the strongest, but O(1) instead of O(n) -- rolling n times for
    real is what made race_luck (and now drop_luck) lag/crash once the
    upgrade level pushed n into the thousands+.

    Relies on `entries` being ordered weakest-to-strongest, which is true
    for both RACES (index increases with power) and each ITEMS_BY_RARITY
    pool (same ordering, preserved by generation and by the dict-of-lists
    build below).

    The trick: if U ~ Uniform(0,1), then U**(1/n) has the exact same
    distribution as max(U_1, ..., U_n) for n iid Uniform(0,1) draws. Our
    cumulative-weight array is already an (unnormalized) CDF over
    weakest->strongest, so inverting it at U**(1/n) via one bisect gives
    the same result as generating n samples and taking the best -- without
    ever looping over n.
    """
    if n <= 1:
        roll = random.uniform(0, total_weight)
    else:
        roll = (random.random() ** (1.0 / n)) * total_weight
    idx = bisect.bisect_left(cum_weights, roll)
    if idx >= len(entries):
        idx = len(entries) - 1
    return entries[idx]


# =============================================================================
# JSON DATA LOADING
# =============================================================================
def load_json(path, fallback):
    if not os.path.exists(path):
        return fallback
    with open(path, "r") as f:
        return json.load(f)


FALLBACK_REALMS = [
    {"name": "Mortal", "hp_multiplier": "1", "atk_multiplier": "1", "qi_multiplier": "1"},
]

FALLBACK_RACES = [
    {"name": "Human", "rarity": "Common", "hp_mult": "1.0", "atk_mult": "1.0", "qi_mult": "1.0", "weight": 1.0},
]

FALLBACK_ITEMS = [
    {"name": "Wooden Sword", "rarity": "Common", "category": "Weapon", "hp_mult": "1.0", "atk_mult": "1.01", "qi_mult": "1.0", "weight": 100.0},
]


def _decimalize_realm(r):
    return {
        "name": r["name"],
        "hp_multiplier": D(r["hp_multiplier"]),
        "atk_multiplier": D(r["atk_multiplier"]),
        "qi_multiplier": D(r["qi_multiplier"]),
    }


def _decimalize_bonused(entry):
    out = dict(entry)
    # neutral default is 1 (a no-op multiplier), NOT 0 -- these get
    # multiplied straight into player stats now, so a stray 0 would zero
    # the stat out instead of doing nothing.
    out["hp_mult"] = D(entry.get("hp_mult", 1))
    out["atk_mult"] = D(entry.get("atk_mult", 1))
    out["qi_mult"] = D(entry.get("qi_mult", 1))
    # weight stays float -- RNG only, see module docstring
    out["weight"] = float(entry.get("weight", 1.0))
    return out


REALMS = [_decimalize_realm(r) for r in load_json("cultivationV1/realms.json", FALLBACK_REALMS)]
RACES = [_decimalize_bonused(r) for r in load_json("cultivationV1/races.json", FALLBACK_RACES)]
ITEMS = [_decimalize_bonused(i) for i in load_json("cultivationV1/items.json", FALLBACK_ITEMS)]

# group items by rarity once, so a kill can just grab from the matching
# bucket instead of filtering the whole list every time
ITEMS_BY_RARITY = {}
for item in ITEMS:
    ITEMS_BY_RARITY.setdefault(item["rarity"], []).append(item)

ITEMS_CUM_BY_RARITY = {}
for rarity, pool in ITEMS_BY_RARITY.items():
    ITEMS_CUM_BY_RARITY[rarity] = build_cumulative_weights(pool)

RACE_CUM_WEIGHTS, RACE_WEIGHT_TOTAL = build_cumulative_weights(RACES)

# Inventory is capped per category so it can never grow into the
# thousands-of-rows that used to make the inventory screen lag/crash. A
# category maps to exactly one stat multiplier -- see generate_items.py.
MAX_ITEMS_PER_CATEGORY = 50
CATEGORY_STAT_FIELD = {"Weapon": "atk_mult", "Armor": "hp_mult", "Qi Treasure": "qi_mult"}
CATEGORY_TOTAL_ATTR = {"Weapon": "item_atk_mult_total", "Armor": "item_hp_mult_total", "Qi Treasure": "item_qi_mult_total"}

# must match generate_items.py's RARITIES / rarity_of() ordering exactly,
# since drop_luck's rarity shift steps one entry up this list.
RARITY_ORDER = ["Common", "Uncommon", "Rare", "Epic", "Legendary"]


def shifted_rarity(rarity, drop_luck_level):
    """With rising probability as drop_luck_level grows (capped at 50%),
    bumps a drop's rarity pool one tier above what the enemy would
    normally drop -- on top of the O(1) best-of-N roll already applied
    within whichever pool gets picked."""
    if drop_luck_level <= 0 or rarity not in RARITY_ORDER:
        return rarity
    chance = min(0.5, drop_luck_level / 200.0)
    if random.random() < chance:
        idx = RARITY_ORDER.index(rarity)
        if idx < len(RARITY_ORDER) - 1:
            return RARITY_ORDER[idx + 1]
    return rarity


ENEMY_TIERS = [
    {"tier": "Common", "weight": 100, "hp_mult_min": 0.7, "hp_mult_max": 1.0, "atk_mult_min": 0.5, "atk_mult_max": 0.8},
    {"tier": "Uncommon", "weight": 45, "hp_mult_min": 1.0, "hp_mult_max": 1.3, "atk_mult_min": 0.8, "atk_mult_max": 1.0},
    {"tier": "Rare", "weight": 18, "hp_mult_min": 1.3, "hp_mult_max": 1.7, "atk_mult_min": 1.0, "atk_mult_max": 1.3},
    {"tier": "Epic", "weight": 6, "hp_mult_min": 1.7, "hp_mult_max": 2.2, "atk_mult_min": 1.3, "atk_mult_max": 1.7},
    {"tier": "Legendary", "weight": 1, "hp_mult_min": 2.2, "hp_mult_max": 3.0, "atk_mult_min": 1.7, "atk_mult_max": 2.2},
]

DROP_COUNT_WEIGHTS = [
    {"count": 0, "weight": 15},
    {"count": 1, "weight": 65},
    {"count": 2, "weight": 15},
    {"count": 3, "weight": 5},
]

# ANTI-CHEESE FLOOR: no matter how low a tier is dialed (manual_tier or
# otherwise), an enemy must take at least this many player attacks to
# kill. Without this, a player could set manual_tier far below their own
# real stats and 1-2 shot an endless stream of enemies -- guaranteed,
# instant, zero-risk kills (dying just respawns a fresh enemy at full HP,
# see battle_tick(), so there was never any downside to fighting trivial
# enemies either). create_random_enemy() enforces this by flooring
# enemy_hp at player.atk * MIN_HITS_TO_KILL -- since that floor is keyed
# off the player's own *current* atk, it rises right along with the
# player's real power and can never be out-scaled by grinding.
MIN_HITS_TO_KILL = 5

# ANTI-CHEESE CAP: recompute_category_total() used to multiply
# mult ** quantity with no limit on quantity, so grinding the same weak
# drop over and over made that item's contribution to player power grow
# without bound -- literally an unbounded exponent, free for the farming.
# Quantity past this cap still counts for display ("you own x9,999 of
# this"), it just stops adding further power.
ITEM_STACK_EXPONENT_CAP = 100

# PER-TICK SAFETY VALVE: cultivate_tick() chains through as many
# breakthroughs as the current qi covers (see breakthrough()/
# cultivate_tick() below), which is what lets a big enough qi surplus
# jump many realms in a single tick instead of wasting everything above
# max_qi on just one. Measured cost is roughly ~0.1ms per breakthrough
# even at the largest realms (Decimal arithmetic on numbers with
# thousands of digits isn't free), so a genuinely extreme surplus -- the
# kind you'd only see very deep into an idle session -- could still chain
# through hundreds of thousands of breakthroughs and stall a single tick
# for tens of seconds. Capping how many one cultivate_tick() call
# processes keeps every tick fast and bounded. Nothing is lost: any
# leftover qi (and surplus beyond it) simply carries over and keeps
# chaining on the following tick(s) until it's fully caught up.
MAX_BREAKTHROUGHS_PER_TICK = 5000


@functools.lru_cache(maxsize=None)
def stage_growth_rates(realm_index):
    """Derives within-realm per-stage growth from THIS realm vs the NEXT
    one, instead of one ratio computed once from realm 0->1 and reused
    forever. The old approach assumed a single constant ratio held across
    all 50,000 realms, which is only true for a pure geometric curve -- and
    a pure geometric curve over 500,000 breakthroughs is exactly what made
    early growth imperceptible (see gen_realms.py). Recomputing per realm
    keeps every stage-to-stage step exactly on the curve stored in
    realms.json, whatever shape that curve takes, so breakthroughs still
    never lose power."""
    if realm_index >= len(REALMS) - 1:
        return D1, D1, D1  # max realm: nothing further to interpolate toward

    this_realm, next_realm = REALMS[realm_index], REALMS[realm_index + 1]
    n = len(STAGE_NAMES)
    exp = D1 / n
    hp_g = safe_pow(next_realm["hp_multiplier"] / this_realm["hp_multiplier"], exp)
    atk_g = safe_pow(next_realm["atk_multiplier"] / this_realm["atk_multiplier"], exp)
    qi_g = safe_pow(next_realm["qi_multiplier"] / this_realm["qi_multiplier"], exp)
    return hp_g, atk_g, qi_g


# =============================================================================
# DATA CLASSES -- just hold numbers, no pygame_gui knowledge at all
# =============================================================================
class Player:
    def __init__(self):
        self.race = None
        self.talent = Decimal("1.0")

        self.realm_index = 0
        self.stage_index = 0

        self.max_hp = Decimal(100)
        self.hp = self.max_hp
        self.atk = Decimal(10)
        self.max_qi = Decimal(50)
        self.qi = D0
        self.spirit_stones = D0

        self.cultivating = False
        self.attacked = False
        self.inventory = []

    def attack(self, target):
        if target.hp > self.atk:
            target.hp -= self.atk
        else:
            target.hp = D0
            target.defeated = True


class Enemy:
    def __init__(self, max_hp, atk, tier):
        self.max_hp = max_hp
        self.hp = max_hp
        self.atk = atk
        self.tier = tier
        self.defeated = False

    def attack(self, target):
        if target.hp > self.atk:
            target.hp -= self.atk
        else:
            target.hp = D0


# =============================================================================
# UPGRADES -- data-driven so the UI layer can loop over them generically
# (build one small panel per upgrade, in a grid) instead of hand-wiring a
# button/label pair per upgrade. Adding a 5th upgrade later means adding
# one entry here; the UI grid picks it up automatically.
# =============================================================================
UPGRADE_DEFS = {
    "talent_cap": {
        "label": "Talent Cap",
        "cost_base": Decimal(20),
        "attr": "talent_cap_level",
        "describe": lambda game: f"Max talent roll: {format_big(game.talent_max())}",
    },
    "race_luck": {
        "label": "Race Luck",
        "cost_base": Decimal(15),
        "attr": "race_luck_level",
        "describe": lambda game: f"{format_big(1 + game.race_luck_level)} rolls, keeps best",
    },
    "qi_gain": {
        "label": "Qi Gain",
        "cost_base": Decimal(25),
        "attr": "qi_gain_level",
        "describe": lambda game: f"x{format_big(safe_pow(QI_GAIN_PER_LEVEL, game.qi_gain_level))} qi gain",
    },
    "reinc_multi": {
        "label": "Reinc Multiplier",
        "cost_base": Decimal(30),
        "attr": "reinc_multi_level",
        "describe": lambda game: f"x{format_big(safe_pow(REINC_MULTI_PER_LEVEL, game.reinc_multi_level))} points earned",
    },
    "drop_luck": {
        "label": "Drop Luck",
        "cost_base": Decimal(20),
        "attr": "drop_luck_level",
        "describe": lambda game: (
            f"{format_big(1 + game.drop_luck_level)} item rolls, "
            f"+{format_big(min(Decimal(50), D(game.drop_luck_level) / 2))}% rarity shift"
        ),
    },
}

# each level MULTIPLIES the previous total instead of adding a flat %,
# same philosophy as item/race mults -- see module docstring.
QI_GAIN_PER_LEVEL = Decimal("1.05")
REINC_MULTI_PER_LEVEL = Decimal("1.10")


def cost_of_levels(current_level, cost_base, k):
    """Total cost to buy k additional levels starting from current_level,
    where level L+1 costs cost_base*(L+1), an arithmetic series."""
    if k <= 0:
        return D0
    base = D(cost_base)
    L = D(current_level)
    k = D(k)
    return base * (k * L + k * (k + 1) / 2)


# HARD CAP ON UPGRADE LEVELS: raising Decimal's Emax (see notes at the top
# of this file) stopped reincarnation_points from ever throwing
# decimal.Overflow, but it also means points can now genuinely reach
# magnitudes with millions+ of decimal digits. That's fine for Decimal
# itself (prec=80 keeps it to 80 *significant* digits internally,
# regardless of how huge the exponent is -- see format_big/safe_pow,
# which stay cheap at any magnitude). It stops being fine the moment
# anything needs the *exact* integer value: int(some_huge_decimal) has to
# materialize every digit, including all the trailing zeros, which is
# exactly what threw MemoryError here. There's no clever algorithm around
# that -- an exact integer with a billion digits needs a machine with
# room for a billion digits, full stop. So upgrade levels are capped here
# at a level far beyond anything that meaningfully changes gameplay
# (safe_pow's own emergency clamp kicks in long before this), which keeps
# every int() in this file working on a normal-sized number no matter how
# large reincarnation_points gets.
MAX_UPGRADE_LEVEL = 10 ** 15


def max_affordable_levels(current_level, cost_base, available_points):
    """How many additional levels can be bought with available_points,
    solved with the quadratic formula on the arithmetic-series cost sum
    instead of looping level-by-level -- available_points can be an
    arbitrarily large Decimal (letter-suffix territory), where looping one
    level at a time would be far too slow.

    Capped at MAX_UPGRADE_LEVEL (see its docstring above). When points are
    so large that affording the entire remaining stretch up to the cap is
    a given, that's returned directly WITHOUT ever running the quadratic
    solve or calling int() on anything -- that's what makes this safe even
    when available_points has more digits than could ever be turned into
    an exact Python int."""
    current_level = min(int(current_level), MAX_UPGRADE_LEVEL)
    remaining_to_cap = MAX_UPGRADE_LEVEL - current_level
    if remaining_to_cap <= 0:
        return 0

    base = D(cost_base)
    L = D(current_level)
    P = D(available_points)

    if P < base * (L + 1):
        return 0  # can't even afford the very next level

    # Comparing Decimals (even astronomically large ones) is cheap --
    # no int() involved. If filling every remaining level up to the cap
    # is already affordable, stop here; this is the branch that protects
    # against P being too large to ever run the sqrt/int() path below.
    if cost_of_levels(current_level, cost_base, remaining_to_cap) <= P:
        return remaining_to_cap

    # Past this point P is provably LESS than the cost of remaining_to_cap
    # levels, so the true affordable k is provably < MAX_UPGRADE_LEVEL --
    # a perfectly normal-sized integer, safe to materialize with int().
    a = base / 2
    b = base * (L + Decimal("0.5"))
    c = -P
    discriminant = b * b - 4 * a * c
    k = int((-b + discriminant.sqrt()) / (2 * a))
    k = max(0, min(k, remaining_to_cap))

    # the quadratic can land off-by-one from Decimal rounding at the
    # boundary -- nudge to the exact correct integer against real cost.
    while k > 0 and cost_of_levels(current_level, cost_base, k) > available_points:
        k -= 1
    while k < remaining_to_cap and cost_of_levels(current_level, cost_base, k + 1) <= available_points:
        k += 1
    return k


# =============================================================================
# GAMELOGIC -- only game rules here, never creates a button/label/panel.
# =============================================================================
class GameLogic:
    def __init__(self):
        self.reincarnation_points = D0
        self.talent_cap_level = 0
        self.race_luck_level = 0
        self.qi_gain_level = 0
        self.reinc_multi_level = 0
        self.drop_luck_level = 0

        # running totals of everything the inventory grants, kept up to
        # date incrementally -- these are real multipliers now (D1 =
        # neutral), not percentage totals. inventory_index gives O(1)
        # lookup by (name, hp_mult, atk_mult, qi_mult) so a duplicate drop
        # doesn't need to scan the whole list. inventory_by_category holds
        # at most MAX_ITEMS_PER_CATEGORY entries per category -- see
        # add_item_to_inventory().
        self.item_hp_mult_total = D1
        self.item_atk_mult_total = D1
        self.item_qi_mult_total = D1
        self.inventory_index = {}
        self.inventory_by_category = {cat: [] for cat in CATEGORY_STAT_FIELD}

        self.player = Player()
        self.roll_new_life()

        self.battling = False
        self.enemy = None

        # None = auto (enemy scales off the player's own current stats,
        # like before). A Decimal = the player picked a fixed power level
        # via set_manual_tier() -- enemies scale off that instead, letting
        # them fight anywhere from trivially weak to the strongest tier
        # the game can represent, independent of their own progress.
        self.manual_tier = None

        # inventory text is expensive to rebuild, so drops just flip this
        # flag instead of rebuilding immediately. The UI layer only
        # rebuilds when the inventory tab is actually being looked at.
        self.inventory_dirty = True

    def talent_max(self):
        return Decimal("1.5") + self.talent_cap_level * Decimal("0.1")

    def pick_race(self):
        """Statistically equivalent to rolling `1 + race_luck_level`
        weighted races and keeping the strongest, but O(1) -- see
        weighted_pick_best_of_n()'s docstring. This is what used to
        lag/crash reincarnation once race_luck_level got large."""
        rolls = 1 + self.race_luck_level
        return weighted_pick_best_of_n(RACES, RACE_CUM_WEIGHTS, RACE_WEIGHT_TOTAL, rolls)

    def item_key(self, item):
        return (item["name"], item["hp_mult"], item["atk_mult"], item["qi_mult"])

    def recompute_category_total(self, category):
        """Multiplies together every kept item's relevant stat mult (each
        raised to its own quantity), and stores the result as the running
        total game consults in recalculate_stats()/qi_gain_per_tick()."""
        stat_field = CATEGORY_STAT_FIELD[category]
        bucket = self.inventory_by_category[category]

        total = D1
        for entry in bucket:
            effective_qty = min(entry["quantity"], ITEM_STACK_EXPONENT_CAP)
            total *= safe_pow(entry[stat_field], effective_qty)
        setattr(self, CATEGORY_TOTAL_ATTR[category], total)

    def rebuild_inventory_totals(self):
        """Recomputes the per-category buckets, lookup index, and running
        totals from scratch. Only needed once, right after loading a save
        -- everything else updates these incrementally in
        add_item_to_inventory()."""
        self.inventory_index = {}
        self.inventory_by_category = {cat: [] for cat in CATEGORY_STAT_FIELD}

        for entry in self.player.inventory:
            self.inventory_index[self.item_key(entry)] = entry
            self.inventory_by_category[entry["category"]].append(entry)

        for category in CATEGORY_STAT_FIELD:
            self.recompute_category_total(category)

    def roll_new_life(self):
        """Used both for the very first character and for reincarnation --
        fresh race, fresh talent, everything reset to the start."""
        player = self.player
        player.race = self.pick_race()
        talent_roll = round(random.uniform(0.8, float(self.talent_max())), 2)
        player.talent = D(talent_roll)
        player.realm_index = 0
        player.stage_index = 0
        player.qi = D0
        player.inventory = []
        player.cultivating = False
        self.inventory_index = {}
        self.inventory_by_category = {cat: [] for cat in CATEGORY_STAT_FIELD}
        self.item_hp_mult_total = D1
        self.item_atk_mult_total = D1
        self.item_qi_mult_total = D1
        self.inventory_dirty = True
        self.recalculate_stats()
        player.hp = player.max_hp

    def recalculate_stats(self):
        """max_qi (how much qi a breakthrough needs) only depends on realm
        and stage. Race/item qi_mult instead speeds up qi_gain_per_tick(),
        making cultivation faster rather than making breakthroughs harder.

        Stage growth is derived fresh per realm via stage_growth_rates()
        (see its docstring for why), so stage X of realm R and stage 0 of
        realm R+1 sit on the exact same curve stored in realms.json. Power
        only ever goes up on breakthrough, never resets."""
        player = self.player
        realm = REALMS[player.realm_index]
        race = player.race

        hp_growth, atk_growth, qi_growth = stage_growth_rates(player.realm_index)
        stage_hp = safe_pow(hp_growth, player.stage_index)
        stage_atk = safe_pow(atk_growth, player.stage_index)
        stage_qi = safe_pow(qi_growth, player.stage_index)

        player.max_hp = (Decimal(100) * realm["hp_multiplier"] * stage_hp
                          * race["hp_mult"] * self.item_hp_mult_total)
        player.atk = (Decimal(10) * realm["atk_multiplier"] * stage_atk
                      * race["atk_mult"] * self.item_atk_mult_total)
        player.max_qi = Decimal(50) * realm["qi_multiplier"] * stage_qi

    def qi_gain_per_tick(self):
        player = self.player
        qi_affinity = player.race["qi_mult"] * self.item_qi_mult_total
        qi_upgrade_mult = safe_pow(QI_GAIN_PER_LEVEL, self.qi_gain_level)
        return player.talent * qi_affinity * qi_upgrade_mult

    def toggle_cultivating(self):
        self.player.cultivating = not self.player.cultivating
        return self.player.cultivating

    def breakthrough(self):
        """Advances exactly one stage (and rolls into the next realm if
        that was the last stage). Carries any qi above max_qi forward
        instead of discarding it -- previously this hard-reset qi to 0,
        so if qi_gain_per_tick() was much bigger than what a stage
        needed, the entire excess above max_qi was thrown away every
        single breakthrough. cultivate_tick() calls this in a loop so a
        big enough surplus chains straight through multiple stages/realms
        in one tick instead of needing one tick per breakthrough."""
        player = self.player
        player.qi -= player.max_qi
        player.stage_index += 1

        if player.stage_index >= len(STAGE_NAMES):
            player.stage_index = 0
            if player.realm_index < len(REALMS) - 1:
                player.realm_index += 1

        self.recalculate_stats()
        player.hp = player.max_hp

    def cultivate_tick(self):
        player = self.player
        player.qi += self.qi_gain_per_tick()

        # keep breaking through as long as the accumulated qi already
        # covers the (freshly recalculated) requirement for the next
        # stage -- lets one tick chain through many realms at once when
        # qi income far outpaces what's needed, instead of being capped
        # at one breakthrough per tick. Bounded by
        # MAX_BREAKTHROUGHS_PER_TICK so a pathologically large surplus
        # can't stall this single call -- see its docstring above.
        processed = 0
        while player.qi >= player.max_qi and processed < MAX_BREAKTHROUGHS_PER_TICK:
            at_max_realm = player.realm_index == len(REALMS) - 1
            at_max_stage = player.stage_index == len(STAGE_NAMES) - 1
            if at_max_realm and at_max_stage:
                player.qi = player.max_qi  # capped, nothing left to break through to
                return
            self.breakthrough()
            processed += 1

    def toggle_battle(self):
        self.battling = not self.battling
        self.player.attacked = False
        return self.battling

    def set_manual_tier(self, tier_str):
        """Lets the player fight enemies at a fixed power level instead of
        the default (enemies scaled off their own current stats). Accepts
        the exact notation format_big() displays -- e.g. '1a' targets
        roughly 1000 power, '999ZZ' targets the strongest tier the game
        can represent. An empty string clears it and goes back to auto.
        Returns True on success, False if the text couldn't be parsed (in
        which case the previous tier, or lack of one, is left untouched)."""
        tier_str = tier_str.strip()
        if not tier_str:
            self.manual_tier = None
            return True
        try:
            value = parse_big(tier_str)
        except (ValueError, InvalidOperation):
            return False
        if value <= 0:
            return False
        self.manual_tier = value
        return True

    def create_random_enemy(self):
        tier_info = weighted_choice(ENEMY_TIERS)
        hp_mult = D(random.uniform(tier_info["hp_mult_min"], tier_info["hp_mult_max"]))
        atk_mult = D(random.uniform(tier_info["atk_mult_min"], tier_info["atk_mult_max"]))

        if self.manual_tier is not None:
            # same ratio Player() starts with (100 hp / 10 atk) so a manual
            # tier reads the same way the player's own power would.
            base_hp = self.manual_tier
            base_atk = self.manual_tier / Decimal(10)
        else:
            base_hp = self.player.max_hp
            base_atk = self.player.atk

        enemy_hp = (base_hp * hp_mult) + D1
        enemy_atk = (base_atk * atk_mult) + D1

        # see MIN_HITS_TO_KILL docstring above -- closes the "dial the
        # tier down until every kill is a 1-shot" exploit.
        min_hp = self.player.atk * MIN_HITS_TO_KILL
        if enemy_hp < min_hp:
            enemy_hp = min_hp

        self.enemy = Enemy(enemy_hp, enemy_atk, tier_info["tier"])

    def add_item_to_inventory(self, item):
        """Items are identified by name + stats, not just name -- two items
        can share a flavor name but roll different mults. A real match
        just bumps quantity instead of adding a duplicate line.

        Each category (Weapon/Armor/Qi Treasure) is capped at
        MAX_ITEMS_PER_CATEGORY unique entries -- once full, a new drop only
        gets kept if it beats the weakest entry currently held in that
        category (which then gets bumped out); otherwise it's discarded.
        This is what keeps the inventory screen from growing without bound
        and lagging/crashing."""
        category = item["category"]
        stat_field = CATEGORY_STAT_FIELD[category]
        key = self.item_key(item)
        owned = self.inventory_index.get(key)

        if owned is not None:
            owned["quantity"] += 1
            self.recompute_category_total(category)
            self.inventory_dirty = True
            return

        bucket = self.inventory_by_category[category]
        if len(bucket) < MAX_ITEMS_PER_CATEGORY:
            new_entry = dict(item)
            new_entry["quantity"] = 1
            bucket.append(new_entry)
            self.player.inventory.append(new_entry)
            self.inventory_index[key] = new_entry
        else:
            weakest = min(bucket, key=lambda e: e[stat_field])
            if item[stat_field] <= weakest[stat_field]:
                return  # not strong enough to bump anything out -- discarded
            bucket.remove(weakest)
            self.player.inventory.remove(weakest)
            del self.inventory_index[self.item_key(weakest)]
            new_entry = dict(item)
            new_entry["quantity"] = 1
            bucket.append(new_entry)
            self.player.inventory.append(new_entry)
            self.inventory_index[key] = new_entry

        self.recompute_category_total(category)
        self.inventory_dirty = True

    def on_enemy_defeat(self):
        base_rarity = self.enemy.tier
        num_drops = weighted_choice(DROP_COUNT_WEIGHTS)["count"]
        rolls = 1 + self.drop_luck_level

        for _ in range(num_drops):
            # drop_luck can bump the pool up a rarity tier before rolling
            # within it, on top of the best-of-`rolls` roll inside
            # whichever pool gets picked.
            rarity = shifted_rarity(base_rarity, self.drop_luck_level)
            drop_pool = ITEMS_BY_RARITY.get(rarity, ITEMS)
            cum_weights, total_weight = ITEMS_CUM_BY_RARITY.get(rarity, (None, 0))

            if cum_weights:
                dropped_item = weighted_pick_best_of_n(drop_pool, cum_weights, total_weight, rolls)
            else:
                dropped_item = random.choice(drop_pool)
            self.add_item_to_inventory(dropped_item)

        if num_drops > 0:
            self.recalculate_stats()

        return num_drops

    def battle_tick(self):
        player = self.player
        enemy = self.enemy
        num_drops = 0

        if not player.attacked:
            player.attack(enemy)
            player.attacked = True
        else:
            enemy.attack(player)
            player.attacked = False

        if enemy.defeated:
            player.spirit_stones += (enemy.max_hp * Decimal("0.3")).to_integral_value(rounding=ROUND_FLOOR)
            num_drops = self.on_enemy_defeat()
            player.hp = player.max_hp
            self.create_random_enemy()
        elif player.hp <= 0:
            player.hp = player.max_hp
            self.create_random_enemy()

        return num_drops

    def expected_reincarnation_points(self):
        """Same formula reincarnate() uses to award points, but read-only.
        Only realm_index matters -- stage_index does NOT affect this, on
        purpose."""
        player = self.player
        if player.realm_index <= 0:
            return D0

        base = Decimal(5) * (Decimal("1.15") ** player.realm_index)
        upgrade_mult = safe_pow(REINC_MULTI_PER_LEVEL, self.reinc_multi_level)
        return (base * upgrade_mult).to_integral_value(rounding=ROUND_FLOOR)

    def reincarnate(self):
        """Resets the character back to square one but keeps (and grows)
        reincarnation points, which only get awarded if you'd actually
        advanced at least one realm since your last life."""
        points_gained = self.expected_reincarnation_points()
        self.reincarnation_points += points_gained

        self.roll_new_life()
        self.battling = False
        self.save()
        return points_gained

    # -------------------------------------------------------------------
    # Upgrades -- one generic entry point instead of 4 near-identical
    # upgrade_x() methods. levels="max" buys as many as reincarnation
    # points currently afford.
    # -------------------------------------------------------------------
    def upgrade_cost_next(self, key):
        d = UPGRADE_DEFS[key]
        level = getattr(self, d["attr"])
        return cost_of_levels(level, d["cost_base"], 1)

    def buy_upgrade(self, key, levels=1):
        d = UPGRADE_DEFS[key]
        level = getattr(self, d["attr"])

        if levels == "max":
            levels = max_affordable_levels(level, d["cost_base"], self.reincarnation_points)
        levels = min(levels, MAX_UPGRADE_LEVEL - level)  # see MAX_UPGRADE_LEVEL docstring
        if levels <= 0:
            return 0

        cost = cost_of_levels(level, d["cost_base"], levels)
        if cost > self.reincarnation_points:
            return 0

        self.reincarnation_points -= cost
        setattr(self, d["attr"], level + levels)
        self.save()
        return levels

    # -------------------------------------------------------------------
    # Save / load -- Decimal isn't JSON-serializable natively, so every
    # Decimal field is round-tripped through str() explicitly.
    # -------------------------------------------------------------------
    def save(self):
        def dstr(x):
            return str(x)

        inventory_out = []
        for entry in self.player.inventory:
            e = dict(entry)
            e["hp_mult"] = dstr(e["hp_mult"])
            e["atk_mult"] = dstr(e["atk_mult"])
            e["qi_mult"] = dstr(e.get("qi_mult", D1))
            inventory_out.append(e)

        state = {
            "reincarnation_points": dstr(self.reincarnation_points),
            "talent_cap_level": self.talent_cap_level,
            "race_luck_level": self.race_luck_level,
            "qi_gain_level": self.qi_gain_level,
            "reinc_multi_level": self.reinc_multi_level,
            "drop_luck_level": self.drop_luck_level,
            "manual_tier": dstr(self.manual_tier) if self.manual_tier is not None else None,
            "race": {
                **self.player.race,
                "hp_mult": dstr(self.player.race["hp_mult"]),
                "atk_mult": dstr(self.player.race["atk_mult"]),
                "qi_mult": dstr(self.player.race["qi_mult"]),
            },
            "talent": dstr(self.player.talent),
            "realm_index": self.player.realm_index,
            "stage_index": self.player.stage_index,
            "max_hp": dstr(self.player.max_hp),
            "hp": dstr(self.player.hp),
            "atk": dstr(self.player.atk),
            "max_qi": dstr(self.player.max_qi),
            "qi": dstr(self.player.qi),
            "spirit_stones": dstr(self.player.spirit_stones),
            "inventory": inventory_out,
        }
        with open(SAVE_FILE, "w") as f:
            json.dump(state, f, indent=2)

    def load(self):
        if not os.path.exists(SAVE_FILE):
            return  # no save yet, keep the freshly rolled character

        with open(SAVE_FILE, "r") as f:
            state = json.load(f)

        self.reincarnation_points = D(state["reincarnation_points"])
        self.talent_cap_level = state["talent_cap_level"]
        self.race_luck_level = state["race_luck_level"]
        self.qi_gain_level = state.get("qi_gain_level", 0)
        self.reinc_multi_level = state.get("reinc_multi_level", 0)
        self.drop_luck_level = state.get("drop_luck_level", 0)
        saved_tier = state.get("manual_tier")
        self.manual_tier = D(saved_tier) if saved_tier is not None else None

        player = self.player
        race = dict(state["race"])
        race["hp_mult"] = D(race["hp_mult"])
        race["atk_mult"] = D(race["atk_mult"])
        race["qi_mult"] = D(race["qi_mult"])
        player.race = race

        player.talent = D(state["talent"])
        player.realm_index = state["realm_index"]
        player.stage_index = state["stage_index"]
        player.max_hp = D(state["max_hp"])
        player.hp = D(state["hp"])
        player.atk = D(state["atk"])
        player.max_qi = D(state["max_qi"])
        player.qi = D(state["qi"])
        player.spirit_stones = D(state["spirit_stones"])

        inventory = []
        for entry in state["inventory"]:
            e = dict(entry)
            e["hp_mult"] = D(e["hp_mult"])
            e["atk_mult"] = D(e["atk_mult"])
            e["qi_mult"] = D(e.get("qi_mult", 1))
            inventory.append(e)
        player.inventory = inventory

        self.rebuild_inventory_totals()
        self.inventory_dirty = True