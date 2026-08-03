import pygame
import pygame_gui

from game_logic import (
    GameLogic, STAGE_NAMES, UPGRADE_DEFS, REALMS, format_big,
)

# =============================================================================
# BASIC SETUP
# =============================================================================
pygame.init()
pygame.display.set_caption("Xianxia Idle Cultivator")

WIDTH, HEIGHT = 950, 680
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
manager = pygame_gui.UIManager((WIDTH, HEIGHT))

TICK_MS = 50
AUTOSAVE_MS = 5000

TICK_EVENT = pygame.event.custom_type()
pygame.time.set_timer(TICK_EVENT, TICK_MS)

AUTOSAVE_EVENT = pygame.event.custom_type()
pygame.time.set_timer(AUTOSAVE_EVENT, AUTOSAVE_MS)

TELA_ATUAL = "cultivation"

game = GameLogic()
game.load()
game.create_random_enemy()


# =============================================================================
# UI -- direct element creation
# =============================================================================

# --- tabs ---
button_tab_cultivation = pygame_gui.elements.UIButton(pygame.Rect(15, 10, 125, 30), "Cultivation", manager=manager)
button_tab_battle = pygame_gui.elements.UIButton(pygame.Rect(145, 10, 95, 30), "Battle", manager=manager)
button_tab_character = pygame_gui.elements.UIButton(pygame.Rect(245, 10, 115, 30), "Character", manager=manager)
button_tab_inventory = pygame_gui.elements.UIButton(pygame.Rect(365, 10, 115, 30), "Inventory", manager=manager)
button_tab_reincarnation = pygame_gui.elements.UIButton(pygame.Rect(485, 10, 145, 30), "Reincarnation", manager=manager)
button_tab_upgrades = pygame_gui.elements.UIButton(pygame.Rect(635, 10, 115, 30), "Upgrades", manager=manager)

# =========================== CULTIVATION SCREEN ===========================
panel_cultivation = pygame_gui.elements.UIPanel(pygame.Rect(0, 50, WIDTH, HEIGHT - 50), manager=manager)

frame_player_stats = pygame_gui.elements.UIPanel(pygame.Rect(20, 20, 300, 220), manager=manager, container=panel_cultivation)
label_realm = pygame_gui.elements.UILabel(pygame.Rect(10, 10, 280, 25), "", manager=manager, container=frame_player_stats)
label_hp = pygame_gui.elements.UILabel(pygame.Rect(10, 40, 280, 25), "", manager=manager, container=frame_player_stats)
label_atk = pygame_gui.elements.UILabel(pygame.Rect(10, 70, 280, 25), "", manager=manager, container=frame_player_stats)
label_qi = pygame_gui.elements.UILabel(pygame.Rect(10, 100, 280, 25), "", manager=manager, container=frame_player_stats)
label_qi_rate = pygame_gui.elements.UILabel(pygame.Rect(10, 130, 280, 25), "", manager=manager, container=frame_player_stats)
label_stones = pygame_gui.elements.UILabel(pygame.Rect(10, 160, 280, 25), "", manager=manager, container=frame_player_stats)

frame_cultivate_controls = pygame_gui.elements.UIPanel(pygame.Rect(WIDTH // 2 - 100, 280, 200, 90), manager=manager, container=panel_cultivation)
button_cultivate = pygame_gui.elements.UIButton(pygame.Rect(25, 10, 150, 35), "Cultivate", manager=manager, container=frame_cultivate_controls)

# =========================== BATTLE SCREEN ===========================
panel_battle = pygame_gui.elements.UIPanel(pygame.Rect(0, 50, WIDTH, HEIGHT - 50), manager=manager)
panel_battle.hide()

frame_player_combat = pygame_gui.elements.UIPanel(pygame.Rect(20, 20, 260, 120), manager=manager, container=panel_battle)
label_battle_hp = pygame_gui.elements.UILabel(pygame.Rect(10, 10, 240, 25), "", manager=manager, container=frame_player_combat)
label_battle_atk = pygame_gui.elements.UILabel(pygame.Rect(10, 40, 240, 25), "", manager=manager, container=frame_player_combat)

frame_enemy = pygame_gui.elements.UIPanel(pygame.Rect(WIDTH - 280, 20, 260, 170), manager=manager, container=panel_battle)
label_enemy_tier = pygame_gui.elements.UILabel(pygame.Rect(10, 10, 240, 25), "", manager=manager, container=frame_enemy)
label_enemy_hp = pygame_gui.elements.UILabel(pygame.Rect(10, 40, 240, 25), "", manager=manager, container=frame_enemy)
label_enemy_atk = pygame_gui.elements.UILabel(pygame.Rect(10, 70, 240, 25), "", manager=manager, container=frame_enemy)

frame_battle_controls = pygame_gui.elements.UIPanel(pygame.Rect(WIDTH // 2 - 100, 260, 200, 110), manager=manager, container=panel_battle)
button_battle = pygame_gui.elements.UIButton(pygame.Rect(25, 10, 150, 35), "Start Battle", manager=manager, container=frame_battle_controls)
button_new_enemy = pygame_gui.elements.UIButton(pygame.Rect(25, 55, 150, 35), "New Enemy", manager=manager, container=frame_battle_controls)

# --- manual tier picker: type the same notation format_big() shows
# ("1a", "999ZZ", etc.) to fight enemies at a fixed power level instead of
# always scaling off your own current stats. Empty + Set = back to auto. ---
frame_tier = pygame_gui.elements.UIPanel(pygame.Rect(20, 160, 260, 130), manager=manager, container=panel_battle)
label_tier_title = pygame_gui.elements.UILabel(pygame.Rect(10, 5, 240, 25), "Enemy Tier", manager=manager, container=frame_tier)
label_tier_current = pygame_gui.elements.UILabel(pygame.Rect(10, 30, 240, 25), "", manager=manager, container=frame_tier)
entry_tier = pygame_gui.elements.UITextEntryLine(pygame.Rect(10, 58, 240, 30), manager=manager, container=frame_tier)
entry_tier.set_text_length_limit(12)
button_set_tier = pygame_gui.elements.UIButton(pygame.Rect(10, 92, 115, 30), "Set", manager=manager, container=frame_tier)
button_auto_tier = pygame_gui.elements.UIButton(pygame.Rect(135, 92, 115, 30), "Auto", manager=manager, container=frame_tier)

# =========================== CHARACTER SCREEN ===========================
panel_character = pygame_gui.elements.UIPanel(pygame.Rect(0, 50, WIDTH, HEIGHT - 50), manager=manager)
panel_character.hide()

frame_character = pygame_gui.elements.UIPanel(pygame.Rect(20, 20, 360, 220), manager=manager, container=panel_character)
label_race = pygame_gui.elements.UILabel(pygame.Rect(10, 10, 340, 25), "", manager=manager, container=frame_character)
label_race_rarity = pygame_gui.elements.UILabel(pygame.Rect(10, 40, 340, 25), "", manager=manager, container=frame_character)
label_race_hp = pygame_gui.elements.UILabel(pygame.Rect(10, 70, 340, 25), "", manager=manager, container=frame_character)
label_race_atk = pygame_gui.elements.UILabel(pygame.Rect(10, 100, 340, 25), "", manager=manager, container=frame_character)
label_race_qi = pygame_gui.elements.UILabel(pygame.Rect(10, 130, 340, 25), "", manager=manager, container=frame_character)
label_talent = pygame_gui.elements.UILabel(pygame.Rect(10, 160, 340, 25), "", manager=manager, container=frame_character)

# =========================== INVENTORY SCREEN ===========================
panel_inventory = pygame_gui.elements.UIPanel(pygame.Rect(0, 50, WIDTH, HEIGHT - 50), manager=manager)
panel_inventory.hide()

textbox_inventory = pygame_gui.elements.UITextBox("", pygame.Rect(20, 20, WIDTH - 40, HEIGHT - 110), manager=manager, container=panel_inventory)

# =========================== REINCARNATION SCREEN ===========================
panel_reincarnation = pygame_gui.elements.UIPanel(pygame.Rect(0, 50, WIDTH, HEIGHT - 50), manager=manager)
panel_reincarnation.hide()

frame_reincarnation = pygame_gui.elements.UIPanel(pygame.Rect(20, 20, 440, 300), manager=manager, container=panel_reincarnation)
label_points = pygame_gui.elements.UILabel(pygame.Rect(10, 10, 420, 25), "", manager=manager, container=frame_reincarnation)
label_expected_points = pygame_gui.elements.UILabel(pygame.Rect(10, 40, 420, 25), "", manager=manager, container=frame_reincarnation)
label_current_talent = pygame_gui.elements.UILabel(pygame.Rect(10, 80, 420, 25), "", manager=manager, container=frame_reincarnation)
label_current_race = pygame_gui.elements.UILabel(pygame.Rect(10, 110, 420, 25), "", manager=manager, container=frame_reincarnation)
label_current_race_multis = pygame_gui.elements.UILabel(pygame.Rect(10, 140, 420, 25), "", manager=manager, container=frame_reincarnation)
label_last_result = pygame_gui.elements.UILabel(pygame.Rect(10, 180, 420, 25), "", manager=manager, container=frame_reincarnation)
button_reincarnate = pygame_gui.elements.UIButton(pygame.Rect(10, 220, 420, 35), "Reincarnate", manager=manager, container=frame_reincarnation)

# =========================== UPGRADES SCREEN ===========================
# Each upgrade gets its own small panel instead of one giant frame with
# everything mashed in. Panels flow left-to-right, wrapping to a new row
# once they'd cross the container's right edge -- add a 5th entry to
# UPGRADE_DEFS in game_logic.py and it just appears here, no layout code
# to touch.
panel_upgrades = pygame_gui.elements.UIPanel(pygame.Rect(0, 50, WIDTH, HEIGHT - 50), manager=manager)
panel_upgrades.hide()

label_upgrade_points = pygame_gui.elements.UILabel(pygame.Rect(20, 15, 500, 30), "", manager=manager, container=panel_upgrades)

UPGRADE_BOX_W = 280
UPGRADE_BOX_H = 150
UPGRADE_MARGIN = 20
UPGRADE_GAP = 15
UPGRADE_GRID_TOP = 55
UPGRADE_GRID_LEFT = 20
UPGRADE_GRID_RIGHT = WIDTH - 20


def grid_position(index, box_w, box_h, left, right, top, gap):
    """Flow-wraps boxes left-to-right, top-to-bottom within [left, right)."""
    cols = max(1, (right - left + gap) // (box_w + gap))
    col = index % cols
    row = index // cols
    x = left + col * (box_w + gap)
    y = top + row * (box_h + gap)
    return x, y


upgrade_widgets = {}     # key -> dict of label/button refs
upgrade_button_actions = {}  # ui_element -> (key, "buy1" | "buymax")

for idx, (key, d) in enumerate(UPGRADE_DEFS.items()):
    x, y = grid_position(idx, UPGRADE_BOX_W, UPGRADE_BOX_H,
                          UPGRADE_GRID_LEFT, UPGRADE_GRID_RIGHT, UPGRADE_GRID_TOP, UPGRADE_GAP)
    box = pygame_gui.elements.UIPanel(pygame.Rect(x, y, UPGRADE_BOX_W, UPGRADE_BOX_H), manager=manager, container=panel_upgrades)

    label_title = pygame_gui.elements.UILabel(pygame.Rect(10, 5, UPGRADE_BOX_W - 20, 25), d["label"], manager=manager, container=box)
    label_level = pygame_gui.elements.UILabel(pygame.Rect(10, 30, UPGRADE_BOX_W - 20, 22), "", manager=manager, container=box)
    label_effect = pygame_gui.elements.UILabel(pygame.Rect(10, 52, UPGRADE_BOX_W - 20, 22), "", manager=manager, container=box)
    label_cost = pygame_gui.elements.UILabel(pygame.Rect(10, 74, UPGRADE_BOX_W - 20, 22), "", manager=manager, container=box)
    button_buy1 = pygame_gui.elements.UIButton(pygame.Rect(10, 102, (UPGRADE_BOX_W - 30) // 2, 34), "Buy 1", manager=manager, container=box)
    button_buymax = pygame_gui.elements.UIButton(pygame.Rect(10 + (UPGRADE_BOX_W - 30) // 2 + 10, 102, (UPGRADE_BOX_W - 30) // 2, 34), "Buy Max", manager=manager, container=box)

    upgrade_widgets[key] = {
        "level": label_level,
        "effect": label_effect,
        "cost": label_cost,
        "buy1": button_buy1,
        "buymax": button_buymax,
    }
    upgrade_button_actions[button_buy1] = (key, "buy1")
    upgrade_button_actions[button_buymax] = (key, "buymax")


# =============================================================================
# UI FUNCTIONS -- these touch buttons/labels. They just call game.something()
# to do the actual rule, then update the text on screen.
# =============================================================================
PANELS = {
    "cultivation": panel_cultivation,
    "battle": panel_battle,
    "character": panel_character,
    "inventory": panel_inventory,
    "reincarnation": panel_reincarnation,
    "upgrades": panel_upgrades,
}


def mostrar_tela(nome):
    global TELA_ATUAL
    TELA_ATUAL = nome
    for panel_name, panel in PANELS.items():
        if panel_name == nome:
            panel.show()
        else:
            panel.hide()

    if nome == "inventory" and game.inventory_dirty:
        update_inventory_text()


def update_cultivation_labels():
    player = game.player
    realm_name = REALMS[player.realm_index]["name"]
    stage_name = STAGE_NAMES[player.stage_index]

    label_realm.set_text(f"Realm: {realm_name} {stage_name}")
    label_hp.set_text(f"HP: {format_big(player.hp)}/{format_big(player.max_hp)}")
    label_atk.set_text(f"ATK: {format_big(player.atk)}")
    label_qi.set_text(f"Qi: {format_big(player.qi)}/{format_big(player.max_qi)}")
    label_qi_rate.set_text(f"Qi gain: {format_big(game.qi_gain_per_tick())}/tick")
    label_stones.set_text(f"Spirit Stones: {format_big(player.spirit_stones)}")


def update_battle_labels():
    player = game.player
    label_battle_hp.set_text(f"HP: {format_big(player.hp)}/{format_big(player.max_hp)}")
    label_battle_atk.set_text(f"ATK: {format_big(player.atk)}")
    label_enemy_tier.set_text(f"Enemy Tier: {game.enemy.tier}")
    label_enemy_hp.set_text(f"Enemy HP: {format_big(game.enemy.hp)}/{format_big(game.enemy.max_hp)}")
    label_enemy_atk.set_text(f"Enemy ATK: {format_big(game.enemy.atk)}")


def update_tier_label():
    if game.manual_tier is None:
        label_tier_current.set_text("Auto (scales with you)")
    else:
        label_tier_current.set_text(f"Fixed: {format_big(game.manual_tier)}")


def update_character_labels():
    player = game.player
    race = player.race
    label_race.set_text(f"Race: {race['name']}")
    label_race_rarity.set_text(f"Rarity: {race['rarity']}")
    label_race_hp.set_text(f"HP mult: x{format_big(race['hp_mult'])}")
    label_race_atk.set_text(f"ATK mult: x{format_big(race['atk_mult'])}")
    label_race_qi.set_text(f"Qi affinity: x{format_big(race['qi_mult'])}")
    label_talent.set_text(f"Talent: {format_big(player.talent)} (cap: {format_big(game.talent_max())})")


def update_inventory_text():
    game.inventory_dirty = False

    if not game.player.inventory:
        textbox_inventory.set_text("Empty. Go defeat some enemies.")
        return

    lines = []
    for item in game.player.inventory:
        stat_field = {"Weapon": "atk_mult", "Armor": "hp_mult", "Qi Treasure": "qi_mult"}[item["category"]]
        stat_label = {"atk_mult": "ATK", "hp_mult": "HP", "qi_mult": "Qi"}[stat_field]
        stats = f"x{format_big(item[stat_field])} {stat_label}"
        lines.append(f"{item['name']} ({item['rarity']}) x{format_big(item['quantity'])} - {stats}")

    textbox_inventory.set_text("<br>".join(lines))


def update_reincarnation_labels():
    player = game.player
    race = player.race
    label_points.set_text(f"Reincarnation Points: {format_big(game.reincarnation_points)}")
    label_expected_points.set_text(f"Points if you reincarnate now: {format_big(game.expected_reincarnation_points())}")
    label_current_talent.set_text(f"Current talent roll: {format_big(player.talent)} (cap: {format_big(game.talent_max())})")
    label_current_race.set_text(f"Current race: {race['name']} ({race['rarity']})")
    label_current_race_multis.set_text(
        f"Race multis: HP x{format_big(race['hp_mult'])}  ATK x{format_big(race['atk_mult'])}  Qi x{format_big(race['qi_mult'])}"
    )


def update_upgrades_labels():
    label_upgrade_points.set_text(f"Reincarnation Points: {format_big(game.reincarnation_points)}")

    for key, d in UPGRADE_DEFS.items():
        w = upgrade_widgets[key]
        level = getattr(game, d["attr"])
        w["level"].set_text(f"Level {format_big(level)}")
        w["effect"].set_text(d["describe"](game))
        w["cost"].set_text(f"Next: {format_big(game.upgrade_cost_next(key))} pts")


def on_cultivate_pressed():
    cultivating = game.toggle_cultivating()
    button_cultivate.set_text("Stop" if cultivating else "Cultivate")


def on_battle_pressed():
    battling = game.toggle_battle()
    button_battle.set_text("Stop Battle" if battling else "Start Battle")


def on_set_tier_pressed():
    ok = game.set_manual_tier(entry_tier.get_text())
    if ok:
        entry_tier.set_text("")
        game.create_random_enemy()
        update_battle_labels()
    else:
        label_tier_current.set_text("Invalid tier -- try '1a' or '999ZZ'")
        return
    update_tier_label()


def on_auto_tier_pressed():
    game.set_manual_tier("")
    entry_tier.set_text("")
    game.create_random_enemy()
    update_battle_labels()
    update_tier_label()


def on_reincarnate_pressed():
    points_gained = game.reincarnate()

    if points_gained > 0:
        label_last_result.set_text(f"Reincarnated! Gained {format_big(points_gained)} points.")
    else:
        label_last_result.set_text("Reincarnated, but no realm advanced -- no points gained.")

    button_cultivate.set_text("Cultivate")
    button_battle.set_text("Start Battle")

    update_cultivation_labels()
    update_character_labels()
    update_reincarnation_labels()
    update_upgrades_labels()


def on_upgrade_button_pressed(ui_element):
    key, action = upgrade_button_actions[ui_element]
    levels = 1 if action == "buy1" else "max"
    bought = game.buy_upgrade(key, levels)
    if bought:
        update_upgrades_labels()
        # qi_gain affects the cultivation tab, reinc_multi affects the
        # reincarnation tab -- refresh those too if they're visible.
        if TELA_ATUAL == "cultivation":
            update_cultivation_labels()
        if TELA_ATUAL == "reincarnation":
            update_reincarnation_labels()


update_cultivation_labels()
update_battle_labels()
update_tier_label()
update_character_labels()
update_inventory_text()
update_reincarnation_labels()
update_upgrades_labels()


# =============================================================================
# MAIN LOOP
# =============================================================================
running = True
while running:
    time_delta = clock.tick(60) / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == TICK_EVENT:
            if game.player.cultivating:
                game.cultivate_tick()
                update_cultivation_labels()
                if TELA_ATUAL == "reincarnation":
                    update_reincarnation_labels()

            if game.battling:
                num_drops = game.battle_tick()
                update_battle_labels()
                update_cultivation_labels()

                if num_drops > 0 and TELA_ATUAL == "inventory":
                    update_inventory_text()

        elif event.type == AUTOSAVE_EVENT:
            game.save()

        elif event.type == pygame_gui.UI_TEXT_ENTRY_FINISHED:
            if event.ui_element == entry_tier:
                on_set_tier_pressed()

        elif event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == button_tab_cultivation:
                mostrar_tela("cultivation")
            elif event.ui_element == button_tab_battle:
                mostrar_tela("battle")
            elif event.ui_element == button_tab_character:
                mostrar_tela("character")
            elif event.ui_element == button_tab_inventory:
                mostrar_tela("inventory")
            elif event.ui_element == button_tab_reincarnation:
                update_reincarnation_labels()
                mostrar_tela("reincarnation")
            elif event.ui_element == button_tab_upgrades:
                update_upgrades_labels()
                mostrar_tela("upgrades")

            elif event.ui_element == button_cultivate:
                on_cultivate_pressed()

            elif event.ui_element == button_battle:
                on_battle_pressed()
            elif event.ui_element == button_new_enemy:
                game.create_random_enemy()
                update_battle_labels()
            elif event.ui_element == button_set_tier:
                on_set_tier_pressed()
            elif event.ui_element == button_auto_tier:
                on_auto_tier_pressed()

            elif event.ui_element == button_reincarnate:
                on_reincarnate_pressed()

            elif event.ui_element in upgrade_button_actions:
                on_upgrade_button_pressed(event.ui_element)

        manager.process_events(event)

    manager.update(time_delta)

    screen.fill((20, 15, 30))
    manager.draw_ui(screen)
    pygame.display.flip()

game.save()
pygame.quit()