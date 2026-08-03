import random
import os
import json
from copy import copy
from powers import ALL_POWERS, StatusEffect
from armor import ARMOR_POOL


def roll(chance):
    return random.random() < chance


def weighted_random_choice(pool):
    weights = [item.weight for item in pool]
    return random.choices(pool, weights, k=1)[0]


STARTING_HP = 100
STARTING_ATK = 10
STARTING_STAMINA = 100
LEVEL_GROWTH_RATE = 1.03


def stats_for_level(level):
    base_hp = STARTING_HP * (LEVEL_GROWTH_RATE ** level)
    base_atk = STARTING_ATK * (LEVEL_GROWTH_RATE ** level)
    return base_hp, base_atk


XP_BASE = 50
XP_EXPONENT = 1.6


def xp_required_for_level(level):
    return XP_BASE * (level ** XP_EXPONENT)


def grant_xp(player, amount):
    player.xp += amount
    while player.xp >= player.xp_to_next:
        level_up(player)


def level_up(player):
    player.level += 1
    player.base_hp, player.base_atk = stats_for_level(player.level)
    player.xp_to_next = xp_required_for_level(player.level + 1)
    recompute_stats(player)


def recompute_stats(player):
    from entities import Player

    stat_totals = {
        "HP": player.base_hp,
        "ATK": player.base_atk,
        "CRIT": Player.BASE_CRIT_CHANCE,
        "DODGE": Player.BASE_DODGE_CHANCE,
        "PARRY": Player.BASE_PARRY_CHANCE,
        "COUNTER": Player.BASE_COUNTER_CHANCE,
        "COUNTER_PARRY": Player.BASE_COUNTER_PARRY_CHANCE,
    }

    for armor in player.equipped_armor.values():
        if armor is None:
            continue
        for stat_name in armor.stats:
            stat_totals[stat_name] += armor.value

    player.max_hp = stat_totals["HP"]
    player.atk = stat_totals["ATK"]
    player.crit_chance = stat_totals["CRIT"]
    player.dodge_chance = stat_totals["DODGE"]
    player.parry_chance = stat_totals["PARRY"]
    player.counter_chance = stat_totals["COUNTER"]
    player.counter_parry_chance = stat_totals["COUNTER_PARRY"]

    player.hp = min(player.hp, player.max_hp)


MASTERY_PER_HIT = 1


def on_player_hit_lands(player, power_name):
    player.powers_mastery[power_name] += MASTERY_PER_HIT


MASTERY_DAMAGE_PER_LEVEL = 0.005
CRIT_MULTIPLIER = 1.5


def spin_power(player, cost):
    if player.currency < cost:
        return None
    player.currency -= cost
    rolled = weighted_random_choice(ALL_POWERS)
    return rolled


def switch_to_power(player, new_power):
    if new_power.name not in player.powers_mastery:
        player.powers_mastery[new_power.name] = 0
    player.equipped_power_name = new_power.name


def resolve_outgoing_attack(player, power, move, enemy):
    if move.current_cooldown > 0 or player.stamina < move.stamina_cost:
        return None

    mastery_level = player.powers_mastery[power.name]
    mastery_multiplier = 1.0 + (mastery_level * MASTERY_DAMAGE_PER_LEVEL)

    damage = player.atk * move.base_multiplier * mastery_multiplier

    # Check if enemy is VULNERABLE
    for effect in enemy.active_effects:
        if effect.kind == StatusEffect.VULNERABLE:
            damage *= (1.0 + effect.magnitude)
            break

    if roll(player.crit_chance):
        damage *= CRIT_MULTIPLIER

    enemy.hp -= damage
    player.stamina -= move.stamina_cost
    move.current_cooldown = move.cooldown

    if move.stamina_restore > 0:
        player.stamina = min(player.max_stamina, player.stamina + move.stamina_restore)

    if move.status_effect and roll(move.status_chance):
        enemy.active_effects.append(copy(move.status_effect))

    on_player_hit_lands(player, power.name)
    return damage


COUNTER_DAMAGE_MULTIPLIER = 1.0
STAMINA_REGEN_PER_TURN = 5


def consume_effect(entity, kind):
    for effect in entity.active_effects:
        if effect.kind == kind:
            entity.active_effects.remove(effect)
            return True
    return False


def apply_effect(entity, effect):
    if effect.kind == StatusEffect.BURN:
        entity.hp -= effect.magnitude
    elif effect.kind == StatusEffect.STAMINA_DRAIN:
        if hasattr(entity, "stamina"):
            entity.stamina = max(0, entity.stamina - effect.magnitude)
    elif effect.kind == StatusEffect.ATK_DOWN:
        if not getattr(effect, "applied", False):
            entity.atk = max(0, entity.atk - effect.magnitude)
            effect.applied = True
    elif effect.kind == StatusEffect.POISON:
        entity.hp -= effect.magnitude
    elif effect.kind == StatusEffect.BLEED:
        entity.hp -= effect.magnitude
    elif effect.kind == StatusEffect.VULNERABLE:
        # VULNERABLE is handled in resolve_incoming_attack and resolve_outgoing_attack
        # by checking for this effect and modifying damage
        pass


def tick_status_effects(entity):
    for effect in list(entity.active_effects):
        apply_effect(entity, effect)
        effect.duration -= 1
        if effect.duration <= 0:
            if effect.kind == StatusEffect.ATK_DOWN and getattr(effect, "applied", False):
                entity.atk += effect.magnitude
            entity.active_effects.remove(effect)


def resolve_incoming_attack(player, enemy):
    if enemy.move.current_cooldown <= 0:
        enemy_damage = enemy.atk * enemy.move.base_multiplier
        enemy.move.current_cooldown = enemy.move.cooldown
    else:
        enemy_damage = enemy.atk

    # Check if player is VULNERABLE
    for effect in player.active_effects:
        if effect.kind == StatusEffect.VULNERABLE:
            enemy_damage *= (1.0 + effect.magnitude)
            break

    if consume_effect(player, StatusEffect.GUARANTEED_DODGE):
        return "dodge"

    if roll(player.counter_parry_chance):
        enemy.hp -= player.atk * COUNTER_DAMAGE_MULTIPLIER
        return "counter_parry"

    if roll(player.dodge_chance):
        return "dodge"

    if roll(player.parry_chance):
        return "parry"

    if roll(player.counter_chance):
        player.hp -= enemy_damage
        enemy.hp -= player.atk * COUNTER_DAMAGE_MULTIPLIER
        return "counter"

    player.hp -= enemy_damage
    return "hit"


def battle_tick(player, power, move, enemy):
    """
    move may be None to represent the player deliberately waiting/resting
    instead of attacking. This exists specifically so the player always has
    *some* legal action: stamina regen and cooldown decay below happen
    unconditionally, so calling this function with move=None is what lets a player
    recover from a state where every move is simultaneously too expensive
    or on cooldown. Without a way to call this function with no move ready,
    that state is permanent -- nothing else in the game advances stamina or
    cooldowns.
    """
    player_frozen = consume_effect(player, StatusEffect.FREEZE)
    enemy_frozen = consume_effect(enemy, StatusEffect.FREEZE)

    damage_dealt = None
    if move is not None and not player_frozen:
        damage_dealt = resolve_outgoing_attack(player, power, move, enemy)

    if enemy.hp <= 0:
        enemy.defeated = True

    incoming_result = None
    if not enemy.defeated and not enemy_frozen:
        incoming_result = resolve_incoming_attack(player, enemy)

    tick_status_effects(player)
    tick_status_effects(enemy)

    player.stamina = min(player.max_stamina, player.stamina + STAMINA_REGEN_PER_TURN)
    for m in power.moves:
        m.current_cooldown = max(0, m.current_cooldown - 1)
    enemy.move.current_cooldown = max(0, enemy.move.current_cooldown - 1)

    if player.hp < 0:
        player.hp = 0

    return {
        "damage_dealt": damage_dealt,
        "incoming_result": incoming_result,
        "enemy_defeated": enemy.defeated,
        "player_defeated": player.hp <= 0,
    }


def roll_armor(player, cost):
    if player.currency < cost:
        return None
    player.currency -= cost
    return weighted_random_choice(ARMOR_POOL)


def equip_armor(player, armor):
    player.equipped_armor[armor.slot] = armor
    recompute_stats(player)


def unequip_armor(player, slot):
    player.equipped_armor[slot] = None
    recompute_stats(player)


BRACKETS = [(0, 50), (50, 100), (100, 200), (200, 500), (500, 700), (700, 1000)]

QUEST_SIZE_FOR_BRACKET = {
    (0, 50): 10,
    (50, 100): 15,
    (100, 200): 20,
    (200, 500): 30,
    (500, 700): 40,
    (700, 1000): 50,
}

# How much harder a bracket's enemies are relative to the player's *current*
# level, instead of an absolute tier baked into the bracket. Without this,
# bracket (0, 50) generates tier-50 enemies (which, at the old 1.35^tier
# growth rate, is tens of millions of HP) regardless of whether the player
# just started or is level 400 -- the bracket number and the tier number were
# the same thing, which made quests unplayable the moment they were taken.
BRACKET_TIER_OFFSET = {
    (0, 50): 0,
    (50, 100): 8,
    (100, 200): 16,
    (200, 500): 28,
    (500, 700): 45,
    (700, 1000): 65,
}

# Was 4.0. At that value, once enemies could actually be killed, the
# completion bonus alone could out-level the player past the quest's own
# intended difficulty within a couple of clears. 1.5 keeps quests worth
# doing without the reward snowballing ahead of the challenge curve.
QUEST_BONUS_MULTIPLIER = 1.5
KILL_XP_MULTIPLIER = 0.3
KILL_CURRENCY_MULTIPLIER = 0.5

# Enemy stat growth rate per tier. Was 1.35 (hp) / 1.30 (atk) -- compounding
# at 30-35% per tier against a player who only compounds at 3% per level
# (LEVEL_GROWTH_RATE) meant enemies pulled permanently out of reach by
# roughly tier 20. These stay close to the player's own growth rate plus a
# margin, so difficulty rises but doesn't detach from what the player can
# realistically keep up with.
ENEMY_HP_GROWTH_RATE = 1.08
ENEMY_ATK_GROWTH_RATE = 1.05


def tier_for_bracket(bracket, player_level=1):
    return player_level + BRACKET_TIER_OFFSET.get(bracket, 0)


def avg_kill_reward_for_bracket(bracket, player_level=1):
    tier = tier_for_bracket(bracket, player_level)
    hp_min = int(20 * (ENEMY_HP_GROWTH_RATE ** tier))
    return hp_min * KILL_XP_MULTIPLIER, hp_min * KILL_CURRENCY_MULTIPLIER


def generate_quest(bracket, player_level=1):
    from entities import Quest

    enemies_required = QUEST_SIZE_FOR_BRACKET[bracket]
    per_kill_xp, per_kill_currency = avg_kill_reward_for_bracket(bracket, player_level)
    return Quest(
        level_bracket=bracket,
        enemies_required=enemies_required,
        reward_xp=int(per_kill_xp * enemies_required * QUEST_BONUS_MULTIPLIER),
        reward_currency=int(per_kill_currency * enemies_required * QUEST_BONUS_MULTIPLIER),
    )


def create_random_enemy(tier, enemy_move_pool):
    from entities import Enemy

    hp_min = int(20 * (ENEMY_HP_GROWTH_RATE ** tier))
    hp_max = int(hp_min * 1.2)
    atk_min = int(5 * (ENEMY_ATK_GROWTH_RATE ** tier))
    atk_max = int(atk_min * 1.2)
    return Enemy(max_hp=random.randint(hp_min, hp_max),
                 atk=random.randint(atk_min, atk_max),
                 moves=enemy_move_pool)


def grant_kill_reward(player, enemy):
    grant_xp(player, int(enemy.max_hp * KILL_XP_MULTIPLIER))
    player.currency += int(enemy.max_hp * KILL_CURRENCY_MULTIPLIER)


def on_enemy_defeat(player, enemy):
    grant_kill_reward(player, enemy)
    if player.active_quest:
        player.active_quest.enemies_defeated += 1
        if player.active_quest.enemies_defeated >= player.active_quest.enemies_required:
            grant_xp(player, player.active_quest.reward_xp)
            player.currency += player.active_quest.reward_currency
            player.active_quest = generate_quest(player.active_quest.level_bracket, player.level)


def next_boss(player):
    from entities import BOSSES

    if len(player.defeated_bosses) >= len(BOSSES):
        return None
    return BOSSES[len(player.defeated_bosses)]


def on_boss_defeat(player, boss):
    player.defeated_bosses.append(boss.name)
    grant_xp(player, boss.reward_xp)
    player.currency += boss.reward_currency
    dropped_armor = weighted_random_choice(boss.armor_drop_pool) if boss.armor_drop_pool else None
    return dropped_armor, boss.power_drop


SAVE_PATH = "game_state.json"


def save_game(player, path=SAVE_PATH):
    data = {
        "level": player.level,
        "xp": player.xp,
        "currency": player.currency,
        "base_hp": player.base_hp,
        "base_atk": player.base_atk,
        "hp": player.hp,
        "stamina": player.stamina,
        "equipped_power_name": player.equipped_power_name,
        "powers_mastery": player.powers_mastery,
        "equipped_armor": {
            slot: (armor.name if armor else None)
            for slot, armor in player.equipped_armor.items()
        },
        "active_quest": None,
        "defeated_bosses": player.defeated_bosses,
    }

    if player.active_quest:
        q = player.active_quest
        data["active_quest"] = {
            "level_bracket": list(q.level_bracket),
            "enemies_required": q.enemies_required,
            "enemies_defeated": q.enemies_defeated,
            "reward_xp": q.reward_xp,
            "reward_currency": q.reward_currency,
        }

    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def load_game(path=SAVE_PATH):
    from entities import Player, Quest

    player = Player()

    if not os.path.exists(path):
        recompute_stats(player)
        return player

    with open(path) as f:
        data = json.load(f)

    player.level = data["level"]
    player.xp = data["xp"]
    player.xp_to_next = xp_required_for_level(player.level + 1)
    player.currency = data["currency"]
    player.base_hp = data["base_hp"]
    player.base_atk = data["base_atk"]
    player.stamina = data["stamina"]
    player.equipped_power_name = data["equipped_power_name"]
    player.powers_mastery = data["powers_mastery"]

    armor_by_name = {a.name: a for a in ARMOR_POOL}
    for slot, name in data["equipped_armor"].items():
        player.equipped_armor[slot] = armor_by_name.get(name)

    if data["active_quest"]:
        q = data["active_quest"]
        player.active_quest = Quest(
            level_bracket=tuple(q["level_bracket"]),
            enemies_required=q["enemies_required"],
            reward_xp=q["reward_xp"],
            reward_currency=q["reward_currency"],
        )
        player.active_quest.enemies_defeated = q["enemies_defeated"]

    player.defeated_bosses = data["defeated_bosses"]

    recompute_stats(player)
    player.hp = min(data["hp"], player.max_hp)
    player.stamina = min(player.stamina, player.max_stamina)
    return player