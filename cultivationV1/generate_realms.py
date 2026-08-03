"""
Generates cultivationV1/realms.json.

OLD APPROACH (removed): pick a final target (e.g. 1e18) and back-solve a
per-breakthrough ratio as target ** (1 / total_breakthroughs). With 500,000
breakthroughs (50,000 realms x 10 stages) needed to reach that target, the
resulting per-step growth was ~0.008% -- so tiny that, combined with int()
truncation in game_logic.py, the displayed qi/hp/atk requirement looked
completely frozen for 20-100+ realms in a row. That approach also had a
built-in ceiling problem: float64 overflows around ~1.8e308, so there was
never any way to make early growth bigger without eventually overflowing.

NEW APPROACH: pick the per-breakthrough growth rate directly (no target,
no backsolving) and use Decimal instead of float, which has no overflow
ceiling at all. Growth compounds for real, every single breakthrough, and
the numbers are allowed to get genuinely absurd by realm 50,000 -- that's
normal for this genre, not a bug. game_logic.py formats huge Decimals with
letter suffixes, so nothing overflows and nothing is unreadable.
"""

import json
import os
import random
from decimal import Decimal, getcontext

# headroom for enormous exponents (growth_rate ** 500,000) -- Decimal has
# no overflow ceiling, but precision is still finite, so give it plenty.
getcontext().prec = 80

NUM_REALMS = 50_000
STAGES_PER_REALM = 10  # MUST match len(STAGE_NAMES) in game_logic.py

# Real per-breakthrough growth, chosen directly for game feel -- not
# backsolved from any target. Tune these freely; there is no "safe"
# ceiling to respect anymore, Decimal just keeps growing.
HP_GROWTH_PER_BREAKTHROUGH = Decimal("1.05")
ATK_GROWTH_PER_BREAKTHROUGH = Decimal("1.045")
QI_GROWTH_PER_BREAKTHROUGH = Decimal("1.04")

PREFIXES = [
    "Iron", "Jade", "Astral", "Void", "Blood", "Storm", "Frost", "Ember",
    "Golden", "Crimson", "Silver", "Verdant", "Obsidian", "Thunder",
    "Moonlit", "Sable", "Radiant", "Ashen", "Celestial", "Infernal",
    "Umbral", "Molten", "Glacial", "Gilded", "Withered", "Luminous",
]

SUFFIXES = [
    "Body", "Core", "Soul", "Spirit", "Ascension", "Dominion", "Genesis",
    "Awakening", "Tribulation", "Sovereign", "Nirvana", "Transcendence",
    "Reincarnation", "Enlightenment", "Apex", "Origin", "Zenith", "Void",
]

realms = []

for i in range(NUM_REALMS):
    name = f"{random.choice(PREFIXES)} {random.choice(SUFFIXES)} #{i + 1:05d}"

    # each realm's stored multiplier is the curve sampled at breakthrough
    # i*STAGES_PER_REALM -- i.e. "power at stage 0 of this realm". No
    # jitter -- realms are a strict ladder, jitter could make realm N
    # weaker than realm N-1.
    breakthrough_index = i * STAGES_PER_REALM
    realms.append({
        "name": name,
        # stored as strings: JSON has no Decimal type, and round-tripping
        # through float here would immediately throw away the precision
        # Decimal exists to keep.
        "hp_multiplier": str(HP_GROWTH_PER_BREAKTHROUGH ** breakthrough_index),
        "atk_multiplier": str(ATK_GROWTH_PER_BREAKTHROUGH ** breakthrough_index),
        "qi_multiplier": str(QI_GROWTH_PER_BREAKTHROUGH ** breakthrough_index),
    })

OUTPUT_DIR = "/home/prange/Desktop/python-refactor/cultivationV1"
if not os.path.isdir(OUTPUT_DIR):
    OUTPUT_DIR = "cultivationV1"
os.makedirs(OUTPUT_DIR, exist_ok=True)

output_path = os.path.join(OUTPUT_DIR, "realms.json")
with open(output_path, "w") as f:
    json.dump(realms, f)

print(f"Generated {NUM_REALMS} realms into {output_path}")
print(f"Realm 1:     qi={realms[0]['qi_multiplier']}")
print(f"Realm 2:     qi={realms[1]['qi_multiplier']}")
print(f"Realm 10:    qi={realms[9]['qi_multiplier']}")
print(f"Realm 100:   qi={realms[99]['qi_multiplier']}")
print(f"Realm 1000:  qi={realms[999]['qi_multiplier']}")
final_qi = Decimal(realms[-1]["qi_multiplier"])
print(f"Realm 50000: qi is ~{final_qi:.3E} ({final_qi.adjusted() + 1} digits)")