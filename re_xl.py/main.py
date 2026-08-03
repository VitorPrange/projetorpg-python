import pygame
import pygame_gui

import game_logic
from entities import Boss, BOSSES
from powers import ALL_POWERS

pygame.init()
pygame.display.set_caption("Ascension")

WIDTH, HEIGHT = 1000, 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
manager = pygame_gui.UIManager((WIDTH, HEIGHT))

AUTOSAVE_MS = 5000
AUTOSAVE_EVENT = pygame.event.custom_type()
pygame.time.set_timer(AUTOSAVE_EVENT, AUTOSAVE_MS)

TELA_ATUAL = "battle"
SPIN_COST = 200
ARMOR_ROLL_COST = 150
SLOTS = ["Head", "Chest", "Hands", "Legs", "Feet"]
MOVE_SLOTS = 4

player = game_logic.load_game()


def find_power(name):
    for p in ALL_POWERS:
        if p.name == name:
            return p
    for boss in BOSSES:
        if boss.power_drop and boss.power_drop.name == name:
            return boss.power_drop
    return None


current_power = find_power(player.equipped_power_name)
current_enemy = None
spin_result = None
armor_result = None
boss_power_drop = None
current_unlocked_moves = []
battle_log_lines = []


def format_num(x):
    if isinstance(x, float):
        return f"{x:,.1f}"
    return f"{x:,}"


# =============================================================================
# UI -- direct element creation
# =============================================================================

button_tab_battle = pygame_gui.elements.UIButton(pygame.Rect(15, 10, 100, 30), "Battle", manager=manager)
button_tab_character = pygame_gui.elements.UIButton(pygame.Rect(125, 10, 110, 30), "Character", manager=manager)
button_tab_armor = pygame_gui.elements.UIButton(pygame.Rect(245, 10, 100, 30), "Armor", manager=manager)
button_tab_quests = pygame_gui.elements.UIButton(pygame.Rect(355, 10, 100, 30), "Quests", manager=manager)
button_tab_boss = pygame_gui.elements.UIButton(pygame.Rect(465, 10, 100, 30), "Boss", manager=manager)

# =========================== BATTLE SCREEN ===========================
panel_battle = pygame_gui.elements.UIPanel(pygame.Rect(0, 50, WIDTH, HEIGHT - 50), manager=manager)

frame_player_combat = pygame_gui.elements.UIPanel(pygame.Rect(20, 20, 300, 200), manager=manager, container=panel_battle)
label_player_hp = pygame_gui.elements.UILabel(pygame.Rect(10, 10, 280, 25), "", manager=manager, container=frame_player_combat)
label_player_stamina = pygame_gui.elements.UILabel(pygame.Rect(10, 40, 280, 25), "", manager=manager, container=frame_player_combat)
label_player_atk = pygame_gui.elements.UILabel(pygame.Rect(10, 70, 280, 25), "", manager=manager, container=frame_player_combat)
label_player_currency = pygame_gui.elements.UILabel(pygame.Rect(10, 100, 280, 25), "", manager=manager, container=frame_player_combat)
label_player_defenses = pygame_gui.elements.UILabel(pygame.Rect(10, 130, 280, 45), "", manager=manager, container=frame_player_combat)

frame_enemy_combat = pygame_gui.elements.UIPanel(pygame.Rect(WIDTH - 320, 20, 300, 200), manager=manager, container=panel_battle)
label_enemy_name = pygame_gui.elements.UILabel(pygame.Rect(10, 10, 280, 25), "", manager=manager, container=frame_enemy_combat)
label_enemy_hp = pygame_gui.elements.UILabel(pygame.Rect(10, 40, 280, 25), "", manager=manager, container=frame_enemy_combat)
label_enemy_atk = pygame_gui.elements.UILabel(pygame.Rect(10, 70, 280, 25), "", manager=manager, container=frame_enemy_combat)
button_new_enemy = pygame_gui.elements.UIButton(pygame.Rect(10, 110, 280, 35), "New Enemy", manager=manager, container=frame_enemy_combat)

frame_moves = pygame_gui.elements.UIPanel(pygame.Rect(20, 240, 620, 220), manager=manager, container=panel_battle)
label_moves_title = pygame_gui.elements.UILabel(pygame.Rect(10, 5, 600, 25), "Moves", manager=manager, container=frame_moves)

move_buttons = []
for i in range(MOVE_SLOTS):
    b = pygame_gui.elements.UIButton(pygame.Rect(10, 35 + i * 44, 600, 38), "", manager=manager, container=frame_moves)
    move_buttons.append(b)

# Always-available action: regenerates stamina and ticks every move's
# cooldown down without attacking. This exists so the player can never be
# permanently stuck -- some power kits have no cheap/off-cooldown move to
# fall back on, and stamina/cooldowns otherwise only advance as a side
# effect of successfully submitting an attack. Never disabled for
# stamina/cooldown reasons, only when there's no enemy to act against.
button_wait = pygame_gui.elements.UIButton(pygame.Rect(20, 470, 620, 35),
                                            "Wait (recover stamina, advance cooldowns)",
                                            manager=manager, container=panel_battle)

textbox_battle_log = pygame_gui.elements.UITextBox("", pygame.Rect(WIDTH - 320, 240, 300, 300), manager=manager, container=panel_battle)

# =========================== CHARACTER SCREEN ===========================
panel_character = pygame_gui.elements.UIPanel(pygame.Rect(0, 50, WIDTH, HEIGHT - 50), manager=manager)
panel_character.hide()

frame_char_stats = pygame_gui.elements.UIPanel(pygame.Rect(20, 20, 300, 280), manager=manager, container=panel_character)
label_level = pygame_gui.elements.UILabel(pygame.Rect(10, 10, 280, 25), "", manager=manager, container=frame_char_stats)
label_xp = pygame_gui.elements.UILabel(pygame.Rect(10, 40, 280, 25), "", manager=manager, container=frame_char_stats)
label_currency = pygame_gui.elements.UILabel(pygame.Rect(10, 70, 280, 25), "", manager=manager, container=frame_char_stats)
label_hp = pygame_gui.elements.UILabel(pygame.Rect(10, 100, 280, 25), "", manager=manager, container=frame_char_stats)
label_atk = pygame_gui.elements.UILabel(pygame.Rect(10, 130, 280, 25), "", manager=manager, container=frame_char_stats)
label_stamina = pygame_gui.elements.UILabel(pygame.Rect(10, 160, 280, 25), "", manager=manager, container=frame_char_stats)
label_crit = pygame_gui.elements.UILabel(pygame.Rect(10, 190, 135, 25), "", manager=manager, container=frame_char_stats)
label_dodge = pygame_gui.elements.UILabel(pygame.Rect(155, 190, 135, 25), "", manager=manager, container=frame_char_stats)
label_parry = pygame_gui.elements.UILabel(pygame.Rect(10, 215, 135, 25), "", manager=manager, container=frame_char_stats)
label_counter = pygame_gui.elements.UILabel(pygame.Rect(155, 215, 135, 25), "", manager=manager, container=frame_char_stats)
label_counter_parry = pygame_gui.elements.UILabel(pygame.Rect(10, 240, 280, 25), "", manager=manager, container=frame_char_stats)

frame_power = pygame_gui.elements.UIPanel(pygame.Rect(340, 20, 300, 280), manager=manager, container=panel_character)
label_equipped_power = pygame_gui.elements.UILabel(pygame.Rect(10, 10, 280, 25), "", manager=manager, container=frame_power)
label_mastery = pygame_gui.elements.UILabel(pygame.Rect(10, 40, 280, 25), "", manager=manager, container=frame_power)
textbox_unlocked_moves = pygame_gui.elements.UITextBox("", pygame.Rect(10, 75, 280, 195), manager=manager, container=frame_power)

frame_spin = pygame_gui.elements.UIPanel(pygame.Rect(660, 20, 300, 280), manager=manager, container=panel_character)
button_spin = pygame_gui.elements.UIButton(pygame.Rect(10, 10, 280, 35), f"Spin Power ({SPIN_COST})", manager=manager, container=frame_spin)
label_spin_result = pygame_gui.elements.UITextBox("", pygame.Rect(10, 55, 280, 100), manager=manager, container=frame_spin)
button_keep = pygame_gui.elements.UIButton(pygame.Rect(10, 165, 135, 35), "Keep Current", manager=manager, container=frame_spin)
button_switch = pygame_gui.elements.UIButton(pygame.Rect(155, 165, 135, 35), "Switch", manager=manager, container=frame_spin)
button_keep.hide()
button_switch.hide()

# Boss power drop prompt UI
label_boss_power_drop = pygame_gui.elements.UITextBox("", pygame.Rect(10, 50, 280, 50), manager=manager, container=frame_spin)
button_boss_keep = pygame_gui.elements.UIButton(pygame.Rect(10, 165, 135, 35), "Keep Current", manager=manager, container=frame_spin)
button_boss_switch = pygame_gui.elements.UIButton(pygame.Rect(155, 165, 135, 35), "Switch", manager=manager, container=frame_spin)
label_boss_power_drop.hide()
button_boss_keep.hide()
button_boss_switch.hide()

# =========================== ARMOR SCREEN ===========================
panel_armor = pygame_gui.elements.UIPanel(pygame.Rect(0, 50, WIDTH, HEIGHT - 50), manager=manager)
panel_armor.hide()

armor_slot_widgets = {}
unequip_button_slots = {}
for i, slot in enumerate(SLOTS):
    x = 20 + i * 190
    box = pygame_gui.elements.UIPanel(pygame.Rect(x, 20, 175, 160), manager=manager, container=panel_armor)
    label_slot_name = pygame_gui.elements.UILabel(pygame.Rect(10, 5, 155, 25), slot, manager=manager, container=box)
    textbox_slot_armor = pygame_gui.elements.UITextBox("", pygame.Rect(10, 30, 155, 90), manager=manager, container=box)
    button_unequip = pygame_gui.elements.UIButton(pygame.Rect(10, 122, 155, 30), "Unequip", manager=manager, container=box)
    armor_slot_widgets[slot] = textbox_slot_armor
    unequip_button_slots[button_unequip] = slot

frame_roll = pygame_gui.elements.UIPanel(pygame.Rect(20, 200, 620, 220), manager=manager, container=panel_armor)
button_roll_armor = pygame_gui.elements.UIButton(pygame.Rect(10, 10, 240, 35), f"Roll Armor ({ARMOR_ROLL_COST})", manager=manager, container=frame_roll)
label_roll_result = pygame_gui.elements.UITextBox("", pygame.Rect(10, 55, 600, 100), manager=manager, container=frame_roll)
button_equip_rolled = pygame_gui.elements.UIButton(pygame.Rect(10, 165, 240, 35), "Equip", manager=manager, container=frame_roll)
button_equip_rolled.hide()

# =========================== QUESTS SCREEN ===========================
panel_quests = pygame_gui.elements.UIPanel(pygame.Rect(0, 50, WIDTH, HEIGHT - 50), manager=manager)
panel_quests.hide()

frame_quest_board = pygame_gui.elements.UIPanel(pygame.Rect(20, 20, 620, 170), manager=manager, container=panel_quests)
label_quest_board_title = pygame_gui.elements.UILabel(pygame.Rect(10, 5, 600, 25), "Quest Board", manager=manager, container=frame_quest_board)

quest_bracket_buttons = {}
for i, bracket in enumerate(game_logic.BRACKETS):
    x = 10 + (i % 3) * 200
    y = 40 + (i // 3) * 55
    b = pygame_gui.elements.UIButton(pygame.Rect(x, y, 190, 45), f"{bracket[0]}-{bracket[1]}", manager=manager, container=frame_quest_board)
    quest_bracket_buttons[b] = bracket

frame_active_quest = pygame_gui.elements.UIPanel(pygame.Rect(20, 210, 620, 150), manager=manager, container=panel_quests)
label_quest_bracket = pygame_gui.elements.UILabel(pygame.Rect(10, 10, 600, 25), "", manager=manager, container=frame_active_quest)
label_quest_progress = pygame_gui.elements.UILabel(pygame.Rect(10, 40, 600, 25), "", manager=manager, container=frame_active_quest)
label_quest_reward = pygame_gui.elements.UILabel(pygame.Rect(10, 70, 600, 25), "", manager=manager, container=frame_active_quest)

# =========================== BOSS SCREEN ===========================
panel_boss = pygame_gui.elements.UIPanel(pygame.Rect(0, 50, WIDTH, HEIGHT - 50), manager=manager)
panel_boss.hide()

frame_boss = pygame_gui.elements.UIPanel(pygame.Rect(20, 20, 400, 200), manager=manager, container=panel_boss)
label_boss_name = pygame_gui.elements.UILabel(pygame.Rect(10, 10, 380, 25), "", manager=manager, container=frame_boss)
label_boss_stats = pygame_gui.elements.UILabel(pygame.Rect(10, 40, 380, 25), "", manager=manager, container=frame_boss)
label_boss_progress = pygame_gui.elements.UILabel(pygame.Rect(10, 70, 380, 25), "", manager=manager, container=frame_boss)
button_challenge_boss = pygame_gui.elements.UIButton(pygame.Rect(10, 110, 380, 35), "Challenge", manager=manager, container=frame_boss)

# =============================================================================
# UI FUNCTIONS
# =============================================================================
PANELS = {
    "battle": panel_battle,
    "character": panel_character,
    "armor": panel_armor,
    "quests": panel_quests,
    "boss": panel_boss,
}


def mostrar_tela(nome):
    global TELA_ATUAL
    TELA_ATUAL = nome
    for panel_name, panel in PANELS.items():
        if panel_name == nome:
            panel.show()
        else:
            panel.hide()


def append_log(text):
    global battle_log_lines
    battle_log_lines.append(text)
    battle_log_lines = battle_log_lines[-14:]
    textbox_battle_log.set_text("<br>".join(battle_log_lines))


def update_move_buttons():
    global current_unlocked_moves
    mastery = player.powers_mastery.get(current_power.name, 0)
    current_unlocked_moves = [m for m in current_power.moves if m.min_mastery_required <= mastery]

    for i, button in enumerate(move_buttons):
        if i < len(current_unlocked_moves):
            move = current_unlocked_moves[i]
            button.show()
            button.set_text(f"{move.name}  x{move.base_multiplier}  ({move.stamina_cost} stamina, cd {move.current_cooldown})")
            if current_enemy is None or move.current_cooldown > 0 or player.stamina < move.stamina_cost:
                button.disable()
            else:
                button.enable()
        else:
            button.hide()

    if current_enemy is None:
        button_wait.disable()
    else:
        button_wait.enable()


def update_battle_labels():
    label_player_hp.set_text(f"HP: {format_num(player.hp)}/{format_num(player.max_hp)}")
    label_player_stamina.set_text(f"Stamina: {format_num(player.stamina)}/{format_num(player.max_stamina)}")
    label_player_atk.set_text(f"ATK: {format_num(player.atk)}")
    label_player_currency.set_text(f"Currency: {format_num(player.currency)}")
    label_player_defenses.set_text(
        f"Crit {player.crit_chance:.0%}  Dodge {player.dodge_chance:.0%}  Parry {player.parry_chance:.0%}<br>"
        f"Counter {player.counter_chance:.0%}  Counter-Parry {player.counter_parry_chance:.0%}"
    )

    if current_enemy is None:
        label_enemy_name.set_text("No enemy")
        label_enemy_hp.set_text("")
        label_enemy_atk.set_text("")
    else:
        label_enemy_name.set_text(getattr(current_enemy, "name", "Enemy"))
        label_enemy_hp.set_text(f"HP: {format_num(max(0, current_enemy.hp))}/{format_num(current_enemy.max_hp)}")
        label_enemy_atk.set_text(f"ATK: {format_num(current_enemy.atk)}")

    update_move_buttons()


def spawn_enemy():
    global current_enemy
    from powers import ENEMY_MOVES

    if player.active_quest:
        tier = game_logic.tier_for_bracket(player.active_quest.level_bracket, player.level)
    else:
        tier = player.level

    current_enemy = game_logic.create_random_enemy(tier, ENEMY_MOVES)
    append_log("A new enemy appears.")
    update_battle_labels()


def handle_enemy_defeat():
    global current_enemy, boss_power_drop
    enemy = current_enemy

    if isinstance(enemy, Boss):
        dropped_armor, dropped_power = game_logic.on_boss_defeat(player, enemy)
        append_log(f"Defeated {enemy.name}! +{format_num(enemy.reward_xp)} xp, +{format_num(enemy.reward_currency)} currency.")
        if dropped_armor:
            append_log(f"Boss armor drop: {dropped_armor.name}")
        if dropped_power:
            append_log(f"Boss power drop: {dropped_power.name}")
            boss_power_drop = dropped_power
            label_boss_power_drop.set_text(f"Boss Power Dropped: {dropped_power.name}<br>{len(dropped_power.moves)} moves")
            label_boss_power_drop.show()
            button_boss_keep.show()
            button_boss_switch.show()
            # Hide spin UI if visible
            label_spin_result.hide()
            button_keep.hide()
            button_switch.hide()
    else:
        completed_before = player.active_quest.enemies_defeated if player.active_quest else None
        required_before = player.active_quest.enemies_required if player.active_quest else None
        game_logic.on_enemy_defeat(player, enemy)
        append_log("Enemy defeated!")
        if completed_before is not None and completed_before + 1 >= required_before:
            append_log("Quest completed! A new one has been generated.")

    current_enemy = None
    update_character_labels()
    update_armor_labels()
    update_quests_labels()
    update_boss_labels()


def on_move_button_pressed(index):
    global current_enemy
    if current_enemy is None or index >= len(current_unlocked_moves):
        return

    move = current_unlocked_moves[index]
    result = game_logic.battle_tick(player, current_power, move, current_enemy)

    if result["damage_dealt"] is not None:
        append_log(f"You use {move.name} for {format_num(result['damage_dealt'])} damage.")
    else:
        append_log(f"{move.name} is not ready.")

    if result["incoming_result"]:
        append_log(f"Enemy attack result: {result['incoming_result']}")

    if result["enemy_defeated"]:
        handle_enemy_defeat()
        player.hp = player.max_hp
        player.stamina = player.max_stamina
    elif result["player_defeated"]:
        append_log("You were defeated! Recovering at full health.")
        player.hp = player.max_hp
        player.stamina = player.max_stamina
        current_enemy = None

    update_battle_labels()


def on_wait_pressed():
    global current_enemy
    if current_enemy is None:
        return

    result = game_logic.battle_tick(player, current_power, None, current_enemy)
    append_log("You wait, catching your breath.")

    if result["incoming_result"]:
        append_log(f"Enemy attack result: {result['incoming_result']}")

    if result["enemy_defeated"]:
        handle_enemy_defeat()
    elif result["player_defeated"]:
        append_log("You were defeated! Recovering at full health.")
        player.hp = player.max_hp
        current_enemy = None

    update_battle_labels()


def update_character_labels():
    label_level.set_text(f"Level {player.level}")
    label_xp.set_text(f"XP: {format_num(player.xp)}/{format_num(player.xp_to_next)}")
    label_currency.set_text(f"Currency: {format_num(player.currency)}")
    label_hp.set_text(f"HP: {format_num(player.hp)}/{format_num(player.max_hp)}")
    label_atk.set_text(f"ATK: {format_num(player.atk)}")
    label_stamina.set_text(f"Stamina: {format_num(player.stamina)}/{format_num(player.max_stamina)}")
    label_crit.set_text(f"Crit: {player.crit_chance:.1%}")
    label_dodge.set_text(f"Dodge: {player.dodge_chance:.1%}")
    label_parry.set_text(f"Parry: {player.parry_chance:.1%}")
    label_counter.set_text(f"Counter: {player.counter_chance:.1%}")
    label_counter_parry.set_text(f"Counter-Parry: {player.counter_parry_chance:.1%}")

    label_equipped_power.set_text(f"Equipped: {current_power.name}")
    mastery = player.powers_mastery.get(current_power.name, 0)
    label_mastery.set_text(f"Mastery: {mastery}")

    lines = []
    for move in current_power.moves:
        if mastery >= move.min_mastery_required:
            lines.append(f"{move.name} - Unlocked")
        else:
            lines.append(f"{move.name} - Locked (needs {move.min_mastery_required})")
    textbox_unlocked_moves.set_text("<br>".join(lines))


def on_spin_pressed():
    global spin_result
    rolled = game_logic.spin_power(player, SPIN_COST)
    if rolled is None:
        label_spin_result.set_text("Not enough currency.")
        append_log(f"Spin failed: Not enough currency (need {SPIN_COST}).")
        return

    spin_result = rolled
    label_spin_result.set_text(f"Rolled: {rolled.name}<br>{len(rolled.moves)} moves")
    append_log(f"Spun power: {rolled.name}")
    button_keep.show()
    button_switch.show()
    update_character_labels()


def on_keep_pressed():
    global spin_result
    spin_result = None
    label_spin_result.set_text("")
    button_keep.hide()
    button_switch.hide()
    append_log("Kept current power.")


def on_switch_pressed():
    global current_power, spin_result
    if spin_result is None:
        return

    game_logic.switch_to_power(player, spin_result)
    current_power = spin_result
    spin_result = None
    label_spin_result.set_text("")
    button_keep.hide()
    button_switch.hide()
    update_character_labels()
    update_battle_labels()
    append_log(f"Switched to: {current_power.name}")


def on_boss_keep_pressed():
    global boss_power_drop
    boss_power_drop = None
    label_boss_power_drop.set_text("")
    label_boss_power_drop.hide()
    button_boss_keep.hide()
    button_boss_switch.hide()
    append_log("Kept current power.")


def on_boss_switch_pressed():
    global current_power, boss_power_drop
    if boss_power_drop is None:
        return

    game_logic.switch_to_power(player, boss_power_drop)
    current_power = boss_power_drop
    boss_power_drop = None
    label_boss_power_drop.set_text("")
    label_boss_power_drop.hide()
    button_boss_keep.hide()
    button_boss_switch.hide()
    update_character_labels()
    update_battle_labels()
    append_log(f"Switched to boss power: {current_power.name}")


def update_armor_labels():
    for slot, textbox in armor_slot_widgets.items():
        armor = player.equipped_armor[slot]
        if armor is None:
            textbox.set_text("Empty")
        else:
            stats_text = ", ".join(f"{s} +{format_num(armor.value)}" for s in armor.stats)
            textbox.set_text(f"{armor.name} ({armor.rarity})<br>{stats_text}")


def on_roll_armor_pressed():
    global armor_result
    rolled = game_logic.roll_armor(player, ARMOR_ROLL_COST)
    if rolled is None:
        label_roll_result.set_text("Not enough currency.")
        return

    armor_result = rolled
    stats_text = ", ".join(f"{s} +{format_num(rolled.value)}" for s in rolled.stats)
    label_roll_result.set_text(f"{rolled.name} ({rolled.rarity}) - {rolled.slot}<br>{stats_text}")
    button_equip_rolled.show()
    update_character_labels()


def on_equip_rolled_pressed():
    global armor_result
    if armor_result is None:
        return

    game_logic.equip_armor(player, armor_result)
    armor_result = None
    label_roll_result.set_text("")
    button_equip_rolled.hide()
    update_armor_labels()
    update_character_labels()
    update_battle_labels()


def on_unequip_pressed(slot):
    game_logic.unequip_armor(player, slot)
    update_armor_labels()
    update_character_labels()
    update_battle_labels()


def update_quests_labels():
    if player.active_quest is None:
        label_quest_bracket.set_text("No active quest")
        label_quest_progress.set_text("")
        label_quest_reward.set_text("")
    else:
        q = player.active_quest
        label_quest_bracket.set_text(f"Bracket: {q.level_bracket[0]}-{q.level_bracket[1]}")
        label_quest_progress.set_text(f"Progress: {q.enemies_defeated}/{q.enemies_required}")
        label_quest_reward.set_text(f"Reward: {format_num(q.reward_xp)} xp, {format_num(q.reward_currency)} currency")


def on_bracket_pressed(bracket):
    player.active_quest = game_logic.generate_quest(bracket, player.level)
    update_quests_labels()


def update_boss_labels():
    boss = game_logic.next_boss(player)
    label_boss_progress.set_text(f"Bosses defeated: {len(player.defeated_bosses)}/{len(BOSSES)}")
    if boss is None:
        label_boss_name.set_text("All bosses defeated!")
        label_boss_stats.set_text("")
        button_challenge_boss.disable()
    else:
        label_boss_name.set_text(boss.name)
        label_boss_stats.set_text(f"HP: {format_num(boss.max_hp)}  ATK: {format_num(boss.atk)}")
        button_challenge_boss.enable()


def on_challenge_boss_pressed():
    global current_enemy
    boss = game_logic.next_boss(player)
    if boss is None:
        return

    boss.hp = boss.max_hp
    boss.defeated = False
    boss.active_effects = []
    current_enemy = boss
    append_log(f"You challenge {boss.name}!")
    mostrar_tela("battle")
    update_battle_labels()


update_battle_labels()
update_character_labels()
update_armor_labels()
update_quests_labels()
update_boss_labels()
spawn_enemy()

# =============================================================================
# MAIN LOOP
# =============================================================================
running = True
while running:
    time_delta = clock.tick(60) / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == AUTOSAVE_EVENT:
            game_logic.save_game(player)

        elif event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == button_tab_battle:
                mostrar_tela("battle")
            elif event.ui_element == button_tab_character:
                mostrar_tela("character")
            elif event.ui_element == button_tab_armor:
                mostrar_tela("armor")
            elif event.ui_element == button_tab_quests:
                mostrar_tela("quests")
            elif event.ui_element == button_tab_boss:
                update_boss_labels()
                mostrar_tela("boss")

            elif event.ui_element == button_new_enemy:
                spawn_enemy()
            elif event.ui_element == button_wait:
                on_wait_pressed()
            elif event.ui_element in move_buttons:
                on_move_button_pressed(move_buttons.index(event.ui_element))

            elif event.ui_element == button_spin:
                on_spin_pressed()
            elif event.ui_element == button_keep:
                on_keep_pressed()
            elif event.ui_element == button_switch:
                on_switch_pressed()

            elif event.ui_element == button_boss_keep:
                on_boss_keep_pressed()
            elif event.ui_element == button_boss_switch:
                on_boss_switch_pressed()

            elif event.ui_element == button_roll_armor:
                on_roll_armor_pressed()
            elif event.ui_element == button_equip_rolled:
                on_equip_rolled_pressed()
            elif event.ui_element in unequip_button_slots:
                on_unequip_pressed(unequip_button_slots[event.ui_element])

            elif event.ui_element in quest_bracket_buttons:
                on_bracket_pressed(quest_bracket_buttons[event.ui_element])

            elif event.ui_element == button_challenge_boss:
                on_challenge_boss_pressed()

        manager.process_events(event)

    manager.update(time_delta)

    screen.fill((15, 18, 25))
    manager.draw_ui(screen)
    pygame.display.flip()

game_logic.save_game(player)
pygame.quit()