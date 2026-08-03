"""
Generates cultivationV1/items.json.

Same fix as gen_realms.py/gen_races.py: growth rates chosen directly per
item index instead of back-solved from a target, stored as Decimal
strings. "Pill" removed from the Qi Treasure flavor names -- pills are
becoming their own dedicated system later and shouldn't be generated as
generic loot here anymore.

MULTIPLIERS, NOT PERCENTAGES: hp_mult/atk_mult/qi_mult (formerly
hp_bonus/atk_bonus/qi_bonus) are real multipliers, 1.0 = "does nothing for
this stat". Only one of the three is ever above 1.0 on a given item (a
Weapon only boosts atk_mult, an Armor only hp_mult, a Qi Treasure only
qi_mult) -- the other two sit at exactly 1.0 so multiplying them in never
zeroes anything out. "category" is now stored explicitly instead of being
re-derived from which bonus is nonzero, since game_logic.py needs it to
sort drops into the capped per-category inventory slots (see
MAX_ITEMS_PER_CATEGORY in game_logic.py).
"""

import json
import os
import random
from decimal import Decimal, getcontext

getcontext().prec = 80

N = 50_000
TIER_SIZE = 1000            # 50 tiers x 1000 items each
NUM_TIERS = N // TIER_SIZE

# these 5 names have to match ENEMY_TIERS' "tier" values in game_logic.py
# exactly, since that's what on_enemy_defeat() uses to pick the drop_pool.
# Each rarity covers 10 sub-tiers (50/5), so within "Legendary" you can
# still roll something far stronger than another "Legendary" -- that's
# what the WEIGHT field is for.
RARITIES = ["Common", "Uncommon", "Rare", "Epic", "Legendary"]
SUB_TIERS_PER_RARITY = NUM_TIERS // len(RARITIES)


def rarity_of(t):
    return RARITIES[t // SUB_TIERS_PER_RARITY]


# these are the *excess over 1.0x* for item #1 and the per-item growth
# rate, chosen directly instead of backsolved from a target. The stored
# multiplier is 1 + jitter(base * growth**i). Qi treasures scale less
# aggressively since qi_mult also stacks with race qi_mult and the
# qi_gain upgrade.
FLAT_BASE = Decimal("0.005")
QI_BASE = Decimal("0.005")

FLAT_GROWTH_PER_ITEM = Decimal("1.00055")
QI_GROWTH_PER_ITEM = Decimal("1.00035")

# weight decay is only used for the RNG drop roll, never multiplied into
# player stats, so it stays float -- nowhere near overflow range at this
# scale.
WEIGHT_START = 1_000_000_000.0
WEIGHT_END = 0.0000001
WEIGHT_DECAY = (WEIGHT_END / WEIGHT_START) ** (1 / (N - 1))


def jitter_decimal(value, spread=0.15):
    factor = Decimal(str(1.0 + random.uniform(-spread, spread)))
    return value * factor


def r_sig(x, sig=3):
    if x == 0:
        return 0.0
    return float(f"{x:.{sig}g}")


FLAVORS = [
    "Ancient", "Cracked", "Glowing", "Cursed", "Sacred", "Frozen",
    "Burning", "Ghostly", "Radiant", "Rusty", "Whispering", "Bloodstained",
    "Astral", "Molten", "Umbral", "Gilded",
]

WEAPON_TYPES = ["Sword", "Spear", "Saber", "Bow"]
ARMOR_TYPES = ["Robe", "Boots", "Bracer", "Crown", "Ring"]
# "Pill" removed -- pills are their own system now, not a generic Qi
# Treasure flavor name.
QI_TYPES = ["Core", "Jade Pendant", "Talisman", "Amulet"]
CATEGORIES = ["Weapon", "Armor", "Qi Treasure"]

items = []

for i in range(N):
    t = i // TIER_SIZE
    rarity = rarity_of(t)
    weight = max(WEIGHT_START * (WEIGHT_DECAY ** i), 1e-7)

    category = random.choice(CATEGORIES)
    flat_base = FLAT_BASE * (FLAT_GROWTH_PER_ITEM ** i)
    qi_base = QI_BASE * (QI_GROWTH_PER_ITEM ** i)
    ONE = Decimal(1)

    if category == "Qi Treasure":
        type_name = random.choice(QI_TYPES)
        hp_mult, atk_mult = ONE, ONE
        qi_mult = ONE + jitter_decimal(qi_base)
    elif category == "Weapon":
        type_name = random.choice(WEAPON_TYPES)
        hp_mult, qi_mult = ONE, ONE
        atk_mult = ONE + jitter_decimal(flat_base)
    else:
        type_name = random.choice(ARMOR_TYPES)
        atk_mult, qi_mult = ONE, ONE
        hp_mult = ONE + jitter_decimal(flat_base)

    name = f"{random.choice(FLAVORS)} {type_name} #{i + 1:05d}"

    items.append({
        "name": name,
        "rarity": rarity,
        "category": category,
        "hp_mult": str(hp_mult),
        "atk_mult": str(atk_mult),
        "qi_mult": str(qi_mult),
        "weight": r_sig(weight, 3),
    })

OUTPUT_DIR = "/home/prange/Desktop/python-refactor/cultivationV1"
if not os.path.isdir(OUTPUT_DIR):
    OUTPUT_DIR = "cultivationV1"
os.makedirs(OUTPUT_DIR, exist_ok=True)

output_path = os.path.join(OUTPUT_DIR, "items.json")
with open(output_path, "w") as f:
    json.dump(items, f)

print(f"Generated {N} items into {output_path}")
print(f"Item #1:     {items[0]}")
print(f"Item #25000: name={items[24999]['name']}")
print(f"Item #50000: name={items[-1]['name']}")