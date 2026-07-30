import pygame
import pygame_gui
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
theme_path = os.path.join(BASE_DIR, "theme.json")


SCREEN = pygame.display.set_mode((800, 600))

BATTLING = False
CUSTO = 50
MAX_UNLOCKED_TIER = 1
SELECTED_TIER = 1

class Player():
    def __init__(self, MAX_HP: int, ATK: int, attacked: bool, coins: int):
        self.hp = MAX_HP
        self.atk = ATK
        self.max_hp = MAX_HP
        self.attacked = attacked
        self.coins = coins

    def attack(self, target):
        if target.hp > self.atk:
            target.hp -= self.atk
        else:
            target.hp = 0
            target.defeated = True




class Enemy():
    def __init__(self, MAX_HP: int, ATK: int):
        self.hp = MAX_HP
        self.max_hp = MAX_HP
        self.defeated = False
        self.atk = ATK
 
    def attack(self, target):
        if target.hp > self.atk:
            target.hp -= self.atk
        else:
            target.hp = 0

def create_random_enemy():
    global enemy

    hp_min = int(20 * (1.35 ** SELECTED_TIER))
    hp_max = int(hp_min * 1.4)

    atk_min = int(3 * (1.28 ** SELECTED_TIER))
    atk_max = int(atk_min * 1.3)

    enemy_hp = random.randint(hp_min, hp_max)
    enemy_atk = random.randint(atk_min, atk_max)

    enemy = Enemy(enemy_hp, enemy_atk)

def save():
    state = {
        "MAX_HP": player.max_hp,
        "ATK": player.atk,
        "COINS": player.coins,
        "CUSTO": CUSTO,
        "MAX_UNLOCKED_TIER": MAX_UNLOCKED_TIER,
        "SELECTED_TIER": SELECTED_TIER
    }
    with open("game_state.txt", "w") as f:
        for key, value in state.items():
            f.write(f"{key}:{value}\n")


def start():
    global BATTLING
    if not BATTLING:
        BATTLING = True
        player.attacked = False
        _battle_loop()

    else:
        BATTLING = False


def on_enemy_defeat():
    global MAX_UNLOCKED_TIER
    if SELECTED_TIER == MAX_UNLOCKED_TIER:
        MAX_UNLOCKED_TIER += 1


def set_tier():
    global SELECTED_TIER
    if input_selected_tier.get() == "" or input_selected_tier.get() == None:
        SELECTED_TIER = MAX_UNLOCKED_TIER
    else:
        if int(input_selected_tier.get()) <= MAX_UNLOCKED_TIER:
            SELECTED_TIER = int(input_selected_tier.get())
        else:
            SELECTED_TIER = MAX_UNLOCKED_TIER




def _battle_loop():
    global BATTLING
    
    if _check_player_turn():
        player.attack(enemy)
        player.attacked = True
    else:
        enemy.attack(player)
        player.attacked = False

    round_over = False

    if enemy.defeated:
        player.coins += int(enemy.max_hp * 0.5)
        player.hp = player.max_hp
        create_random_enemy()
        on_enemy_defeat()
        round_over = True

    elif player.hp <= 0:
        player.hp = player.max_hp
        create_random_enemy()
        round_over = True

    save()

    if round_over:
        if checkbox_auto_battle.get() == 1:
            app.after(100, _battle_loop)
        else:
            BATTLING = False
        return
 
    if BATTLING:
        app.after(100, _battle_loop)

def _check_player_turn() -> bool:
    if player.attacked == False:
        return True
    else:
        return False


def upgrade_status_by_coins(quantity, cost):
    global CUSTO
    if player.coins >= cost:
        player.max_hp += int(quantity / 2)
        player.atk += int(quantity / 2)
        player.coins -= cost
        player.hp = player.max_hp
        CUSTO = int(CUSTO * 1.10)
        save()
    else:
        return


def upgrade_status_by_coins_max():
    global CUSTO
    while player.coins >= CUSTO:
        upgrade_status_by_coins(10, CUSTO)
    
    return




def load():
    global CUSTO, MAX_UNLOCKED_TIER, SELECTED_TIER
    if not os.path.exists("game_state.txt"):
        return  # sem save ainda, mantém os valores padrão do Player()

    state = {}
    with open("game_state.txt", "r") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            key, value = line.split(":", 1)
            state[key] = value

    player.max_hp = int(state["MAX_HP"])
    player.atk = int(state["ATK"])
    player.coins = int(state["COINS"])
    CUSTO = int(state["CUSTO"])
    MAX_UNLOCKED_TIER = int(state["MAX_UNLOCKED_TIER"])
    SELECTED_TIER = int(state["SELECTED_TIER"])

    player.hp = player.max_hp


player = Player(100, 10, False, 0)

load()

enemy = Enemy(90, 9)


def battle():
    global SCREEN, player, enemy

    pygame.init()
    window_surface = SCREEN
    manager = pygame_gui.UIManager((800, 600), theme_path=theme_path)

    input_tier = pygame_gui.elements.UITextEntryLine(
        relative_rect=pygame.Rect((0, 200), (150, 30)),
        manager=manager,
        placeholder_text="Tier",
        anchors={'center': 'center'}
    )
    input_tier.set_allowed_characters('numbers')

    button_set_tier = pygame_gui.elements.UIButton(
        relative_rect=pygame.Rect((0, 250), (150, 50)),
        text='Set tier',
        manager=manager,
        anchors={'center': 'center'}
    )

    button_start = pygame_gui.elements.UIButton(
        relative_rect=pygame.Rect((0, 150), (150, 50)),
        text='Start',
        manager=manager,
        anchors={'center': 'center'}
    )

    button_menu = pygame_gui.elements.UIButton(
        relative_rect=pygame.Rect((340, 270), (100, 50)),
        text='Menu',
        manager=manager,
        anchors={'center': 'center'}
    )


    # --- Frame do player (equivalente ao framePlayer) ---
    frame_player = pygame_gui.elements.UIPanel(
        relative_rect=pygame.Rect((20, 20), (200, 200)),
        manager=manager
    )

    hp_label = pygame_gui.elements.UILabel(
        relative_rect=pygame.Rect(0, 0, 100, 50),
        text=f"HP: {player.hp}/{player.max_hp}",
        manager=manager,
        container=frame_player,
        anchors={
            'left': 'left',
            'top': 'top',
        }
    )

    label_atk_player = pygame_gui.elements.UILabel(
        relative_rect=pygame.Rect((0, 0), (100, 100)),
        text=f"ATK: {player.atk}",
        manager=manager,
        container=frame_player,
        anchors={
            'left': 'left',
            'top': 'top',
        }
    )

    label_coins_player = pygame_gui.elements.UILabel(
        relative_rect=pygame.Rect((0, 0), (100, 150)),
        text=f"Coins: {player.coins}",
        manager=manager,
        container=frame_player,
        anchors={
            'left': 'left',
            'top': 'top',
        }
    )

    frame_enemy = pygame_gui.elements.UIPanel(
        relative_rect=pygame.Rect((580, 20), (200, 200)),
        manager=manager
    )

    label_hp_enemy = pygame_gui.elements.UILabel(
        relative_rect=pygame.Rect((0, 0), (70, 25)),
        text=f"HP: {enemy.hp}/{enemy.max_hp}",
        manager=manager,
        container=frame_enemy,
        anchors={
            'left': 'left',
            'top': 'top',
        }
    )

    label_attack_enemy = pygame_gui.elements.UILabel(
        relative_rect=pygame.Rect((0, 0), (60, 75)),
        text=f"ATK: {enemy.atk}",
        manager=manager,
        container=frame_enemy,
        anchors={
            'left': 'left',
            'top': 'top',
        }
    )


    clock = pygame.time.Clock()
    running = True
    while running:
        time_delta = clock.tick(60) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame_gui.UI_BUTTON_PRESSED:
                if event.ui_element == button_menu:
                    menu()
                elif event.type == pygame_gui.UI_BUTTON_PRESSED:
                    if event.ui_element == button_start:
                        start()

            manager.process_events(event)

        manager.update(time_delta)
        window_surface.fill((30, 30, 30))
        manager.draw_ui(window_surface)
        pygame.display.update()

    pygame.quit()



def menu():

    global SCREEN

    pygame.init()
    window_surface = SCREEN
    manager = pygame_gui.UIManager((800, 600), theme_path=theme_path)


    button_battle = pygame_gui.elements.UIButton(
        relative_rect=pygame.Rect((15, 15), (150, 50)),
        text='Battle',
        manager=manager,
        anchors={'top': 'top'}
    )

    button_shop = pygame_gui.elements.UIButton(
        relative_rect=pygame.Rect((165, 15), (150, 50)),
        text='Shop',
        manager=manager,
        anchors={'top': 'top'}
    )

    button_inv = pygame_gui.elements.UIButton(
        relative_rect=pygame.Rect((315, 15), (150, 50)),
        text='Inventory',
        manager=manager,
        anchors={'top': 'top'}
    )

    button_cultivate = pygame_gui.elements.UIButton(
        relative_rect=pygame.Rect((465, 15), (150, 50)),
        text='Cultivate',
        manager=manager,
        anchors={'top': 'top'}
    )




    clock = pygame.time.Clock()
    running = True
    while running:
        time_delta = clock.tick(60) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame_gui.UI_BUTTON_PRESSED:
                if event.ui_element == button_battle:
                    battle()

            manager.process_events(event)

        manager.update(time_delta)
        window_surface.fill((30, 30, 30))
        manager.draw_ui(window_surface)
        pygame.display.update()

    pygame.quit()



menu()