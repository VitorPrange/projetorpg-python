import random

from game_logic import STARTING_HP, STARTING_ATK, STARTING_STAMINA, xp_required_for_level
from powers import ENEMY_MOVES, void_reaper, frost_monarch_power, void_sovereign_power
from armor import Armor


class Enemy:
    def __init__(self, max_hp, atk, moves):
        self.max_hp = max_hp
        self.hp = max_hp
        self.atk = atk
        self.defeated = False
        self.active_effects = []

        self.move = random.choice(moves)


class Boss(Enemy):
    def __init__(self, name, order_index, max_hp, atk, moves, reward_xp,
                 reward_currency, armor_drop_pool, power_drop=None):
        super().__init__(max_hp, atk, moves)
        self.name = name
        self.order_index = order_index
        self.reward_xp = reward_xp
        self.reward_currency = reward_currency
        self.armor_drop_pool = armor_drop_pool
        self.power_drop = power_drop


class Quest:
    def __init__(self, level_bracket, enemies_required, reward_xp, reward_currency):
        self.level_bracket = level_bracket
        self.enemies_required = enemies_required
        self.reward_xp = reward_xp
        self.reward_currency = reward_currency

        self.enemies_defeated = 0


class Player:
    BASE_CRIT_CHANCE = 0.05
    BASE_DODGE_CHANCE = 0.05
    BASE_PARRY_CHANCE = 0.05
    BASE_COUNTER_CHANCE = 0.03
    BASE_COUNTER_PARRY_CHANCE = 0.01

    def __init__(self):
        self.level = 1
        self.xp = 0
        self.xp_to_next = xp_required_for_level(2)
        self.currency = 0

        self.base_hp = STARTING_HP
        self.base_atk = STARTING_ATK
        self.hp = self.base_hp
        self.max_hp = self.base_hp
        self.atk = self.base_atk
        self.stamina = STARTING_STAMINA
        self.max_stamina = STARTING_STAMINA

        self.crit_chance = Player.BASE_CRIT_CHANCE
        self.dodge_chance = Player.BASE_DODGE_CHANCE
        self.parry_chance = Player.BASE_PARRY_CHANCE
        self.counter_chance = Player.BASE_COUNTER_CHANCE
        self.counter_parry_chance = Player.BASE_COUNTER_PARRY_CHANCE

        self.equipped_power_name = "Flaming Sword"
        self.powers_mastery = {"Flaming Sword": 0}
        self.equipped_armor = {"Head": None, "Chest": None, "Hands": None,
                                "Legs": None, "Feet": None}

        self.active_quest = None
        self.defeated_bosses = []
        self.active_effects = []


EMBER_TYRANT_DROPS = [
    Armor(name="Emberplate Helm", slot="Head", stats=["HP", "ATK"], value=200, rarity="Legendary"),
    Armor(name="Cinder Grips", slot="Hands", stats=["ATK", "CRIT"], value=150, rarity="Epic"),
]

FROST_MONARCH_DROPS = [
    Armor(name="Frostbound Crown", slot="Head", stats=["HP", "DODGE", "PARRY"], value=350, rarity="Legendary"),
    Armor(name="Glacier Plate", slot="Chest", stats=["HP", "ATK"], value=280, rarity="Epic"),
]

VOID_SOVEREIGN_DROPS = [
    Armor(name="Void Heart Plate", slot="Chest",
          stats=["HP", "ATK", "CRIT", "DODGE", "PARRY", "COUNTER", "COUNTER_PARRY"],
          value=500, rarity="Legendary"),
    Armor(name="Starless Greaves", slot="Legs", stats=["ATK", "DODGE", "COUNTER"], value=400, rarity="Epic"),
]

# New boss drop pools with more variety
SHADOW_WALKER_DROPS = [
    Armor(name="Shadow Walker's Mask", slot="Head", stats=["CRIT", "DODGE", "COUNTER_PARRY"], value=400, rarity="Legendary"),
    Armor(name="Umbral Vestments", slot="Chest", stats=["HP", "CRIT", "DODGE"], value=350, rarity="Epic"),
    Armor(name="Nightstalker Gloves", slot="Hands", stats=["ATK", "CRIT", "COUNTER"], value=300, rarity="Epic"),
]

STORM_LORD_DROPS = [
    Armor(name="Tempest Crown", slot="Head", stats=["HP", "ATK", "CRIT", "DODGE"], value=450, rarity="Legendary"),
    Armor(name="Thunderheart Plate", slot="Chest", stats=["HP", "ATK", "PARRY", "COUNTER"], value=400, rarity="Epic"),
    Armor(name="Lightning Striders", slot="Legs", stats=["DODGE", "PARRY", "COUNTER_PARRY"], value=350, rarity="Epic"),
]

EARTH_TITAN_DROPS = [
    Armor(name="Titan's Helm", slot="Head", stats=["HP", "PARRY", "COUNTER"], value=420, rarity="Legendary"),
    Armor(name="Bedrock Breastplate", slot="Chest", stats=["HP", "ATK", "PARRY", "COUNTER"], value=380, rarity="Epic"),
    Armor(name="Seismic Stompers", slot="Feet", stats=["HP", "PARRY", "COUNTER_PARRY"], value=340, rarity="Epic"),
]

ember_tyrant = Boss(name="Ember Tyrant", order_index=0, max_hp=50000, atk=900,
                     moves=ENEMY_MOVES, reward_xp=25000, reward_currency=15000,
                     armor_drop_pool=EMBER_TYRANT_DROPS, power_drop=void_reaper)

frost_monarch = Boss(name="Frost Monarch", order_index=1, max_hp=120000, atk=2000,
                      moves=ENEMY_MOVES, reward_xp=60000, reward_currency=40000,
                      armor_drop_pool=FROST_MONARCH_DROPS, power_drop=frost_monarch_power)

void_sovereign = Boss(name="Void Sovereign", order_index=2, max_hp=300000, atk=5000,
                       moves=ENEMY_MOVES, reward_xp=150000, reward_currency=100000,
                       armor_drop_pool=VOID_SOVEREIGN_DROPS, power_drop=void_sovereign_power)

# New bosses
shadow_walker = Boss(name="Shadow Walker", order_index=3, max_hp=750000, atk=12000,
                      moves=ENEMY_MOVES, reward_xp=300000, reward_currency=200000,
                      armor_drop_pool=SHADOW_WALKER_DROPS, power_drop=None)

storm_lord = Boss(name="Storm Lord", order_index=4, max_hp=1500000, atk=25000,
                   moves=ENEMY_MOVES, reward_xp=600000, reward_currency=400000,
                   armor_drop_pool=STORM_LORD_DROPS, power_drop=None)

earth_titan = Boss(name="Earth Titan", order_index=5, max_hp=3000000, atk=50000,
                    moves=ENEMY_MOVES, reward_xp=1200000, reward_currency=800000,
                    armor_drop_pool=EARTH_TITAN_DROPS, power_drop=None)

BOSSES = [ember_tyrant, frost_monarch, void_sovereign, shadow_walker, storm_lord, earth_titan]