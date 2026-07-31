import math
import os
import random
import json
import pygame
import pygame_gui

WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
FPS = 60
SAVE_FILE = "game_state.json"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
THEME_PATH = os.path.join(BASE_DIR, "theme.json")

BG_COLOR = (30, 30, 30)

BASE_COST = 50
COST_MULTIPLIER = 1.10
HP_MULTIPLIER = 1.35
ATK_MULTIPLIER = 1.28
COIN_MULTIPLIER = 0.5
HP_VARIANCE = 0.4
ATK_VARIANCE = 0.3
BATTLE_TICK_SECONDS = 0.01
STATUS_MESSAGE_SECONDS = 1.5


class GameState:
    MENU = "menu"
    BATTLE = "battle"
    SHOP = "shop" 
    CULTIVATE = "cultivate"
    INVENTORY = "inventory"


class Player():
    def __init__(self, max_hp: int = 100, atk: int = 10, coins: int = 0):
        self.max_hp = max_hp
        self.hp = max_hp
        self.atk = atk
        self.coins = coins
        self.attacked = False
        self.defeated = False

    def attack(self, target: 'Enemy'):
        if target.hp > self.atk:
            target.hp -= self.atk
        else:
            target.hp = 0
            target.defeated = True

    def full_heal(self):
        self.hp = self.max_hp
        self.defeated = False

    def save(self) -> dict:
        return{
            "max_hp": self.max_hp,
            "atk": self.atk,
            "coins": self.coins
        }

    @classmethod
    def load(cls, data: dict) -> "Player":
        return cls(
            max_hp=data["max_hp"],
            atk=data["atk"],
            coins=data["coins"]
        )


class Enemy():
    def __init__(self, max_hp: int, atk: int):
        self.max_hp = max_hp
        self.hp = max_hp
        self.atk = atk
        self.defeated = False

    def attack(self, target: Player):
        if target.hp > self.atk:
            target.hp -= self.atk
        else:
            target.hp = 0
            target.defeated = True
    

class GameStateData():
    def __init__(self):
        self.player = Player()
        self.enemy = Enemy(9999999999999999999999999999999999999999, 99999999999999999999999999999999999999999999999999999999999999999999999999999999999999999999999999999)
        self.custo = BASE_COST
        self.max_unlocked_tier = 1
        self.selected_tier = 1
        self.battling = False
        self.set_max = False
        self.game_state = GameState.MENU

    def save(self) -> dict:
        return{
            "player": self.player.save(),
            "custo": self.custo,
            "max_unlocked_tier": self.max_unlocked_tier,
            "selected_tier": self.selected_tier
        }

    @classmethod
    def load(cls, data: dict) -> "GameStateData":
        gs = cls()
        gs.player = Player.load(data["player"])
        gs.custo = data.get("custo", BASE_COST)
        gs.max_unlocked_tier = data.get("max_unlocked_tier", 1)
        gs.selected_tier = data.get("selected_tier", 1)
        return gs


class GameLogic:
    def __init__(self, state:GameStateData):
        self.state = state
    
    def generate_random_enemy(self) -> Enemy:
        tier = self.state.selected_tier

        hp_min = int(20 * (HP_MULTIPLIER ** tier))

        hp_max = int(hp_min * (1 + HP_VARIANCE))

        atk_min = int(3 * (ATK_MULTIPLIER ** tier))

        atk_max = int(atk_min * (1 + ATK_VARIANCE))

        enemy_hp = random.randint(hp_min, hp_max)
        enemy_atk = random.randint(atk_min, atk_max)

        return Enemy(enemy_hp, enemy_atk)

    def on_enemy_defeat(self):
        if self.state.selected_tier == self.state.max_unlocked_tier:
            self.state.max_unlocked_tier += 1
        
    def start_battle(self):
        self.state.battling = True
        self.state.player.attacked = False

    def stop_battle(self):
        self.state.battling = False

    def battle_tick(self) -> bool:

        player = self.state.player
        enemy = self.state.enemy

        if not player.attacked:
            player.attack(enemy)
            player.attacked = True
        else:
            enemy.attack(player)
            player.attacked = False

        round_over = False

        if enemy.defeated:
            player.coins += int(enemy.max_hp * COIN_MULTIPLIER)
            player.full_heal()
            self.state.enemy = self.generate_random_enemy()
            self.on_enemy_defeat()
            round_over = True
        elif player.defeated:
            player.full_heal()
            self.state.enemy = self.generate_random_enemy()
            round_over = True
        return not round_over

    def upgrade_player(self, quantity: int = 100) -> bool:

        cost = self.state.custo

        final = (1 + ((quantity / 2) / 100))

        if self.state.player.coins >= cost:
            self.state.player.max_hp = math.ceil(self.state.player.max_hp * final)
            self.state.player.atk = math.ceil(self.state.player.atk * final)

            self.state.player.coins -= cost

            self.state.player.full_heal()

            self.state.custo = int(self.state.custo * COST_MULTIPLIER)
            return True

        return False

    def upgrade_player_max(self) -> int:

        count = 0

        while self.upgrade_player():
            count += 1
        return count

    def set_tier(self, tier: int) -> int:

        tier = max(1, min(tier, self.state.max_unlocked_tier))

        self.state.selected_tier = tier

        self.state.enemy = self.generate_random_enemy()

        return tier

    def save(self):
        with open(SAVE_FILE, "w") as f:
            json.dump(self.state.save(), f, indent=2)

    def load(self) -> bool:

        if not os.path.exists(SAVE_FILE):
            return False
    
        try:

            with open(SAVE_FILE, "r") as f:

                data = json.load(f)

            loaded = GameStateData.load(data)

            self.state.player = loaded.player
            self.state.enemy = loaded.enemy
            self.state.custo = loaded.custo
            self.state.max_unlocked_tier = loaded.max_unlocked_tier
            self.state.selected_tier = loaded.selected_tier
            self.state.enemy = self.generate_random_enemy()
            
            return True
        
        except Exception as exc:

            print(f"[aviso] nao foi possivel carregar o save ({exc}); "
                  f"iniciando um jogo novo.")
            return False


class UIManager:
    def __init__(self, window_size: tuple, theme_path: str):
        self.manager = pygame_gui.UIManager(window_size, theme_path)
        self.window_size = window_size
        self.panels = {}
        self.labels = {}
        self.buttons = {}
        self.inputs = {}

    def clear_all(self) -> None:

        for panel in self.panels.values():
            panel.kill()

        for label in self.labels.values():
            label.kill()

        for button in self.buttons.values():
            button.kill()

        for input_elem in self.inputs.values():
            input_elem.kill()

        self.panels.clear()
        self.labels.clear()
        self.buttons.clear()
        self.inputs.clear()

    def create_panel(self, name: str, rect: pygame.Rect, **kwargs) -> pygame_gui.elements.UIPanel:

        panel = pygame_gui.elements.UIPanel(rect, manager=self.manager, **kwargs)

        self.panels[name] = panel

        return panel

    def create_label(self, name: str, rect: pygame.Rect, text: str, container=None, **kwargs) -> pygame_gui.elements.UILabel:

        label = pygame_gui.elements.UILabel(rect, text, manager=self.manager, container=container, **kwargs)

        self.labels[name] = label
        return label

    def create_button(self, name: str, rect: pygame.Rect, text: str, container=None, **kwargs) -> pygame_gui.elements.UIButton:

        btn = pygame_gui.elements.UIButton(rect, text, manager=self.manager, container=container, **kwargs)
        
        self.buttons[name] = btn
        return btn

    def create_text_entry(self, name: str, rect: pygame.Rect, container=None, **kwargs) -> pygame_gui.elements.UITextEntryLine:

        entry = pygame_gui.elements.UITextEntryLine(rect, manager=self.manager, container=container, **kwargs)

        self.inputs[name] = entry
        return entry

    def update_label(self, name: str, text: str) -> None:

        if name in self.labels and self.labels[name].alive():

            self.labels[name].set_text(text)

    def update_button(self, name: str, text: str) -> None:

        if name in self.buttons and self.buttons[name].alive():

            self.buttons[name].set_text(text)

    def get_text(self, name: str) -> str:

        if name in self.inputs and self.inputs[name].alive():

            return self.inputs[name].get_text()

        return ""

    def set_allowed_chars(self, name: str, chars: str) -> None:
        
        if name in self.inputs and self.inputs[name].alive():

            self.inputs[name].set_allowed_characters(chars)

    def get_button(self, name: str):

        return self.buttons.get(name)

    def process_event(self, event: pygame.event.Event) -> None:

        self.manager.process_events(event)

    def update(self, time_delta: float) -> None:

        self.manager.update(time_delta)

    def draw(self, surface: pygame.Surface) -> None:

        self.manager.draw_ui(surface)


class ScreenBuilder:
    def __init__(self, ui: UIManager, logic: GameLogic, game_ref: 'Game'):
        # __init__ runs when ScreenBuilder is created
        # ui: UIManager - the UI manager to create elements with
        # logic: GameLogic - the game logic to call methods on
        # game_ref: 'Game' - reference to main Game object (forward reference)
        #   The quotes around 'Game' mean it's a forward reference (Game not defined yet)
        
        self.ui = ui              # Store UI manager reference
        self.logic = logic        # Store GameLogic reference
        self.game = game_ref      # Store Game reference
        self.state = logic.state  # Shortcut: self.state = logic.state = Game.state = GameLogic.state
        # All four point to the SAME GameStateData object in memory

    def build_menu(self) -> None:
        # Builds the main menu screen - 4 buttons across the top
        
        # self.ui.clear_all() destroys ALL existing UI elements
        # This is needed because we're switching screens
        self.ui.clear_all()  # Remove all existing UI elements

        # Button dimensions and spacing
        btn_w, btn_h = 150, 50  # width=150, height=50
        spacing = 15  # pixels between buttons
        start_x = 15  # x position of first button

        # self.ui.create_button(name, rect, text) creates a button
        # name="btn_battle" - unique name to find it later
        # pygame.Rect(x, y, width, height) - position and size
        #   start_x=15, y=15, width=150, height=50
        # text="Battle" - what the button displays
        self.ui.create_button("btn_battle", pygame.Rect(start_x, 15, btn_w, btn_h), "Battle")
        
        # Second button: x = start_x + btn_w + spacing = 15 + 150 + 15 = 180
        self.ui.create_button("btn_shop", pygame.Rect(start_x + btn_w + spacing, 15, btn_w, btn_h), "Shop")
        
        # Third button: x = start_x + 2*(btn_w + spacing) = 15 + 2*165 = 345
        self.ui.create_button("btn_inv", pygame.Rect(start_x + 2*(btn_w + spacing), 15, btn_w, btn_h), "Inventory")
        
        # Fourth button: x = start_x + 3*(btn_w + spacing) = 15 + 3*165 = 510
        self.ui.create_button("btn_cult", pygame.Rect(start_x + 3*(btn_w + spacing), 15, btn_w, btn_h), "Cultivate")

    def build_battle(self) -> None:
        # Builds the battle screen: player/enemy stats at top, controls at bottom
        
        # Clear all existing UI elements first
        self.ui.clear_all()

        # ===== PLAYER PANEL (left side) =====
        # Create a panel (container) for player stats
        # name="panel_player" - identifier
        # pygame.Rect(20, 20, 200, 200) - x=20, y=20, width=200, height=200
        p_panel = self.ui.create_panel("panel_player", pygame.Rect(20, 20, 200, 200))
        
        # Create labels INSIDE the player panel (container=p_panel)
        # Coordinates are RELATIVE to panel's top-left (0,0 = panel's top-left)
        # Label 1: HP display
        self.ui.create_label("lbl_p_hp", pygame.Rect(10, 10, 180, 30),
                              f"HP: {self.state.player.hp}/{self.state.player.max_hp}", container=p_panel)
        #   f"..." is an f-string - inserts variables into string
        #   self.state.player.hp = current HP, self.state.player.max_hp = max HP
        # Label 2: Attack display
        self.ui.create_label("lbl_p_atk", pygame.Rect(10, 50, 180, 30),
                              f"ATK: {self.state.player.atk}", container=p_panel)
        # Label 3: Coins display
        self.ui.create_label("lbl_p_coins", pygame.Rect(10, 90, 180, 30),
                              f"Coins: {self.state.player.coins}", container=p_panel)

        # ===== ENEMY PANEL (right side) =====
        # x=580 (800-200-20), y=20, width=200, height=200
        e_panel = self.ui.create_panel("panel_enemy", pygame.Rect(580, 20, 200, 200))
        
        # Enemy HP label
        self.ui.create_label("lbl_e_hp", pygame.Rect(10, 10, 180, 30),
                              f"HP: {self.state.enemy.hp}/{self.state.enemy.max_hp}", container=e_panel)
        # Enemy ATK label
        self.ui.create_label("lbl_e_atk", pygame.Rect(10, 50, 180, 30),
                              f"ATK: {self.state.enemy.atk}", container=e_panel)

        # ===== CENTER CONTROLS =====
        center_x = WINDOW_WIDTH // 2  # 800 // 2 = 400 (integer division)

        # Start/Stop button - text depends on battle state
        # self.state.battling is True/False
        # "Stop" if battling, "Start" if not
        btn_text = "Stop" if self.state.battling else "Start"
        # Button centered: x = center_x - 75 (half of 150 width)
        self.ui.create_button("btn_start", pygame.Rect(center_x - 75, 300, 150, 50), btn_text)

        # Tier info label
        self.ui.create_label("lbl_tier_info", pygame.Rect(center_x - 100, 360, 200, 30),
                              f"Tier: {self.state.selected_tier} / Max: {self.state.max_unlocked_tier}")

        # Tier input field (text entry)
        # Rect: x=center_x-75=325, y=400, width=150, height=30
        entry = self.ui.create_text_entry("input_tier", pygame.Rect(center_x - 75, 400, 150, 30))
        # Restrict input to numbers only
        self.ui.set_allowed_chars("input_tier", "numbers")
        # Pre-fill with current tier

        # Set Tier button
        self.ui.create_button("btn_set_tier", pygame.Rect(center_x - 75, 440, 150, 30), "Set Tier")

        self.ui.create_button("btn_set_tier_max", pygame.Rect(center_x - 75, 480, 150, 30), "Set MAX:OFF")

        # Status label for feedback messages (empty initially)
        self.ui.create_label("lbl_battle_status", pygame.Rect(center_x - 150, 475, 300, 25), "")

        # Menu button
        self.ui.create_button("btn_menu", pygame.Rect(center_x - 50, 520, 100, 50), "Menu")

    def build_shop(self) -> None:
        # Builds the shop screen: 3 columns, player stats, buy buttons
        
        self.ui.clear_all()

        # Panel dimensions
        panel_w, panel_h = 200, 200  # width=200, height=200
        panel_x_start = 20  # left margin
        panel_y = 20  # top margin
        panel_spacing = 20  # space between columns

        # ===== COLUMN 0: BUY BUTTONS =====
        col0_x = panel_x_start  # x=20
        # Create panel for column 0
        col0_panel = self.ui.create_panel("panel_shop_col0", pygame.Rect(col0_x, panel_y, panel_w, panel_h))
        
        # Title label inside column 0 panel
        self.ui.create_label("lbl_shop_title", pygame.Rect(10, 50, 180, 30),
                              "Buy max hp and attack", container=col0_panel)
        
        # Buy button - shows current cost
        # int(self.state.custo) converts cost to integer (it's already int but safe)
        self.ui.create_button("btn_buy", pygame.Rect(10, 90, 180, 40),
                               f"{int(self.state.custo)}", container=col0_panel)
        
        # Buy max button
        self.ui.create_button("btn_buy_max", pygame.Rect(10, 140, 180, 40),
                               "Buy max", container=col0_panel)

        # ===== COLUMN 1: EMPTY PLACEHOLDER =====
        col1_x = panel_x_start + panel_w + panel_spacing  # 20 + 200 + 20 = 240
        self.ui.create_panel("panel_shop_col1", pygame.Rect(col1_x, panel_y, panel_w, panel_h))

        # ===== COLUMN 2: EMPTY PLACEHOLDER =====
        col2_x = panel_x_start + 2 * (panel_w + panel_spacing)  # 20 + 2*220 = 460
        self.ui.create_panel("panel_shop_col2", pygame.Rect(col2_x, panel_y, panel_w, panel_h))

        # ===== PLAYER STATS PANEL =====
        # Below the columns
        player_panel = self.ui.create_panel("panel_shop_player", pygame.Rect(20, 250, 200, 150))
        
        # Max HP label
        self.ui.create_label("lbl_shop_hp", pygame.Rect(10, 10, 180, 30),
                              f"Max HP: {self.state.player.max_hp}", container=player_panel)
        # ATK label
        self.ui.create_label("lbl_shop_atk", pygame.Rect(10, 50, 180, 30),
                              f"ATK: {self.state.player.atk}", container=player_panel)
        # Coins label
        self.ui.create_label("lbl_shop_coins", pygame.Rect(10, 90, 180, 30),
                              f"Coins: {self.state.player.coins}", container=player_panel)

        # Status label for feedback (empty initially)
        self.ui.create_label("lbl_shop_status", pygame.Rect(20, 410, 400, 25), "")

        # Back to Menu button - centered horizontally
        center_x = WINDOW_WIDTH // 2  # 400
        self.ui.create_button("btn_shop_back", pygame.Rect(center_x - 100, 450, 200, 50), "Back to Menu")

    def build_cultivate(self) -> None:
        # Builds the cultivate screen (placeholder - not implemented yet)
        
        self.ui.clear_all()
        center_x = WINDOW_WIDTH // 2  # 400
        
        # Title label
        self.ui.create_label("lbl_cult_title", pygame.Rect(center_x - 150, 100, 300, 50), "Cultivation")
        
        # Coming soon label
        self.ui.create_label("lbl_cult_soon", pygame.Rect(center_x - 150, 160, 300, 30), "Coming soon...")
        
        # Back button
        self.ui.create_button("btn_cult_back", pygame.Rect(center_x - 100, 220, 200, 50), "Back to Menu")

    def build_inventory(self) -> None:
        # Builds the inventory screen (placeholder - not implemented yet)
        
        self.ui.clear_all()
        center_x = WINDOW_WIDTH // 2  # 400
        
        self.ui.create_label("lbl_inv_title", pygame.Rect(center_x - 150, 100, 300, 50), "Inventory")
        self.ui.create_label("lbl_inv_soon", pygame.Rect(center_x - 150, 160, 300, 30), "Coming soon...")
        self.ui.create_button("btn_inv_back", pygame.Rect(center_x - 100, 220, 200, 50), "Back to Menu")

    def update_battle_stats(self) -> None:
        # Updates all battle screen labels with current player/enemy stats
        # Called every frame during battle to keep UI in sync with game state
        
        # Player HP label: "HP: current/max"
        # self.state.player.hp = current HP, self.state.player.max_hp = max HP
        self.ui.update_label("lbl_p_hp", f"HP: {self.state.player.hp}/{self.state.player.max_hp}")
        
        # Player ATK label
        self.ui.update_label("lbl_p_atk", f"ATK: {self.state.player.atk}")
        
        # Player coins label
        self.ui.update_label("lbl_p_coins", f"Coins: {self.state.player.coins}")
        
        # Enemy HP label
        self.ui.update_label("lbl_e_hp", f"HP: {self.state.enemy.hp}/{self.state.enemy.max_hp}")
        
        # Enemy ATK label
        self.ui.update_label("lbl_e_atk", f"ATK: {self.state.enemy.atk}")
        
        # Update Start/Stop button text based on battle state
        # self.state.battling is True when auto-battle is running
        btn_text = "Stop" if self.state.battling else "Start"
        self.ui.update_button("btn_start", btn_text)

        btn_text = "Set MAX:ON" if self.state.set_max else "Set MAX:OFF"
        self.ui.update_button("btn_set_tier_max", btn_text)
        
        # Update tier info display
        self.ui.update_label("lbl_tier_info", f"Tier: {self.state.selected_tier} / Max: {self.state.max_unlocked_tier}")

    def update_shop_stats(self) -> None:
        # Updates all shop screen labels with current player stats and upgrade cost
        
        self.ui.update_label("lbl_shop_hp", f"Max HP: {self.state.player.max_hp}")
        self.ui.update_label("lbl_shop_atk", f"ATK: {self.state.player.atk}")
        self.ui.update_label("lbl_shop_coins", f"Coins: {self.state.player.coins}")
        # Update buy button to show current cost
        self.ui.update_button("btn_buy", f"{int(self.state.custo)}")

    def set_battle_status(self, text: str) -> None:
        # Shows a temporary status message on the battle screen
        # text: str - message to display like "Invalid tier!" or "Tier max: 3."
        
        # Calls UIManager.update_label to set the text of lbl_battle_status
        self.ui.update_label("lbl_battle_status", text)

    def set_shop_status(self, text: str) -> None:
        # Shows a temporary status message on the shop screen
        # text: str - message to display like "Moedas insuficientes!"
        
        self.ui.update_label("lbl_shop_status", text)

    def build_current(self) -> None:
        # Builds the appropriate screen based on current game_state
        # self.state.game_state is a string like "menu", "battle", "shop", etc.
        
        # Dictionary mapping game state strings to builder methods
        builders = {
            GameState.MENU: self.build_menu,        # "menu" -> build_menu()
            GameState.BATTLE: self.build_battle,    # "battle" -> build_battle()
            GameState.SHOP: self.build_shop,        # "shop" -> build_shop()
            GameState.CULTIVATE: self.build_cultivate,  # "cultivate" -> build_cultivate()
            GameState.INVENTORY: self.build_inventory,  # "inventory" -> build_inventory()
        }
        
        # builders.get(key, default) returns the method for key, or default if not found
        # self.state.game_state is the key (e.g. "battle")
        # builders.get returns the corresponding method (e.g. self.build_battle)
        # The () at the end CALLS the method
        builders.get(self.state.game_state, self.build_menu)()

    def update_current(self) -> None:
        # Updates dynamic elements on the current screen
        # Only battle and shop screens have dynamic elements that change
        
        updaters = {
            GameState.BATTLE: self.update_battle_stats,  # "battle" -> update_battle_stats()
            GameState.SHOP: self.update_shop_stats,      # "shop" -> update_shop_stats()
        }
        
        # Check if current game_state has an updater
        # if self.state.game_state in updaters:
        #   "in" checks if the key exists in the dictionary
        #   Returns True if game_state is "battle" or "shop"
        if self.state.game_state in updaters:
            # Get the updater method and CALL it with ()
            updaters[self.state.game_state]()


class Game:
    def __init__(self):
        # pygame.init() initializes ALL pygame modules (display, sound, keyboard, mouse, etc.)
        # Must be called before using any other pygame functions
        pygame.init()
        
        # pygame.display.set_caption() sets the window title bar text
        pygame.display.set_caption("Idle RPG - pygame_gui Edition")
        
        # pygame.display.set_mode() creates the game window
        # (WINDOW_WIDTH, WINDOW_HEIGHT) = (800, 600) - tuple of width, height
        # Returns a pygame.Surface object representing the screen
        # We store it in self.screen to draw on later
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        
        # pygame.time.Clock() creates a clock object for controlling frame rate
        # We use it to limit FPS and get time_delta each frame
        self.clock = pygame.time.Clock()
        
        # self.running is a boolean flag - True means keep running the game loop
        # Set to False when user quits to exit the loop
        self.running = True

        # Create the core game objects:
        # self.state = GameStateData() - creates NEW GameStateData with default values
        #   This is the SINGLE source of truth for all game data
        self.state = GameStateData()
        
        # self.logic = GameLogic(self.state) - creates GameLogic with reference to state
        #   GameLogic reads/writes self.state to implement game mechanics
        self.logic = GameLogic(self.state)
        
        # self.ui = UIManager(...) - creates UI manager with window size and theme
        self.ui = UIManager((WINDOW_WIDTH, WINDOW_HEIGHT), THEME_PATH)
        
        # self.builder = ScreenBuilder(...) - creates screen builder
        #   Passes ui, logic, and self (Game reference) to builder
        self.builder = ScreenBuilder(self.ui, self.logic, self)

        # battle_tick_accumulator accumulates time between battle ticks
        # Instead of using pygame.time.get_ticks() (absolute time),
        # we add time_delta (time since last frame) each frame
        # When it reaches BATTLE_TICK_SECONDS (0.1), we run a battle tick
        self.battle_tick_accumulator = 0

        # Status message timer - counts down from STATUS_MESSAGE_SECONDS (1.5)
        self.status_timer = 0.0
        # Which screen the status message belongs to: "battle" or "shop"
        self.status_target = None

        # Try to load saved game data from file
        self.logic.load()
        # Build the initial screen (menu by default)
        self.builder.build_current()

    # -------------------------------------------------------------------
    # Event handling
    # -------------------------------------------------------------------
    def handle_events(self) -> None:
        # pygame.event.get() returns a LIST of all events since last call
        # Events include: QUIT, KEYDOWN, KEYUP, MOUSEBUTTONDOWN, UI_BUTTON_PRESSED, etc.
        # We loop through each event with "for event in ..."
        for event in pygame.event.get():
            # event.type tells us what KIND of event it is
            # pygame.QUIT is the event when user clicks window X button
            if event.type == pygame.QUIT:
                self.running = False  # Set flag to exit game loop

            # pygame_gui.UI_BUTTON_PRESSED - fired when a UIButton is clicked
            # event.ui_element is the actual UIButton that was pressed
            elif event.type == pygame_gui.UI_BUTTON_PRESSED:
                self.handle_button(event.ui_element)  # Pass the button to handler

            # pygame_gui.UI_TEXT_ENTRY_FINISHED - fired when user presses ENTER in text input
            # event.ui_element is the UITextEntryLine that was finished
            elif event.type == pygame_gui.UI_TEXT_ENTRY_FINISHED:
                self.handle_text_entry(event.ui_element)  # Pass input field to handler

            # ALWAYS pass event to UI manager so it can handle UI-specific events
            # (hover effects, tooltips, focus, etc.)
            self.ui.process_event(event)

    def handle_button(self, element: pygame_gui.elements.UIButton) -> None:
        # Handle button clicks by checking WHICH button was pressed
        # element: the UIButton object that was clicked (passed from handle_events)
        
        # self.ui.get_button(name) retrieves a button from the buttons dictionary
        # We compare element (the clicked button) to each known button
        
        # ===== MENU BUTTONS =====
        if element == self.ui.get_button("btn_battle"):
            # Switch to battle screen
            self.state.game_state = GameState.BATTLE  # "battle" string
            self.builder.build_current()  # Rebuild UI for new screen

        elif element == self.ui.get_button("btn_shop"):
            # Switch to shop screen
            self.state.game_state = GameState.SHOP  # "shop"
            self.builder.build_current()

        elif element == self.ui.get_button("btn_inv"):
            # Switch to inventory screen
            self.state.game_state = GameState.INVENTORY  # "inventory"
            self.builder.build_current()

        elif element == self.ui.get_button("btn_cult"):
            # Switch to cultivate screen
            self.state.game_state = GameState.CULTIVATE  # "cultivate"
            self.builder.build_current()

        # ===== BATTLE SCREEN BUTTONS =====
        elif element == self.ui.get_button("btn_start"):
            # Toggle auto-battle ON/OFF
            if self.state.battling:
                # Currently battling - STOP it
                self.logic.stop_battle()  # Sets self.state.battling = False
            else:
                # Currently stopped - START it
                self.logic.start_battle()  # Sets self.state.battling = True
                self.battle_tick_accumulator = 0.0  # Reset tick timer
            # Update button text (Start/Stop)
            self.builder.update_current()

        elif element == self.ui.get_button("btn_menu"):
            # Return to main menu from battle screen
            self.state.game_state = GameState.MENU  # "menu"
            self.builder.build_current()

        elif element == self.ui.get_button("btn_set_tier"):
            # Apply tier from input field
            self._apply_tier_input()

        elif element == self.ui.get_button("btn_set_tier_max"):
            if self.state.set_max == False:
                self.state.set_max = True
            else:
                self.state.set_max = False

        # ===== SHOP BUTTONS =====
        elif element == self.ui.get_button("btn_buy"):
            # Buy ONE upgrade
            # logic.upgrade_player() returns True if successful, False if not enough coins
            if self.logic.upgrade_player():
                self.builder.update_current()  # Refresh UI with new stats
                self.logic.save()  # Save game after purchase
            else:
                # Not enough coins - show feedback
                self._show_status("shop", "Moedas insuficientes!")

        elif element == self.ui.get_button("btn_buy_max"):
            # Buy as many upgrades as possible
            count = self.logic.upgrade_player_max()  # Returns number bought
            if count > 0:
                self.builder.update_current()
                self.logic.save()
            else:
                self._show_status("shop", "Moedas insuficientes!")

        # ===== BACK BUTTONS =====
        elif element == self.ui.get_button("btn_shop_back"):
            self.state.game_state = GameState.MENU
            self.builder.build_current()

        elif element == self.ui.get_button("btn_cult_back"):
            self.state.game_state = GameState.MENU
            self.builder.build_current()

        elif element == self.ui.get_button("btn_inv_back"):
            self.state.game_state = GameState.MENU
            self.builder.build_current()

    def handle_text_entry(self, element: pygame_gui.elements.UITextEntryLine) -> None:
        # Handle pressing ENTER in a text entry field
        # element: the UITextEntryLine that triggered the event
        
        # self.ui.inputs.get("input_tier") gets the tier input field from inputs dict
        # .get() returns the object or None if not found
        # We check if the clicked element IS the tier input field
        if element == self.ui.inputs.get("input_tier"):
            self._apply_tier_input()

    def _apply_tier_input(self) -> None:
        # Item 6 (DRY): used by both "Set Tier" button and Enter key in text field,
        # so validation logic isn't duplicated.

        #dicioei o bool de setar max
        
        # Get text from tier input field
        # self.ui.get_text("input_tier") calls UIManager.get_text()
        # Returns the text string typed by player, or "" if empty
        tier_text = self.ui.get_text("input_tier")
        
        # Check if tier_text is empty (falsy)
        # In Python, empty string "" is False, non-empty string is True
        # if not tier_text: means "if tier_text is empty"
        if not tier_text:
            # Empty input - use max unlocked tier as default
            requested = self.state.max_unlocked_tier
        else:
            # Try to convert text to integer
            try:
                # int() converts string to integer: "5" -> 5
                # Raises ValueError if text is not a valid number (e.g. "abc")
                requested = int(tier_text)
            except ValueError:
                # ValueError raised - invalid number
                # Show error message on battle screen
                self._show_status("battle", "Digite um numero valido.")
                return  # Exit function early
        

        # logic.set_tier(requested) clamps tier to valid range and applies it
        # Returns the tier that was actually applied (may differ from requested)
        applied = self.logic.set_tier(requested)
        
        # Rebuild battle screen to show new enemy and updated labels
        self.builder.build_current()
        
        # If applied tier differs from requested, show feedback
        if applied != requested:
            self._show_status("battle", f"Tier maximo disponivel: {applied}.")

    def _show_status(self, target: str, text: str) -> None:
        # Show a temporary status message on a specific screen
        # target: "battle" or "shop" - which screen to show message on
        # text: the message string to display
        
        self.status_target = target  # Store which screen
        self.status_timer = STATUS_MESSAGE_SECONDS  # Reset timer to 1.5 seconds
        
        # Only show message if we're currently ON that screen
        # self.state.game_state is current screen ("battle", "shop", etc.)
        # GameState.BATTLE is "battle" string, GameState.SHOP is "shop"
        if target == "battle" and self.state.game_state == GameState.BATTLE:
            self.builder.set_battle_status(text)  # Update battle status label
        elif target == "shop" and self.state.game_state == GameState.SHOP:
            self.builder.set_shop_status(text)  # Update shop status label

    def _update_status_message(self, time_delta: float) -> None:
        # Counts down and auto-hides status messages after their display time
        # time_delta: seconds since last frame (e.g. 0.016 at 60 FPS)
        
        # If timer already at or below 0, nothing to do
        if self.status_timer <= 0:
            return
        
        # Subtract time_delta from timer
        # Each frame, timer decreases by ~0.016 seconds
        self.status_timer -= time_delta
        
        # Check if timer expired (reached 0 or below)
        if self.status_timer <= 0:
            # Timer expired - clear the message on the appropriate screen
            if self.status_target == "battle" and self.state.game_state == GameState.BATTLE:
                self.builder.set_battle_status("")  # Empty string clears message
            elif self.status_target == "shop" and self.state.game_state == GameState.SHOP:
                self.builder.set_shop_status("")
            self.status_target = None  # Clear target

    # -------------------------------------------------------------------
    # Update / battle loop
    # -------------------------------------------------------------------
    def update_battle(self, time_delta: float) -> None:
        # Runs battle logic if auto-battle is active
        # time_delta: seconds since last frame
        
        # If not battling, exit immediately
        if not self.state.battling:
            return

        # Add time_delta to accumulator
        # battle_tick_accumulator tracks total time since last battle tick
        self.battle_tick_accumulator += time_delta
        
        # Check if enough time has passed for a battle tick (0.1 seconds)
        if self.battle_tick_accumulator >= BATTLE_TICK_SECONDS:
            # Subtract tick interval (keeps remainder for next tick)
            self.battle_tick_accumulator -= BATTLE_TICK_SECONDS

            # ========================================================================
            # BUG FIX (Item 9): AUTO-BATTLE CONTINUATION
            # ========================================================================
            # THE BUG: battle_tick() returns False when a ROUND ends (enemy/player dies)
            # Old code did: if not self.logic.battle_tick(): self.state.battling = False
            # This stopped auto-battle after EVERY round!
            # Player had to click Start again for each new enemy.
            # 
            # THE FIX: Just call battle_tick() and IGNORE its return value.
            # battle_tick() handles spawning new enemies internally.
            # Auto-battle only stops when player clicks Stop button.
            # ========================================================================
            
            # Run one battle tick (player attacks, or enemy attacks)
            self.logic.battle_tick()
            # Update UI with new HP values, etc.
            self.builder.update_current()
            # Save game after each tick
            self.logic.save()

    def update(self, time_delta: float) -> None:
        # Main update function called every frame
        # time_delta: seconds since last frame
        
        # 1. Update UI manager (animations, tooltips, etc.)
        self.ui.update(time_delta)
        # 2. Update battle logic (if auto-battle active)
        self.update_battle(time_delta)
        # 3. Update status message timers
        self._update_status_message(time_delta)

        if self.state.set_max and self.state.selected_tier != self.state.max_unlocked_tier:
            self.logic.set_tier(self.state.max_unlocked_tier)
            self.builder.update_current()

    # -------------------------------------------------------------------
    # Draw / main loop
    # -------------------------------------------------------------------
    def draw(self) -> None:
        # Renders one frame: clear screen, draw UI, flip display
        
        # self.screen.fill(BG_COLOR) fills entire screen with background color
        # BG_COLOR = (30, 30, 30) - dark gray
        # This clears the previous frame
        self.screen.fill(BG_COLOR)
        
        # self.ui.draw(self.screen) draws all UI elements onto the screen surface
        # Panels, labels, buttons, text inputs - in correct layer order
        self.ui.draw(self.screen)
        
        # pygame.display.flip() updates the FULL display to show what we drew
        # Double buffering: we draw to back buffer, flip shows it
        pygame.display.flip()

    def run(self) -> None:
        # Main game loop - runs until self.running becomes False
        
        # while self.running: loops continuously while running is True
        while self.running:
            # self.clock.tick(FPS) limits frame rate to FPS (60)
            # Returns milliseconds since last call
            # / 1000.0 converts milliseconds to SECONDS (float)
            # time_delta = 0.016... at 60 FPS
            time_delta = self.clock.tick(FPS) / 1000.0
            
            # 1. Handle input events (quit, button clicks, text input)
            self.handle_events()
            # 2. Update game state (battle, UI animations, timers)
            self.update(time_delta)
            # 3. Draw everything to screen
            self.draw()

        # Loop exited (self.running = False)
        # Save game before quitting
        self.logic.save()
        # pygame.quit() uninitializes all pygame modules
        pygame.quit()


# =============================================================================
# ENTRY POINT
# Program starts here when the script is run directly
# =============================================================================

def main():
    # Create Game instance (runs __init__ which sets up everything)
    game = Game()
    # Start the main game loop
    game.run()


# __name__ is a special Python variable
# When script is RUN directly: __name__ == "__main__"
# When script is IMPORTED: __name__ == "refactor" (module name)
# This check prevents main() from running on import
if __name__ == "__main__":
    main()