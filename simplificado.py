import os
import random
import json
from time import sleep
import pygame
import pygame_gui

pygame.init()
pygame.display.set_caption("Idle RPG - pygame_gui")

WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
manager = pygame_gui.UIManager((WIDTH, HEIGHT))

SAVE_FILE = "game_state.json"
BATTLE_TICK_MS = 200


BATTLE_TICK_EVENT = pygame.event.custom_type()
pygame.time.set_timer(BATTLE_TICK_EVENT, BATTLE_TICK_MS)


BATTLING = False
CUSTO = 50
MAX_UNLOCKED_TIER = 1
SELECTED_TIER = 1
TELA_ATUAL = "main"
SLASH_PLAYER_OFFSET = 0
SLASH_ENEMY_OFFSET = 0


IMG_DIR = "/home/prange/Downloads"
SLASH_SIZE = (120, 120)

CHARACTER_SIZE = (120, 120)
 
slash_player_img = pygame.image.load(os.path.join(IMG_DIR, "slash_right.png")).convert_alpha()
slash_player_img = pygame.transform.smoothscale(slash_player_img, SLASH_SIZE)
 
slash_enemy_img = pygame.image.load(os.path.join(IMG_DIR, "slash_left.png")).convert_alpha()
slash_enemy_img = pygame.transform.smoothscale(slash_enemy_img, SLASH_SIZE)

player_img = pygame.image.load(os.path.join(IMG_DIR, "player.png")).convert_alpha()
player_img = pygame.transform.smoothscale(player_img, CHARACTER_SIZE)
 
enemy_img = pygame.image.load(os.path.join(IMG_DIR, "enemy.png")).convert_alpha()
enemy_img = pygame.transform.smoothscale(enemy_img, CHARACTER_SIZE)


class Player:
    def __init__(self, max_hp=100, atk=10, coins=0):
        self.max_hp = max_hp
        self.hp = max_hp
        self.atk = atk
        self.coins = coins
        self.attacked = False

    def attack(self, target):
        if target.hp > self.atk:
            target.hp -= self.atk
        else:
            target.hp = 0
            target.defeated = True


class Enemy:
    def __init__(self, max_hp, atk):
        self.max_hp = max_hp
        self.hp = max_hp
        self.atk = atk
        self.defeated = False

    def attack(self, target):
        if target.hp > self.atk:
            target.hp -= self.atk
        else:
            target.hp = 0


player = Player()
enemy = Enemy(90, 9)


def create_random_enemy():
    global enemy
    hp_min = int(20 * (1.35 ** SELECTED_TIER))
    hp_max = int(hp_min * 1.4)

    atk_min = int(3 * (1.28 ** SELECTED_TIER))
    atk_max = int(atk_min * 1.3)

    enemy = Enemy(random.randint(hp_min, hp_max), random.randint(atk_min, atk_max))
    update_battle_labels()


def save():
    state = {
        "max_hp": player.max_hp,
        "atk": player.atk,
        "coins": player.coins,
        "custo": CUSTO,
        "max_unlocked_tier": MAX_UNLOCKED_TIER,
        "selected_tier": SELECTED_TIER,
    }
    with open(SAVE_FILE, "w") as f:
        json.dump(state, f, indent=2)


def load():
    global CUSTO, MAX_UNLOCKED_TIER, SELECTED_TIER
    if not os.path.exists(SAVE_FILE):
        return

    with open(SAVE_FILE, "r") as f:
        state = json.load(f)

    player.max_hp = state["max_hp"]
    player.atk = state["atk"]
    player.coins = state["coins"]
    player.hp = player.max_hp

    CUSTO = state["custo"]
    MAX_UNLOCKED_TIER = state["max_unlocked_tier"]
    SELECTED_TIER = state["selected_tier"]


def start_stop():
    global BATTLING
    BATTLING = not BATTLING
    player.attacked = False
    button_start.set_text("Stop" if BATTLING else "Start")


def on_enemy_defeat():
    global MAX_UNLOCKED_TIER
    if SELECTED_TIER == MAX_UNLOCKED_TIER:
        MAX_UNLOCKED_TIER += 1


def set_tier():
    global SELECTED_TIER
    texto = input_selected_tier.get_text()

    if texto == "":
        SELECTED_TIER = MAX_UNLOCKED_TIER
    else:
        try:
            valor = int(texto)
        except ValueError:
            return  # texto inválido, ignora
        SELECTED_TIER = min(valor, MAX_UNLOCKED_TIER) if valor > 0 else MAX_UNLOCKED_TIER

    create_random_enemy()
    update_battle_labels()


def battle_tick():
    global SLASH_PLAYER_OFFSET, SLASH_ENEMY_OFFSET
    if not player.attacked:
        player.attack(enemy)
        player.attacked = True
        SLASH_PLAYER_OFFSET = 0
        image_slash_player.show()
        image_slash_enemy.hide()
    else:
        enemy.attack(player)
        player.attacked = False
        SLASH_ENEMY_OFFSET = 0
        image_slash_enemy.show()
        image_slash_player.hide()

    if enemy.defeated:
        player.coins += int(enemy.max_hp * 0.5)
        player.hp = player.max_hp
        create_random_enemy()
        on_enemy_defeat()
    elif player.hp <= 0:
        player.hp = player.max_hp
        create_random_enemy()

    update_battle_labels()
    save()


def upgrade_status_by_coins(quantity, cost):
    global CUSTO
    if player.coins >= cost:
        player.max_hp += int(quantity / 2)
        player.atk += int(quantity / 2)
        player.coins -= cost
        player.hp = player.max_hp
        CUSTO = int(CUSTO * 1.10)
        update_shop_labels()
        save()


def upgrade_status_by_coins_max():
    while player.coins >= CUSTO:
        upgrade_status_by_coins(10, CUSTO)


def mostrar_tela(nome):
    """Troca entre "Main" e "Shop" mostrando/escondendo os painéis --
    equivalente ao tabview.add()/tab() do CTk, só que manual."""
    global TELA_ATUAL
    TELA_ATUAL = nome
    if nome == "main":
        panel_main.show()
        panel_shop.hide()
    else:
        panel_main.hide()
        panel_shop.show()


def update_battle_labels():
    label_hp_player.set_text(f"HP: {player.hp}/{player.max_hp}")
    label_atk_player.set_text(f"ATK: {player.atk}")
    label_coins_player.set_text(f"Coins: {player.coins}")
    label_hp_enemy.set_text(f"HP: {enemy.hp}/{enemy.max_hp}")
    label_atk_enemy.set_text(f"ATK: {enemy.atk}")
    button_selected_difficulty.set_text(f"Select tier (max: {MAX_UNLOCKED_TIER})")


def update_shop_labels():
    label_shop_hp.set_text(f"Max HP: {player.max_hp}")
    label_shop_atk.set_text(f"ATK: {player.atk}")
    label_shop_coins.set_text(f"Coins: {player.coins}")
    button_buy_status.set_text(f"{int(CUSTO)}")


load()



button_tab_main = pygame_gui.elements.UIButton(pygame.Rect(20, 10, 100, 30), "Main", manager=manager)
button_tab_shop = pygame_gui.elements.UIButton(pygame.Rect(130, 10, 100, 30), "Shop", manager=manager)

# =========================== TELA MAIN ===========================
panel_main = pygame_gui.elements.UIPanel(pygame.Rect(0, 50, WIDTH, HEIGHT - 50), manager=manager)

frame_player = pygame_gui.elements.UIPanel(pygame.Rect(20, 20, 200, 150), manager=manager, container=panel_main)
label_hp_player = pygame_gui.elements.UILabel(pygame.Rect(10, 10, 180, 25), f"HP: {player.hp}/{player.max_hp}", manager=manager, container=frame_player)
label_atk_player = pygame_gui.elements.UILabel(pygame.Rect(10, 40, 180, 25), f"ATK: {player.atk}", manager=manager, container=frame_player)
label_coins_player = pygame_gui.elements.UILabel(pygame.Rect(10, 70, 180, 25), f"Coins: {player.coins}", manager=manager, container=frame_player)

frame_image = pygame_gui.elements.UIPanel(pygame.Rect(215, 20, 400, 150), manager=manager, container=panel_main)

image_slash_player = pygame_gui.elements.UIImage(
    pygame.Rect(227, 15, *SLASH_SIZE),
    slash_player_img,
    manager=manager,
    container=frame_image,
)


image_slash_enemy = pygame_gui.elements.UIImage(
    pygame.Rect(400 - 20 - SLASH_SIZE[0] , 15, *SLASH_SIZE),
    slash_enemy_img,
    manager=manager,
    container=frame_image,
)

image_player = pygame_gui.elements.UIImage(
    pygame.Rect(-45, 15, *CHARACTER_SIZE),
    player_img,
    manager=manager,
    container=frame_image,
)
image_enemy = pygame_gui.elements.UIImage(
    pygame.Rect(430 - 20 - CHARACTER_SIZE[0], 15, *CHARACTER_SIZE),
    enemy_img,
    manager=manager,
    container=frame_image,
)

image_slash_player.hide()
image_slash_enemy.hide()

frame_enemy = pygame_gui.elements.UIPanel(pygame.Rect(WIDTH - 220, 20, 200, 150), manager=manager, container=panel_main)
label_hp_enemy = pygame_gui.elements.UILabel(pygame.Rect(10, 10, 180, 25), f"HP: {enemy.hp}/{enemy.max_hp}", manager=manager, container=frame_enemy)
label_atk_enemy = pygame_gui.elements.UILabel(pygame.Rect(10, 40, 180, 25), f"ATK: {enemy.atk}", manager=manager, container=frame_enemy)

frame_middle = pygame_gui.elements.UIPanel(pygame.Rect(WIDTH // 2 - 100, 200, 200, 260), manager=manager, container=panel_main)
button_start = pygame_gui.elements.UIButton(pygame.Rect(25, 10, 150, 35), "Start", manager=manager, container=frame_middle)
button_new_enemy = pygame_gui.elements.UIButton(pygame.Rect(25, 55, 150, 35), "Generate new Enemy", manager=manager, container=frame_middle)
input_selected_tier = pygame_gui.elements.UITextEntryLine(pygame.Rect(25, 100, 150, 30), manager=manager, container=frame_middle)
input_selected_tier.set_allowed_characters("numbers")
button_selected_difficulty = pygame_gui.elements.UIButton(pygame.Rect(25, 140, 150, 35), f"Select tier (max: {MAX_UNLOCKED_TIER})", manager=manager, container=frame_middle)

# =========================== TELA SHOP ===========================
panel_shop = pygame_gui.elements.UIPanel(pygame.Rect(0, 50, WIDTH, HEIGHT - 50), manager=manager)
panel_shop.hide()  # começa escondida, só panel_main aparece de início

frame_shop_buy = pygame_gui.elements.UIPanel(pygame.Rect(20, 20, 200, 200), manager=manager, container=panel_shop)
pygame_gui.elements.UILabel(pygame.Rect(10, 10, 180, 50), "Buy max hp and attack", manager=manager, container=frame_shop_buy)
button_buy_status = pygame_gui.elements.UIButton(pygame.Rect(10, 70, 180, 40), f"{CUSTO}", manager=manager, container=frame_shop_buy)
button_buy_status_max = pygame_gui.elements.UIButton(pygame.Rect(10, 120, 180, 40), "Buy max", manager=manager, container=frame_shop_buy)

frame_shop_player = pygame_gui.elements.UIPanel(pygame.Rect(20, 240, 200, 150), manager=manager, container=panel_shop)
label_shop_hp = pygame_gui.elements.UILabel(pygame.Rect(10, 10, 180, 25), f"Max HP: {player.max_hp}", manager=manager, container=frame_shop_player)
label_shop_atk = pygame_gui.elements.UILabel(pygame.Rect(10, 40, 180, 25), f"ATK: {player.atk}", manager=manager, container=frame_shop_player)
label_shop_coins = pygame_gui.elements.UILabel(pygame.Rect(10, 70, 180, 25), f"Coins: {player.coins}", manager=manager, container=frame_shop_player)

create_random_enemy()


# =============================================================================
# LOOP PRINCIPAL
# =============================================================================
running = True
while running:
    time_delta = clock.tick(60) / 1000.0

    if image_slash_player.visible:
            SLASH_PLAYER_OFFSET += 5
            image_slash_player.set_relative_position((20 + SLASH_PLAYER_OFFSET, 15))

    if image_slash_enemy.visible:
        SLASH_ENEMY_OFFSET -= 5
        image_slash_enemy.set_relative_position((400 - 20 - SLASH_SIZE[0] + SLASH_ENEMY_OFFSET, 15))

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        elif event.type == BATTLE_TICK_EVENT:
            if BATTLING:
                battle_tick()

        elif event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == button_tab_main:
                mostrar_tela("main")
            elif event.ui_element == button_tab_shop:
                mostrar_tela("shop")

            elif event.ui_element == button_start:
                start_stop()
            elif event.ui_element == button_new_enemy:
                create_random_enemy()
            elif event.ui_element == button_selected_difficulty:
                set_tier()

            elif event.ui_element == button_buy_status:
                upgrade_status_by_coins(10, CUSTO)
            elif event.ui_element == button_buy_status_max:
                upgrade_status_by_coins_max()

        elif event.type == pygame_gui.UI_TEXT_ENTRY_FINISHED:
            if event.ui_element == input_selected_tier:
                set_tier()

        manager.process_events(event)

    manager.update(time_delta)

    screen.fill((30, 30, 30))
    manager.draw_ui(screen)
    pygame.display.flip()

save()
pygame.quit()