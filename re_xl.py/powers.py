class Move:
    def __init__(self, name, base_multiplier, stamina_cost, cooldown,
                 min_mastery_required=0, status_effect=None, status_chance=0.0,
                 stamina_restore=0):
        self.name = name
        self.base_multiplier = base_multiplier
        self.stamina_cost = stamina_cost
        self.cooldown = cooldown
        self.min_mastery_required = min_mastery_required
        self.status_effect = status_effect
        self.status_chance = status_chance
        self.stamina_restore = stamina_restore

        self.current_cooldown = 0


class Power:
    def __init__(self, name, moves, weight=1.0):
        self.name = name
        self.moves = moves
        self.weight = weight


class StatusEffect:
    BURN = "BURN"
    FREEZE = "FREEZE"
    GUARANTEED_DODGE = "GUARANTEED_DODGE"
    ATK_DOWN = "ATK_DOWN"
    STAMINA_DRAIN = "STAMINA_DRAIN"
    POISON = "POISON"
    BLEED = "BLEED"
    VULNERABLE = "VULNERABLE"

    def __init__(self, kind, duration, magnitude):
        self.kind = kind
        self.duration = duration
        self.magnitude = magnitude


# --- Flaming Sword ---
flaming_slash = Move(name="Flaming Slash", base_multiplier=1.0,
                      stamina_cost=10, cooldown=0)

flaming_rush = Move(name="Flaming Rush", base_multiplier=1.8,
                     stamina_cost=25, cooldown=2, min_mastery_required=25)

inferno_stab = Move(name="Inferno Stab", base_multiplier=2.6,
                     stamina_cost=40, cooldown=4, min_mastery_required=75,
                     status_effect=StatusEffect(StatusEffect.BURN, duration=3, magnitude=4),
                     status_chance=0.5)

second_wind = Move(name="Second Wind", base_multiplier=0.0,
                    stamina_cost=0, cooldown=5, stamina_restore=30)

flaming_sword = Power(name="Flaming Sword",
                       moves=[flaming_slash, flaming_rush, inferno_stab, second_wind],
                       weight=3.0)

# --- Frost Fang ---
frost_bite = Move(name="Frost Bite", base_multiplier=1.1,
                   stamina_cost=12, cooldown=0)

frozen_blade = Move(name="Frozen Blade", base_multiplier=1.9,
                     stamina_cost=28, cooldown=2, min_mastery_required=25,
                     status_effect=StatusEffect(StatusEffect.FREEZE, duration=1, magnitude=0),
                     status_chance=0.3)

absolute_zero = Move(name="Absolute Zero", base_multiplier=2.8,
                      stamina_cost=45, cooldown=5, min_mastery_required=75,
                      status_effect=StatusEffect(StatusEffect.ATK_DOWN, duration=3, magnitude=5),
                      status_chance=0.6)

frost_fang = Power(name="Frost Fang", moves=[frost_bite, frozen_blade, absolute_zero], weight=2.0)

# --- Storm Fist ---
thunder_palm = Move(name="Thunder Palm", base_multiplier=1.3,
                     stamina_cost=15, cooldown=1)

static_surge = Move(name="Static Surge", base_multiplier=2.0,
                     stamina_cost=30, cooldown=3, min_mastery_required=30,
                     status_effect=StatusEffect(StatusEffect.STAMINA_DRAIN, duration=2, magnitude=10),
                     status_chance=0.4)

storm_call = Move(name="Storm Call", base_multiplier=3.0,
                   stamina_cost=50, cooldown=6, min_mastery_required=80)

storm_fist = Power(name="Storm Fist", moves=[thunder_palm, static_surge, storm_call], weight=1.0)

# --- Shadow Dance ---
shadow_step = Move(name="Shadow Step", base_multiplier=0.9,
                    stamina_cost=8, cooldown=0,
                    status_effect=StatusEffect(StatusEffect.GUARANTEED_DODGE, duration=1, magnitude=0),
                    status_chance=0.2)

night_strike = Move(name="Night Strike", base_multiplier=2.2,
                     stamina_cost=25, cooldown=2, min_mastery_required=20,
                     status_effect=StatusEffect(StatusEffect.BLEED, duration=3, magnitude=6),
                     status_chance=0.4)

death_mark = Move(name="Death Mark", base_multiplier=1.5,
                   stamina_cost=35, cooldown=4, min_mastery_required=60,
                   status_effect=StatusEffect(StatusEffect.VULNERABLE, duration=4, magnitude=0.3),
                   status_chance=0.5)

shadow_veil = Move(name="Shadow Veil", base_multiplier=0.0,
                    stamina_cost=0, cooldown=6, stamina_restore=20,
                    status_effect=StatusEffect(StatusEffect.GUARANTEED_DODGE, duration=2, magnitude=0),
                    status_chance=1.0)

shadow_dance = Power(name="Shadow Dance",
                      moves=[shadow_step, night_strike, death_mark, shadow_veil],
                      weight=2.0)

# --- Earth Warden ---
stone_skin = Move(name="Stone Skin", base_multiplier=0.0,
                   stamina_cost=15, cooldown=3,
                   status_effect=StatusEffect(StatusEffect.VULNERABLE, duration=2, magnitude=-0.25),
                   status_chance=1.0)

seismic_slam = Move(name="Seismic Slam", base_multiplier=2.0,
                     stamina_cost=30, cooldown=3, min_mastery_required=25,
                     status_effect=StatusEffect(StatusEffect.STAMINA_DRAIN, duration=2, magnitude=15),
                     status_chance=0.4)

tectonic_rupture = Move(name="Tectonic Rupture", base_multiplier=3.2,
                         stamina_cost=50, cooldown=6, min_mastery_required=70,
                         status_effect=StatusEffect(StatusEffect.ATK_DOWN, duration=3, magnitude=8),
                         status_chance=0.5)

crystal_barrier = Move(name="Crystal Barrier", base_multiplier=0.0,
                        stamina_cost=20, cooldown=5,
                        status_effect=StatusEffect(StatusEffect.GUARANTEED_DODGE, duration=2, magnitude=0),
                        status_chance=1.0)

earth_warden = Power(name="Earth Warden",
                      moves=[stone_skin, seismic_slam, tectonic_rupture, crystal_barrier],
                      weight=1.5)

# --- Arcane Weaver ---
mana_bolt = Move(name="Mana Bolt", base_multiplier=1.2,
                  stamina_cost=12, cooldown=0)

arcane_barrage = Move(name="Arcane Barrage", base_multiplier=2.5,
                       stamina_cost=30, cooldown=3, min_mastery_required=30,
                       status_effect=StatusEffect(StatusEffect.BURN, duration=2, magnitude=5),
                       status_chance=0.35)

spell_steal = Move(name="Spell Steal", base_multiplier=1.0,
                    stamina_cost=25, cooldown=4, min_mastery_required=50,
                    status_effect=StatusEffect(StatusEffect.ATK_DOWN, duration=3, magnitude=6),
                    status_chance=0.5)

mana_surge = Move(name="Mana Surge", base_multiplier=0.0,
                   stamina_cost=0, cooldown=5, stamina_restore=40)

arcane_weaver = Power(name="Arcane Weaver",
                       moves=[mana_bolt, arcane_barrage, spell_steal, mana_surge],
                       weight=2.5)

# --- Venom Stalker ---
venom_sting = Move(name="Venom Sting", base_multiplier=1.0,
                    stamina_cost=10, cooldown=0,
                    status_effect=StatusEffect(StatusEffect.POISON, duration=4, magnitude=4),
                    status_chance=0.3)

toxic_flurry = Move(name="Toxic Flurry", base_multiplier=2.3,
                     stamina_cost=28, cooldown=2, min_mastery_required=25,
                     status_effect=StatusEffect(StatusEffect.POISON, duration=5, magnitude=6),
                     status_chance=0.5)

plague_cloud = Move(name="Plague Cloud", base_multiplier=2.8,
                     stamina_cost=45, cooldown=5, min_mastery_required=70,
                     status_effect=StatusEffect(StatusEffect.POISON, duration=6, magnitude=8),
                     status_chance=0.6)

antidote = Move(name="Antidote", base_multiplier=0.0,
                 stamina_cost=15, cooldown=4,
                 status_effect=StatusEffect(StatusEffect.POISON, duration=0, magnitude=0),
                 status_chance=1.0)

venom_stalker = Power(name="Venom Stalker",
                       moves=[venom_sting, toxic_flurry, plague_cloud, antidote],
                       weight=1.8)

# --- Holy Avenger ---
smite = Move(name="Smite", base_multiplier=1.4,
              stamina_cost=18, cooldown=1,
              status_effect=StatusEffect(StatusEffect.BURN, duration=2, magnitude=3),
              status_chance=0.25)

divine_judgment = Move(name="Divine Judgment", base_multiplier=2.6,
                        stamina_cost=35, cooldown=4, min_mastery_required=30,
                        status_effect=StatusEffect(StatusEffect.VULNERABLE, duration=3, magnitude=0.25),
                        status_chance=0.4)

wrath_of_heavens = Move(name="Wrath of Heavens", base_multiplier=4.0,
                         stamina_cost=55, cooldown=7, min_mastery_required=80,
                         status_effect=StatusEffect(StatusEffect.BURN, duration=4, magnitude=8),
                         status_chance=0.5)

divine_grace = Move(name="Divine Grace", base_multiplier=0.0,
                     stamina_cost=0, cooldown=6, stamina_restore=25,
                     status_effect=StatusEffect(StatusEffect.GUARANTEED_DODGE, duration=1, magnitude=0),
                     status_chance=1.0)

holy_avenger = Power(name="Holy Avenger",
                      moves=[smite, divine_judgment, wrath_of_heavens, divine_grace],
                      weight=1.2)

# --- Void Reaper (Boss Drop) ---
void_slash = Move(name="Void Slash", base_multiplier=4.0, stamina_cost=35, cooldown=2)

void_collapse = Move(name="Void Collapse", base_multiplier=6.5,
                      stamina_cost=60, cooldown=6, min_mastery_required=50,
                      status_effect=StatusEffect(StatusEffect.ATK_DOWN, duration=4, magnitude=15),
                      status_chance=0.5)

void_reaper = Power(name="Void Reaper", moves=[void_slash, void_collapse], weight=1.0)

# --- Frost Monarch Power (Boss Drop) ---
glacial_heart = Move(name="Glacial Heart", base_multiplier=0.0,
                      stamina_cost=20, cooldown=4,
                      status_effect=StatusEffect(StatusEffect.FREEZE, duration=2, magnitude=0),
                      status_chance=1.0)

permafrost = Move(name="Permafrost", base_multiplier=2.5,
                   stamina_cost=30, cooldown=3, min_mastery_required=30,
                   status_effect=StatusEffect(StatusEffect.FREEZE, duration=3, magnitude=0),
                   status_chance=0.5)

eternal_winter = Move(name="Eternal Winter", base_multiplier=4.5,
                       stamina_cost=55, cooldown=6, min_mastery_required=75,
                       status_effect=StatusEffect(StatusEffect.ATK_DOWN, duration=5, magnitude=10),
                       status_chance=0.6)

frost_monarch_power = Power(name="Frost Monarch",
                             moves=[glacial_heart, permafrost, eternal_winter],
                             weight=1.0)

# --- Void Sovereign Power (Boss Drop) ---
void_touch = Move(name="Void Touch", base_multiplier=2.0,
                   stamina_cost=25, cooldown=2,
                   status_effect=StatusEffect(StatusEffect.VULNERABLE, duration=3, magnitude=0.4),
                   status_chance=0.4)

entropy_wave = Move(name="Entropy Wave", base_multiplier=3.5,
                     stamina_cost=45, cooldown=5, min_mastery_required=40,
                     status_effect=StatusEffect(StatusEffect.ATK_DOWN, duration=4, magnitude=12),
                     status_chance=0.5)

reality_rend = Move(name="Reality Rend", base_multiplier=5.5,
                     stamina_cost=65, cooldown=7, min_mastery_required=85,
                     status_effect=StatusEffect(StatusEffect.VULNERABLE, duration=5, magnitude=0.5),
                     status_chance=0.6)

void_sovereign_power = Power(name="Void Sovereign",
                              moves=[void_touch, entropy_wave, reality_rend],
                              weight=1.0)

# All obtainable powers for spinning
ALL_POWERS = [
    flaming_sword,
    frost_fang,
    storm_fist,
    shadow_dance,
    earth_warden,
    arcane_weaver,
    venom_stalker,
    holy_avenger,
]

# Enemy moves
enemy_basic_strike = Move(name="Basic Strike", base_multiplier=1.0, stamina_cost=0, cooldown=0)

enemy_heavy_slam = Move(name="Heavy Slam", base_multiplier=1.8, stamina_cost=0, cooldown=2)

enemy_venom_bite = Move(name="Venom Bite", base_multiplier=1.2, stamina_cost=0, cooldown=1,
                         status_effect=StatusEffect(StatusEffect.BURN, duration=2, magnitude=3),
                         status_chance=0.35)

ENEMY_MOVES = [enemy_basic_strike, enemy_heavy_slam, enemy_venom_bite]