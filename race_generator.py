import json
import random
import os

N = 50_000          # 50 raridades x 1000 racas cada
TIER_SIZE = 1000
NUM_TIERS = N // TIER_SIZE  # 50

random.seed(42)

# ---- Curva principal (HP, ATK, SS, STAMINA, QI_MULT) : 1 -> 9e24 em 50.000 passos ----
MAIN_TARGET = 9.0e24
MAIN_GROWTH = MAIN_TARGET ** (1 / (N - 1))  # cresce ~0.115% por raca

# ---- Curva secundaria (TALENT, INT, LUCK, KARMA, WILLPOWER, SPEED, BR_RATE) : 1 -> 9999 ----
SEC_TARGET = 9999.0
SEC_GROWTH = SEC_TARGET ** (1 / (N - 1))    # cresce ~0.0184% por raca

# ---- Peso (weight): decai de 100000 -> 0.0000001 ----
WEIGHT_START = 1_000_000_000.0
WEIGHT_END = 0.0000001
WEIGHT_DECAY = (WEIGHT_END / WEIGHT_START) ** (1 / (N - 1))

def tier_code(t):
    # 0-25 -> A..Z ; 26-49 -> AA..AX
    if t < 26:
        return chr(65 + t)
    t2 = t - 26
    first = chr(65 + (t2 // 26))
    second = chr(65 + (t2 % 26))
    return f"{first}{second}"

TIER_LABELS = ["Comum", "Incomum", "Rara", "Épica", "Lendária", "Mítica",
               "Transcendente", "Absoluta", "Primordial", "Divina"]

def tier_label(t):
    # espalha os 10 nomes de flavor pelos 50 codigos, 5 sub-niveis cada
    return TIER_LABELS[t // 5]

def jitter(value, spread=0.10):
    factor = 1.0 + random.uniform(-spread, spread)
    return value * factor

def r2(x):
    return round(x, 2)

def r_sig(x, sig=3):
    # arredonda para N casas significativas via string, evita sujeira de float
    if x == 0:
        return 0.0
    return float(f"{x:.{sig}g}")

def gen_name(i):
    prefixes = ["Ashen", "Verdant", "Hollow", "Storm", "Ember", "Frost", "Iron", "Void",
                "Jade", "Blood", "Astral", "Gale", "Cinder", "Marsh", "Twilight", "Sable",
                "Radiant", "Umbral", "Molten", "Glacial", "Thorned", "Gilded", "Withered",
                "Luminous", "Feral"]
    roots = ["Wolf", "Serpent", "Wyrm", "Sprite", "Golem", "Fox", "Tortoise", "Phoenix",
             "Djinn", "Naga", "Owl", "Roc", "Kirin", "Wraith", "Titan", "Reaver", "Warden",
             "Seer", "Devourer", "Walker", "Scion", "Vessel", "Entity", "Being", "Fragment"]
    suffix = ["Kin", "Spirit", "Bloodline", "Descendant", "Spawn", "Sage", "Body", "Disciple"]
    idx_p = i % len(prefixes)
    idx_r = (i // len(prefixes)) % len(roots)
    idx_s = i % len(suffix)
    return f"{prefixes[idx_p]} {roots[idx_r]} {suffix[idx_s]} #{i+1:05d}"

races = {}

for i in range(N):
    t = i // TIER_SIZE  # 0-49
    code = tier_code(t)
    label = tier_label(t)

    main_base = MAIN_GROWTH ** i
    sec_base = SEC_GROWTH ** i
    weight = WEIGHT_START * (WEIGHT_DECAY ** i)
    if weight < 1e-7:
        weight = 1e-7

    name = gen_name(i)

    entry = {
        "TIER_CODE": code,
        "TIER_LABEL": label,
        "RARITY_INDEX": i + 1,
        "HP_MULT": r2(jitter(main_base)),
        "ATK_MULT": r2(jitter(main_base)),
        "SS_MULT": r2(jitter(main_base)),
        "STAMINA_MULT": r2(jitter(main_base)),
        "TALENT": max(1, min(9999, round(jitter(sec_base)))),
        "QI_MULT": r2(jitter(main_base)),
        "INT_MULT": min(9999.0, r2(jitter(sec_base))),
        "LUCK_MULT": min(9999.0, r2(jitter(sec_base))),
        "KARMA_MULT": min(9999.0, r2(jitter(sec_base))),
        "DEF_MULT": r2(jitter(main_base * 0.6)),
        "WILLPOWER_MULT": min(9999.0, r2(jitter(sec_base))),
        "SPEED_MULT": min(9999.0, r2(jitter(sec_base))),
        "LIFESPAN_MULT": r2(jitter(main_base * 0.4)),
        "BR_RATE_MULT": min(9999.0, r2(jitter(sec_base))),
        "WEIGHT": r_sig(weight, 3)
    }
    races[name] = entry

output = {"RACE": races}

OUTPUT_PATH = "/home/prange/Desktop/projetorpg-python/races_50000.json"
with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
    json.dump(output, f, separators=(",", ":"), ensure_ascii=False)

size_mb = os.path.getsize(OUTPUT_PATH) / (1024 * 1024)
print(f"Arquivo gerado: {OUTPUT_PATH}  ({size_mb:.2f} MB, {len(races)} racas)")

# ---- Amostra pra conferencia ----
names = list(races.keys())
sample_positions = [0, 999, 1000, 4999, 9999, 24999, 44999, 49999]
print("Amostra de progressao:")
for pos in sample_positions:
    n = names[pos]
    r = races[n]
    print(f"  #{pos+1:5d} [{r['TIER_CODE']:>2s} {r['TIER_LABEL']:14s}] HP={r['HP_MULT']:>15,.2f}  TALENT={r['TALENT']:>5d}  WEIGHT={r['WEIGHT']}")

print(f"\nTotal: {len(races)} racas")
print(f"Main growth/raca: {(MAIN_GROWTH-1)*100:.4f}%  |  Sec growth/raca: {(SEC_GROWTH-1)*100:.4f}%")
print(f"Fim do tier comum (raca 1000) HP_MULT ~ {MAIN_GROWTH**999:.2f}x")