"""
Generates cultivationV1/races.json.

Same fix as gen_realms.py: growth rates are chosen directly per race index
instead of back-solved from a target, and stored as Decimal strings instead
of float, so there's no artificial ceiling and no precision loss when
game_logic.py loads them.

MULTIPLIERS, NOT PERCENTAGES: hp_mult/atk_mult/qi_mult (formerly
hp_bonus/atk_bonus/qi_bonus) are stored and applied as real multipliers
(1.0 = neutral), not as a percentage that gets summed with other bonuses
and applied once. Race #1 sits barely above 1.0x; race #50000 is a
genuinely absurd multiplier -- that's intentional, same philosophy as the
realm curve. game_logic.py multiplies these directly into the player's
stats instead of doing (1 + bonus).
"""

import json
import os
import random
from decimal import Decimal, getcontext

getcontext().prec = 80

N = 50_000
TIER_SIZE = 1000          # 50 tiers x 1000 races each
NUM_TIERS = N // TIER_SIZE

# these are the *excess over 1.0x* for race #1, and the per-race growth
# rate -- direct, not backsolved. The actual stored multiplier is
# 1 + jitter(base * growth**i), so race #1 is ~1.01x and it compounds from
# there. qi grows slower than hp/atk since it also stacks with talent,
# item qi multipliers, and the qi_gain upgrade.
HP_BASE = Decimal("0.01")
ATK_BASE = Decimal("0.01")
QI_BASE = Decimal("0.01")

HP_GROWTH_PER_RACE = Decimal("1.00065")
ATK_GROWTH_PER_RACE = Decimal("1.00065")
QI_GROWTH_PER_RACE = Decimal("1.0004")

# same decay curve as the item weights -- huge at race #1, essentially
# nothing by race #50000. pick_race() in game_logic.py rolls against this,
# so even with a big race_luck upgrade you're not guaranteed a "Divine"
# race: the top tier holds a tiny fraction of the total weight. Weights
# are only ever used for the RNG roll (never multiplied into player
# stats), so they stay float -- nowhere near float's overflow range at
# this scale, no need for Decimal here.
WEIGHT_START = 1_000_000_000.0
WEIGHT_END = 0.0000001
WEIGHT_DECAY = (WEIGHT_END / WEIGHT_START) ** (1 / (N - 1))

TIER_LABELS = [
    "Common", "Uncommon", "Rare", "Epic", "Legendary",
    "Mythic", "Transcendent", "Absolute", "Primordial", "Divine",
]


def tier_label(t):
    return TIER_LABELS[t // (NUM_TIERS // len(TIER_LABELS))]


def jitter_decimal(value, spread=0.15):
    factor = Decimal(str(1.0 + random.uniform(-spread, spread)))
    return value * factor


PREFIXES = [
    "Storm", "Shadow", "Iron", "Blood", "Jade", "Frost", "Ember", "Void",
    "Golden", "Crimson", "Silver", "Astral", "Thorn", "Verdant", "Obsidian",
    "Ashen", "Radiant", "Umbral", "Molten", "Glacial", "Gilded", "Feral",
]

SUFFIXES = [
    "Human", "Demon", "Spirit Beast", "Dragonkin", "Phoenixborn", "Wraith",
    "Golem", "Kitsune", "Serpentkin", "Beastkin", "Celestial", "Yao",
    "Titan", "Wyrm", "Djinn", "Naga", "Reaver", "Warden", "Devourer",
]

races = []

for i in range(N):
    t = i // TIER_SIZE
    rarity = tier_label(t)

    hp_base = HP_BASE * (HP_GROWTH_PER_RACE ** i)
    atk_base = ATK_BASE * (ATK_GROWTH_PER_RACE ** i)
    qi_base = QI_BASE * (QI_GROWTH_PER_RACE ** i)

    name = f"{random.choice(PREFIXES)} {random.choice(SUFFIXES)} #{i + 1:05d}"
    weight = max(WEIGHT_START * (WEIGHT_DECAY ** i), 1e-7)

    races.append({
        "name": name,
        "rarity": rarity,
        "hp_mult": str(Decimal(1) + jitter_decimal(hp_base)),
        "atk_mult": str(Decimal(1) + jitter_decimal(atk_base)),
        "qi_mult": str(Decimal(1) + jitter_decimal(qi_base)),
        "weight": float(f"{weight:.3g}"),
    })

OUTPUT_DIR = "/home/prange/Desktop/python-refactor/cultivationV1"
if not os.path.isdir(OUTPUT_DIR):
    OUTPUT_DIR = "cultivationV1"
os.makedirs(OUTPUT_DIR, exist_ok=True)

output_path = os.path.join(OUTPUT_DIR, "races.json")
with open(output_path, "w") as f:
    json.dump(races, f)

print(f"Generated {N} races into {output_path}")
print(f"Race #1:     hp_mult={races[0]['hp_mult']}")
print(f"Race #25000: hp_mult={races[24999]['hp_mult'][:20]}...")
print(f"Race #50000: hp_mult={races[-1]['hp_mult'][:20]}...")