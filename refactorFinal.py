"""
Idle RPG - pygame_gui Edition (versao corrigida)
Migrado de customtkinter (restart.py) para pygame_gui.

=====================================================================
CHANGELOG / EXPLICACAO DAS CORRECOES (pra colocar no seu manual)
=====================================================================

1) [AMBIENTE - causa mais provavel do "Start nao faz nada"]
   pygame_gui depende do pacote "pygame-ce" (fork da comunidade), NAO
   do pacote "pygame" classico. Os dois se instalam sob o MESMO nome
   de modulo ("pygame"), entao se voce (ou algum tutorial) instalar
   `pip install pygame` em algum momento junto com `pygame_gui`, os
   arquivos dos dois pacotes se misturam no site-packages.
   Resultado tipico: nada trava com erro visivel, mas o UIManager
   passa a gerar/objetos comparar com valores de UI_BUTTON_PRESSED
   que nao batem mais direito com o que a instalacao misturada retorna
   -> cliques "somem" sem excecao nenhuma.
   Reproduzi isso: `pip install pygame pygame_gui` quebrou com
   `ImportError: cannot import name 'DIRECTION_LTR' from 'pygame'`.
   FIX: usar so pygame-ce (arquivo requirements.txt em anexo).

2) [BUG REAL] Botao "Buy" na loja nao dava nenhum feedback quando o
   jogador nao tinha moedas suficientes. upgrade_player() retornava
   False e a funcao simplesmente saia sem atualizar nada -> visualmente
   IDENTICO a um botao quebrado. Mesmo padrao do problema do Start.
   FIX: label de status temporaria mostrando "Moedas insuficientes!".

3) [MELHORIA] Logica de tick de batalha usava pygame.time.get_ticks()
   (relogio absoluto do SO) desconectado do time_delta que o resto do
   jogo usa. Funciona, mas mistura duas fontes de tempo diferentes,
   o que dificulta debug/testes determinsticos. Troquei para acumular
   o proprio time_delta recebido em update(), como o resto do jogo ja
   faz com o UIManager.

4) [BUG MENOR] Player.defeated era setado dentro de Enemy.attack(),
   mas o battle_tick() nunca checava esse campo -- checava player.hp
   <= 0 direto. Duas fontes de verdade pra mesma coisa. Unifiquei pra
   usar so player.defeated (simetrico com o que ja se fazia pro
   enemy.defeated).

5) [MELHORIA UX] Campo de tier na tela de batalha comecava vazio.
   Agora vem pre-preenchido com o tier atual, e o texto e' revalidado
   contra max_unlocked_tier antes de aplicar (clamp), com feedback
   quando o valor digitado for invalido.

6) [DRY] "Set Tier" (botao) e Enter no campo de texto duplicavam a
   mesma logica de leitura+validacao+aplicacao do tier. Extrai pra um
   metodo unico (_apply_tier_input) usado nos dois lugares -- evita
   dessincronia futura entre os dois caminhos.

7) [ROBUSTEZ] load() so pegava JSONDecodeError/KeyError. Qualquer
   outro erro (ex.: save corrompido de versao antiga faltando um
   campo novo, permissao de arquivo, etc.) derrubava o jogo no
   __init__. Agora qualquer excecao no load cai pro estado padrao
   e imprime um aviso no console, em vez de crashar o jogo inteiro.

Toda a arquitetura (state machine, separacao Player/Enemy/GameLogic/
UIManager/ScreenBuilder) foi mantida como estava -- estava bem feita,
so tinha esses pontos.
=====================================================================
"""

import os          # Module for operating system functions like file paths
import random      # Module for generating random numbers
import json        # Module for reading/writing JSON data files
import pygame      # Main pygame library for graphics, sound, input handling
import pygame_gui  # Extension library that adds UI elements (buttons, labels, etc.) on top of pygame

# =============================================================================
# CONFIGURATION & CONSTANTS
# These are fixed values used throughout the game that don't change during play
# =============================================================================

WINDOW_WIDTH = 800          # Width of the game window in pixels
WINDOW_HEIGHT = 600         # Height of the game window in pixels
FPS = 60                    # Target frames per second (how many times per second the game updates)
SAVE_FILE = "game_state.json"  # Name of the file where game progress is saved

BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # Folder where this script lives
THEME_PATH = os.path.join(BASE_DIR, "theme.json")      # Full path to the UI theme file

BG_COLOR = (30, 30, 30)     # Background color as RGB (dark gray)

BASE_COST = 50              # Starting cost to upgrade the player
COST_MULTIPLIER = 1.10      # Cost increases by 10% each upgrade
HP_MULTIPLIER = 1.35        # Enemy HP scales by 35% per tier
ATK_MULTIPLIER = 1.28       # Enemy attack scales by 28% per tier
COIN_MULTIPLIER = 0.5       # Coins earned = enemy max HP * 0.5
HP_VARIANCE = 0.4           # Enemy HP can vary by +/- 40%
ATK_VARIANCE = 0.3          # Enemy attack can vary by +/- 30%
BATTLE_TICK_SECONDS = 0.1   # Time between battle ticks (0.1 seconds = 10 ticks per second)
STATUS_MESSAGE_SECONDS = 1.5  # How long status messages like "Not enough coins!" stay visible


class GameState:
    # This class holds string CONSTANTS representing each game screen/state
    # Using a class with constants prevents typos (e.g. "men" vs "menu")
    # These strings are used throughout the code to track current screen
    MENU = "menu"          # Main menu screen
    BATTLE = "battle"      # Battle screen
    SHOP = "shop"          # Shop screen
    CULTIVATE = "cultivate"  # Cultivation screen (placeholder)
    INVENTORY = "inventory"  # Inventory screen (placeholder)

# =============================================================================
# GAME DATA MODELS
# =============================================================================

# =============================================================================
# GAME DATA MODELS
# These classes define the data structures for Player, Enemy, and saved game state
# =============================================================================


class Player:
    def __init__(self, max_hp: int = 100, atk: int = 10, coins: int = 0):
        self.max_hp = max_hp          # Maximum health points
        self.hp = max_hp              # Current health points (starts at max)
        self.atk = atk                # Attack power
        self.coins = coins            # Currency for upgrades
        self.attacked = False         # Tracks whose turn it is in battle (False = enemy's turn next)
        self.defeated = False         # True when player HP reaches 0

    def attack(self, target: 'Enemy') -> None:
        # Player attacks the target enemy
        # target: the Enemy object being attacked
        # -> None means this method returns nothing
        
        # Check if enemy survives the attack
        # target.hp = enemy's current HP
        # self.atk = player's attack power
        # If enemy HP > player ATK, enemy survives with reduced HP
        if target.hp > self.atk:
            target.hp -= self.atk  # Subtract player ATK from enemy HP
        else:
            # Enemy HP <= player ATK - enemy is DEFEATED
            target.hp = 0  # Set HP to 0 (can't go negative)
            target.defeated = True  # Mark enemy as defeated
            # This triggers rewards in GameLogic.battle_tick()

    def heal_full(self) -> None:
        # Restore player to full health and clear defeated status
        # self.hp = current HP, self.max_hp = maximum HP
        # Setting hp = max_hp restores to full health
        self.hp = self.max_hp
        # defeated = False clears the defeated flag
        self.defeated = False

    def to_dict(self) -> dict:
        # Convert player data to a dictionary for saving to JSON
        # -> dict means this method returns a dictionary
        # JSON can only save basic types: dict, list, str, int, float, bool, None
        # Custom objects like Player must be converted to dict first
        return {
            "max_hp": self.max_hp,        # Integer: maximum health
            "hp": self.hp,                # Integer: current health
            "atk": self.atk,              # Integer: attack power
            "coins": self.coins,          # Integer: currency amount
            "attacked": self.attacked,    # Boolean: whose turn next (False=player's turn)
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Player':
        # @classmethod means this belongs to the CLASS, not an instance
        # Can be called as Player.from_dict(data) without creating Player first
        # cls refers to the Player class itself
        # data: dict - the dictionary loaded from JSON
        # -> 'Player' - returns a NEW Player instance
        
        # cls(data["max_hp"], data["atk"], data["coins"]) creates new Player
        # This calls Player.__init__(max_hp, atk, coins)
        # data["max_hp"] etc. gets values from the loaded dictionary
        p = cls(data["max_hp"], data["atk"], data["coins"])
        
        # data.get(key, default) safely gets value with fallback
        # If "hp" key missing, use data["max_hp"] as default (full health)
        p.hp = data.get("hp", data["max_hp"])
        # If "attacked" missing, default to False
        p.attacked = data.get("attacked", False)
        
        return p  # Return the populated Player object


# =============================================================================
# ENEMY CLASS
# Represents an enemy the player fights
# =============================================================================


class Enemy:
    def __init__(self, max_hp: int, atk: int):
        self.max_hp = max_hp          # Maximum health points
        self.hp = max_hp              # Current health points (starts at max)
        self.atk = atk                # Attack power
        self.defeated = False         # True when enemy HP reaches 0

    def attack(self, target: Player) -> None:
        # Enemy attacks the target player
        # target: the Player object being attacked
        
        # Check if player survives the attack
        # target.hp = player's current HP
        # self.atk = enemy's attack power
        # If player HP > enemy ATK, player survives with reduced HP
        if target.hp > self.atk:
            target.hp -= self.atk  # Subtract enemy ATK from player HP
        else:
            # Player HP <= enemy ATK - player is DEFEATED
            target.hp = 0  # Set HP to 0
            target.defeated = True  # Mark player as defeated
            # This triggers player heal/respawn in GameLogic.battle_tick()

    def to_dict(self) -> dict:
        # Convert enemy data to a dictionary for saving to JSON
        # -> dict means this method returns a dictionary
        # JSON can only save basic types, not custom objects
        return {
            "max_hp": self.max_hp,        # Integer: maximum health
            "hp": self.hp,                # Integer: current health
            "atk": self.atk,              # Integer: attack power
            "defeated": self.defeated,    # Boolean: True if enemy died
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Enemy':
        # @classmethod - belongs to class, not instance
        # cls is the Enemy class
        # data: dict - loaded from JSON
        # -> 'Enemy' - returns new Enemy instance
        
        # cls(data["max_hp"], data["atk"]) calls Enemy.__init__(max_hp, atk)
        e = cls(data["max_hp"], data["atk"])
        
        # data.get("hp", data["max_hp"]) - use saved HP or default to max
        e.hp = data.get("hp", data["max_hp"])
        # data.get("defeated", False) - default to False if missing
        e.defeated = data.get("defeated", False)
        
        return e  # Return populated Enemy object


# =============================================================================
# GAME STATE DATA CONTAINER
# Holds all the data that needs to be saved/loaded for a game session
# =============================================================================


class GameStateData:
    def __init__(self):
        # self.player = Player() creates a NEW Player object by calling the Player class constructor
        # This Player() call runs the __init__ method inside the Player class (line 115)
        # which sets max_hp=100, hp=100, atk=10, coins=0, attacked=False, defeated=False
        # The resulting Player OBJECT is stored in self.player so we can access it later
        self.player = Player()              # Player character data - creates new Player with default stats
        # self.enemy = Enemy(90, 9) creates a NEW Enemy object by calling Enemy constructor
        # Enemy.__init__(self, max_hp, atk) runs with max_hp=90, atk=9
        # This sets enemy.max_hp=90, enemy.hp=90, enemy.atk=9, enemy.defeated=False
        self.enemy = Enemy(90, 9)           # Current enemy data - creates new Enemy with 90 HP and 9 ATK
        # BASE_COST is a constant defined at line 85 with value 50
        # self.custo stores the current upgrade cost which increases each purchase
        self.custo = BASE_COST              # Current cost to upgrade (increases each purchase) - starts at 50
        # max_unlocked_tier tracks highest tier player has beaten
        self.max_unlocked_tier = 1          # Highest enemy tier player has unlocked - starts at tier 1
        # selected_tier is which tier the player chose for battle
        self.selected_tier = 1              # Currently selected enemy tier for battle - starts at tier 1
        # battling is a boolean flag (True/False) for auto-battle state
        self.battling = False               # True when auto-battle is running - starts False (stopped)
        # game_state tracks which screen we're on (MENU, BATTLE, SHOP, etc.)
        self.game_state = GameState.MENU    # Current screen - starts at MENU ("menu" string)

    def to_dict(self) -> dict:
        # This method converts ALL game state data into a Python dictionary
        # The -> dict part is a type hint saying this function RETURNS a dictionary
        # We need this because JSON can only save basic types (dict, list, str, int, float, bool, None)
        # It cannot save custom objects like Player or Enemy directly
        # So we convert everything to a dictionary first, then json.dump() saves it to file
        return {
            # self.player.to_dict() calls the to_dict method on the Player OBJECT
            # That method (line 136) returns a dict with player's max_hp, hp, atk, coins, attacked
            "player": self.player.to_dict(),
            # self.enemy.to_dict() calls the to_dict method on the Enemy OBJECT
            # That method (line 176) returns a dict with enemy's max_hp, hp, atk, defeated
            "enemy": self.enemy.to_dict(),
            # self.custo is just an integer, we can put it directly in the dict
            "custo": self.custo,
            # self.max_unlocked_tier is an integer
            "max_unlocked_tier": self.max_unlocked_tier,
            # self.selected_tier is an integer
            "selected_tier": self.selected_tier,
            # self.battling is a boolean (True/False)
            "battling": self.battling,
            # self.game_state is a string like "menu", "battle", "shop"
            "game_state": self.game_state,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'GameStateData':
        # @classmethod means this method belongs to the CLASS, not an instance
        # It can be called as GameStateData.from_dict(data) without creating an object first
        # cls refers to the class itself (GameStateData)
        # data: dict is a type hint saying the parameter 'data' should be a dictionary
        # -> 'GameStateData' means this returns a NEW GameStateData object
        # This is a FACTORY METHOD - it creates and returns a new instance
        
        # gs = cls() creates a NEW empty GameStateData object by calling __init__
        # This runs the __init__ method above, setting all default values
        gs = cls()
        # data["player"] gets the player dictionary from the loaded JSON data
        # Player.from_dict() is a classmethod on Player class (line 146) that creates a Player from that dict
        # The result is stored in gs.player, REPLACING the default Player created by __init__
        gs.player = Player.from_dict(data["player"])
        # Same for enemy - Enemy.from_dict(data["enemy"]) creates Enemy from saved data
        gs.enemy = Enemy.from_dict(data["enemy"])
        # data.get("custo", BASE_COST) safely gets the value with a fallback
        # If "custo" key exists in data, use it. If not, use BASE_COST (50) as default
        # This prevents crashes if save file is from older version missing this field
        gs.custo = data.get("custo", BASE_COST)
        # Same pattern for max_unlocked_tier, defaulting to 1 if missing
        gs.max_unlocked_tier = data.get("max_unlocked_tier", 1)
        # Same for selected_tier, defaulting to 1
        gs.selected_tier = data.get("selected_tier", 1)
        # Same for battling, defaulting to False
        gs.battling = data.get("battling", False)
        # Same for game_state, defaulting to GameState.MENU ("menu")
        gs.game_state = data.get("game_state", GameState.MENU)
        # Return the fully populated GameStateData object
        return gs


# =============================================================================
# GAME LOGIC
# Contains all the game mechanics and rules (separate from UI and data)
# =============================================================================


class GameLogic:
    def __init__(self, state: GameStateData):
        # __init__ is the CONSTRUCTOR - runs automatically when you create GameLogic(...)
        # state: GameStateData is a type hint saying the parameter must be a GameStateData object
        # self.state = state stores the reference to the GameStateData object
        # This is a REFERENCE (pointer), not a copy - both GameLogic and Game share the SAME state object
        self.state = state    # Reference to the shared game state data

    def create_random_enemy(self) -> Enemy:
        # This method generates a NEW enemy with random stats based on current tier
        # -> Enemy is a type hint saying this method RETURNS an Enemy object
        
        # Get the currently selected tier from game state (1, 2, 3, etc.)
        tier = self.state.selected_tier
        
        # Calculate MINIMUM HP for this tier:
        # HP_MULTIPLIER is 1.35 (defined at line 87)
        # ** is the POWER operator (exponentiation)
        # 20 * (1.35 ** tier) means: 20 times 1.35 to the power of tier
        # Example: tier 1 = 20 * 1.35 = 27, tier 2 = 20 * 1.8225 = 36, etc.
        # int() converts the result to an integer (cuts off decimal part)
        hp_min = int(20 * (HP_MULTIPLIER ** tier))
        
        # Calculate MAXIMUM HP by adding variance:
        # HP_VARIANCE is 0.4 (40%) defined at line 89
        # hp_min * (1 + 0.4) = hp_min * 1.4 = 40% higher than minimum
        # int() converts to integer
        hp_max = int(hp_min * (1 + HP_VARIANCE))
        
        # Calculate MINIMUM ATK for this tier:
        # ATK_MULTIPLIER is 1.28 (28% increase per tier) defined at line 88
        # 3 * (1.28 ** tier) - base 3 attack scaling
        atk_min = int(3 * (ATK_MULTIPLIER ** tier))
        
        # Calculate MAXIMUM ATK with variance:
        # ATK_VARIANCE is 0.3 (30%) defined at line 90
        atk_max = int(atk_min * (1 + ATK_VARIANCE))
        
        # random.randint(a, b) returns a RANDOM INTEGER between a and b INCLUSIVE
        # So enemy_hp will be a random number between hp_min and hp_max
        enemy_hp = random.randint(hp_min, hp_max)
        # Same for attack - random between atk_min and atk_max
        enemy_atk = random.randint(atk_min, atk_max)
        
        # Create and RETURN a new Enemy object with these random stats
        # Enemy(enemy_hp, enemy_atk) calls Enemy.__init__(self, max_hp, atk)
        return Enemy(enemy_hp, enemy_atk)

    def on_enemy_defeat(self) -> None:
        # Called when an enemy is defeated (HP reaches 0)
        # Checks if player beat the highest unlocked tier
        # If selected_tier == max_unlocked_tier, unlock the next tier
        if self.state.selected_tier == self.state.max_unlocked_tier:
            self.state.max_unlocked_tier += 1  # Increase max unlocked tier by 1

    def start_battle(self) -> None:
        # Starts the auto-battle mode
        # Sets battling flag to True so the game loop knows to run battle_tick()
        # Resets attacked flag to False so PLAYER attacks first (not enemy)
        self.state.battling = True
        self.state.player.attacked = False  # Player attacks first

    def stop_battle(self) -> None:
        # Stops the auto-battle mode
        # Sets battling flag to False so game loop stops calling battle_tick()
        self.state.battling = False

    def battle_tick(self) -> bool:
        # This runs ONE battle tick (one attack exchange)
        # Called repeatedly by Game.update_battle() every 0.1 seconds
        # Returns True if battle should CONTINUE, False if round ended (someone died)
        
        # Get shortcuts to player and enemy objects for cleaner code
        player = self.state.player
        enemy = self.state.enemy

        # The battle alternates: Player attacks, then Enemy attacks, then Player, etc.
        # player.attacked is a boolean flag tracking whose turn it is
        # False = Player's turn to attack, True = Enemy's turn to attack
        if not player.attacked:
            # PLAYER'S TURN: Player attacks the enemy
            # player.attack(enemy) calls Player.attack() method (line 123)
            # which reduces enemy.hp by player.atk
            player.attack(enemy)      # Player attacks enemy
            player.attacked = True    # Next tick will be enemy's turn
        else:
            # ENEMY'S TURN: Enemy attacks the player
            enemy.attack(player)      # Enemy attacks player
            player.attacked = False   # Next tick will be player's turn

        round_over = False  # Flag to track if someone died this tick

        # Check if ENEMY was defeated (enemy.defeated became True in enemy.attack)
        if enemy.defeated:
            # Enemy died! Reward the player:
            # COIN_MULTIPLIER is 0.5 (line 88) - player gets 50% of enemy max HP as coins
            # int() converts to integer
            player.coins += int(enemy.max_hp * COIN_MULTIPLIER)
            # Heal player to full HP and clear defeated flag
            player.heal_full()
            # Spawn a NEW random enemy for the next round
            self.state.enemy = self.create_random_enemy()
            # Check if this unlocks a new tier
            self.on_enemy_defeat()
            round_over = True  # Round ended, but battle continues with new enemy

        # Check if PLAYER was defeated (player.defeated became True in enemy.attack)
        # Fixed (item 4): Using player.defeated instead of player.hp <= 0
        # This ensures there's only ONE source of truth for "player lost"
        elif player.defeated:
            # Player died! No coin reward, just heal and spawn new enemy
            player.heal_full()
            self.state.enemy = self.create_random_enemy()
            round_over = True  # Round ended

        # Return True if battle should CONTINUE (round_over is False)
        # Return False if round ended (round_over is True)
        # The Game.update_battle() IGNORES this return value now (bug fix item 9)
        return not round_over  # Continue battle if round isn't over

    def upgrade_player(self, quantity: int = 10) -> bool:
        # Attempts to upgrade player stats (max HP and ATK)
        # quantity parameter defaults to 10 if not provided
        # Returns True if upgrade successful, False if not enough coins
        
        # Get current upgrade cost from game state
        cost = self.state.custo
        
        # Check if player has enough coins
        if self.state.player.coins >= cost:
            # Player can afford it! Apply the upgrade:
            # quantity // 2 does INTEGER DIVISION (10 // 2 = 5, 11 // 2 = 5)
            # So each upgrade gives +5 max HP and +5 ATK (when quantity=10)
            self.state.player.max_hp += quantity // 2
            self.state.player.atk += quantity // 2
            # Deduct the cost from player's coins
            self.state.player.coins -= cost
            # Heal player to new max HP and clear defeated status
            self.state.player.heal_full()
            # Increase cost for NEXT upgrade by 10% (COST_MULTIPLIER = 1.10)
            # int() converts to integer
            self.state.custo = int(self.state.custo * COST_MULTIPLIER)  # Increase cost for next time
            return True  # Upgrade successful
        return False  # Not enough coins

    def upgrade_player_max(self) -> int:
        # Buys as many upgrades as possible until coins run out
        # Returns the total number of upgrades purchased
        
        count = 0  # Counter for how many upgrades we bought
        
        # while loop: keeps running as long as upgrade_player() returns True
        # upgrade_player() returns True when successful, False when can't afford
        # So this loop buys upgrade after upgrade until coins run out
        while self.upgrade_player():
            count += 1  # Increment counter for each successful upgrade
        
        return count  # Return total upgrades bought

    def set_tier(self, tier: int) -> int:
        # Sets the enemy tier, clamping it to valid range
        # tier: int is a type hint saying the parameter should be an integer
        # -> int means this method RETURNS an integer (the actual tier applied)
        
        # CLAMP the tier to valid range using max() and min():
        # max(1, ...) ensures tier is at least 1
        # min(..., self.state.max_unlocked_tier) ensures tier doesn't exceed max unlocked
        # Example: if max_unlocked_tier=3 and player requests tier=5, min(5, 3) = 3
        # Example: if player requests tier=0, max(1, 0) = 1
        tier = max(1, min(tier, self.state.max_unlocked_tier))
        
        # Store the clamped tier in game state
        self.state.selected_tier = tier
        
        # Generate a NEW enemy for this tier (different stats!)
        self.state.enemy = self.create_random_enemy()  # New enemy for the new tier
        
        # Return the tier that was actually applied (might be different from requested)
        return tier

    def save(self) -> None:
        # Saves the current game state to a JSON file on disk
        # -> None means this method doesn't return anything (returns None implicitly)
        
        # open(SAVE_FILE, "w") opens the file for WRITING ("w" mode)
        # SAVE_FILE is "game_state.json" (defined at line 77)
        # "w" means write mode - CREATES the file if it doesn't exist, OVERWRITES if it does
        # "as f" assigns the file object to variable f
        # The "with" statement ensures the file is automatically CLOSED when the block ends
        # (even if an error occurs)
        with open(SAVE_FILE, "w") as f:
            # json.dump() converts a Python object to JSON and writes it to the file
            # self.state.to_dict() converts our game state to a dictionary (line 223)
            # indent=2 makes the JSON file human-readable with 2-space indentation
            json.dump(self.state.to_dict(), f, indent=2)

    def load(self) -> bool:
        # Loads game state from JSON file on disk
        # -> bool means this method RETURNS a boolean (True if loaded, False if failed)
        
        # First check if save file actually EXISTS
        # os.path.exists() returns True if the file exists, False otherwise
        # If no save file, we can't load anything - return False immediately
        if not os.path.exists(SAVE_FILE):
            return False
        
        # try/except block: tries the code in "try", if ANY error occurs, jumps to "except"
        # This prevents the game from CRASHING if the save file is corrupted
        try:
            # Open the save file for READING ("r" mode)
            with open(SAVE_FILE, "r") as f:
                # json.load() reads JSON from file and converts to Python dictionary
                data = json.load(f)
            
            # Convert the loaded dictionary back into a GameStateData object
            # GameStateData.from_dict() is a class method (line 235) that creates a new object
            loaded = GameStateData.from_dict(data)
            
            # ========================================================================
            # CRITICAL BUG FIX (Item 8): OBJECT IDENTITY PRESERVATION
            # ========================================================================
            # THE BUG: Previously this line was:
            #     self.state = GameStateData.from_dict(data)
            # This CREATED A BRAND NEW GameStateData object and replaced self.state
            # But Game.__init__ already created self.state and passed it to:
            #   - GameLogic (self.logic.state = self.state)
            #   - ScreenBuilder (self.builder.state = self.state)
            # So GameLogic and ScreenBuilder still held references to the OLD object!
            # Result: GameLogic updated one object, ScreenBuilder read from another
            # The "Start" button appeared broken after loading a save!
            # 
            # THE FIX: Instead of replacing the object, COPY the DATA into the existing object:
            # This way self.state remains the SAME object in memory, and everyone
            # holding a reference to it (GameLogic, ScreenBuilder) sees the new data!
            self.state.player = loaded.player
            self.state.enemy = loaded.enemy
            self.state.custo = loaded.custo
            self.state.max_unlocked_tier = loaded.max_unlocked_tier
            self.state.selected_tier = loaded.selected_tier
            self.state.battling = loaded.battling
            self.state.game_state = loaded.game_state
            
            # If we get here, everything succeeded - return True
            return True
        
        # except Exception as exc: catches ANY error (not just specific ones)
        # Exception is the base class for all errors in Python
        # "as exc" saves the error object to variable exc for logging
        except Exception as exc:
            # Item 7 fix: Previously only caught JSONDecodeError/KeyError
            # Now catches ANY error: corrupted save, missing fields, permission denied, etc.
            # Print warning to console but don't crash - start a new game instead
            print(f"[aviso] nao foi possivel carregar o save ({exc}); "
                  f"iniciando um jogo novo.")
            return False  # Return False to indicate load failed


# =============================================================================
# UI MANAGER & COMPONENTS
# Wrapper around pygame_gui to make creating/updating UI elements easier
# =============================================================================


class UIManager:
    def __init__(self, window_size: tuple, theme_path: str):
        # self.manager = pygame_gui.UIManager(...) creates the CORE pygame_gui manager
        # window_size is a tuple like (800, 600) - the screen dimensions
        # theme_path is the path to a JSON file defining UI styling (colors, fonts, etc.)
        # This manager handles all UI rendering, event processing, and updates
        self.manager = pygame_gui.UIManager(window_size, theme_path)
        self.window_size = window_size  # Store window size for reference
        self.panels = {}      # Dictionary: name -> UIPanel object
        self.labels = {}      # Dictionary: name -> UILabel object
        self.buttons = {}     # Dictionary: name -> UIButton object
        self.inputs = {}      # Dictionary: name -> UITextEntryLine object

    def clear_all(self) -> None:
        # This method DESTROYS all UI elements and empties the dictionaries
        # It is called when switching screens to clean up the old UI
        
        # for panel in self.panels.values(): loops through ALL panel objects in the dictionary
        # .values() returns just the objects (not the names)
        # panel.kill() is a pygame_gui method that DESTROYS the UI element
        # It removes it from the screen and cleans up internal references
        for panel in self.panels.values():
            panel.kill()
        # Same for labels - loop through all and destroy each one
        for label in self.labels.values():
            label.kill()
        # Same for buttons
        for button in self.buttons.values():
            button.kill()
        # Same for text input fields
        for input_elem in self.inputs.values():
            input_elem.kill()
        
        # After destroying all objects, clear the dictionaries themselves
        # .clear() removes all key-value pairs, leaving empty dictionaries
        self.panels.clear()
        self.labels.clear()
        self.buttons.clear()
        self.inputs.clear()

    def create_panel(self, name: str, rect: pygame.Rect, **kwargs) -> pygame_gui.elements.UIPanel:
        # Creates a UIPanel (a container that can hold other UI elements)
        # name: str - a string name like "panel_player" to look up this panel later
        # rect: pygame.Rect - a rectangle defining position and size
        #   pygame.Rect(x, y, width, height) - x,y is top-left corner
        #   Example: pygame.Rect(20, 20, 200, 200) = x=20, y=20, width=200, height=200
        # **kwargs - THIS IS IMPORTANT! It means "any additional keyword arguments"
        #   It collects extra arguments into a dictionary called kwargs
        #   Example: create_panel("test", rect, object_id="#my_panel")
        #   kwargs becomes {"object_id": "#my_panel"}
        #   This gets PASSED THROUGH to the UIPanel constructor below
        #   This allows flexible options without defining every parameter
        
        # pygame_gui.elements.UIPanel(...) creates the actual panel object
        # rect - position and size
        # manager=self.manager - tells pygame_gui which UIManager owns this panel
        # **kwargs - passes through any extra options (like object_id, anchors, etc.)
        panel = pygame_gui.elements.UIPanel(rect, manager=self.manager, **kwargs)
        
        # Store the panel in our dictionary with the given name as key
        # Later we can get it with self.panels["panel_player"]
        self.panels[name] = panel
        
        # Return the panel object so caller can use it immediately if needed
        return panel

    def create_label(self, name: str, rect: pygame.Rect, text: str, container=None, **kwargs) -> pygame_gui.elements.UILabel:
        # Creates a UILabel (static text display)
        # name: str - unique name to look up later like "lbl_p_hp"
        # rect: pygame.Rect - position and size (relative to container if given)
        # text: str - the actual text to display, like "HP: 100/100"
        # container: optional - a parent panel to put this label INSIDE
        #   If None, label is placed directly on the main window
        #   If a panel, label's rect coordinates are RELATIVE to that panel's top-left
        # **kwargs - extra options passed to UILabel constructor
        
        # pygame_gui.elements.UILabel creates the actual label
        # rect - position/size
        # text - what to display
        # manager=self.manager - which UIManager handles this label
        # container=container - parent panel (or None for root)
        # **kwargs - pass through extra options
        label = pygame_gui.elements.UILabel(rect, text, manager=self.manager, container=container, **kwargs)
        
        # Store in labels dictionary for later lookup by name
        self.labels[name] = label
        return label

    def create_button(self, name: str, rect: pygame.Rect, text: str, container=None, **kwargs) -> pygame_gui.elements.UIButton:
        # Creates a UIButton (clickable button)
        # name: str - unique name like "btn_start" to find it later
        # rect: pygame.Rect - position and size (relative to container)
        # text: str - text displayed ON the button, like "Start" or "Stop"
        # container: optional parent panel (coordinates relative to panel)
        # **kwargs - extra options (like object_id for theming)
        
        # pygame_gui.elements.UIButton creates the actual button
        # rect - position/size
        # text - button label
        # manager=self.manager - UI manager
        # container=container - parent panel or None
        # **kwargs - pass through extra options
        btn = pygame_gui.elements.UIButton(rect, text, manager=self.manager, container=container, **kwargs)
        
        # Store in buttons dictionary
        self.buttons[name] = btn
        return btn

    def create_text_entry(self, name: str, rect: pygame.Rect, container=None, **kwargs) -> pygame_gui.elements.UITextEntryLine:
        # Creates a UITextEntryLine (single-line text input field where player can type)
        # name: str - unique name like "input_tier" to find it later
        # rect: pygame.Rect - position and size (relative to container)
        # container: optional parent panel (coordinates relative to panel)
        # **kwargs - extra options passed to constructor
        
        # pygame_gui.elements.UITextEntryLine creates the actual text input box
        # rect - position/size
        # manager=self.manager - UI manager
        # container=container - parent panel or None
        # **kwargs - pass through extra options
        entry = pygame_gui.elements.UITextEntryLine(rect, manager=self.manager, container=container, **kwargs)
        
        # Store in inputs dictionary
        self.inputs[name] = entry
        return entry

    def update_label(self, name: str, text: str) -> None:
        # Updates the text of an existing label
        # name: str - the name used when creating the label (like "lbl_p_hp")
        # text: str - the NEW text to display
        
        # Check if label exists AND is still alive (not killed/destroyed)
        # self.labels is a dictionary: {"lbl_p_hp": UILabel_object, ...}
        # name in self.labels - checks if key exists in dictionary
        # self.labels[name].alive() - calls alive() method on the UILabel object
        #   alive() returns True if the UI element still exists on screen
        #   alive() returns False if element was killed with .kill()
        # and - BOTH conditions must be True
        if name in self.labels and self.labels[name].alive():
            # self.labels[name] gets the UILabel object from dictionary
            # .set_text(text) is a method that changes the displayed text
            self.labels[name].set_text(text)

    def update_button(self, name: str, text: str) -> None:
        # Updates the text displayed ON a button
        # name: str - button name like "btn_start"
        # text: str - new button text like "Stop" or "Start"
        
        # Same safety check: button must exist AND be alive
        if name in self.buttons and self.buttons[name].alive():
            # Get button object and call set_text() to change its label
            self.buttons[name].set_text(text)

    def get_text(self, name: str) -> str:
        # Gets the text currently typed in a text entry field
        # name: str - input field name like "input_tier"
        # Returns: str - the text content, or empty string if not found/dead
        
        # Check if input exists AND is alive
        if name in self.inputs and self.inputs[name].alive():
            # Get the UITextEntryLine object
            # .get_text() method returns the current text as a string
            return self.inputs[name].get_text()
        # If not found or dead, return empty string
        return ""

    def set_allowed_chars(self, name: str, chars: str) -> None:
        # Restricts what characters can be typed in a text entry field
        # name: str - input field name like "input_tier"
        # chars: str - allowed characters, e.g. "numbers" or "abc123"
        
        if name in self.inputs and self.inputs[name].alive():
            # .set_allowed_characters() is a pygame_gui method
            # "numbers" means only 0-9 can be typed (no letters, no symbols)
            self.inputs[name].set_allowed_characters(chars)

    def get_button(self, name: str):
        # Gets a button OBJECT by name (returns None if not found)
        # name: str - button name like "btn_start"
        # Returns: UIButton object or None
        
        # .get() is a dictionary method: dict.get(key) returns value or None if missing
        # This is safer than dict[key] which would raise KeyError if missing
        return self.buttons.get(name)

    def process_event(self, event: pygame.event.Event) -> None:
        # Passes a pygame event to the UI manager for processing
        # event: pygame.event.Event - a single event from pygame.event.get()
        #   Events include: mouse clicks, key presses, window close, UI_BUTTON_PRESSED, etc.
        #   pygame_gui needs these events to handle button clicks, text input, etc.
        
        # self.manager.process_events(event) tells pygame_gui to handle this event
        # The manager checks if event is a UI event (button press, text entry, etc.)
        # and triggers the appropriate callbacks
        self.manager.process_events(event)

    def update(self, time_delta: float) -> None:
        # Updates the UI manager - MUST be called every frame
        # time_delta: float - time in SECONDS since last frame (e.g. 0.016 for 60 FPS)
        # The UI manager uses this for animations, tooltips, fade effects, etc.
        
        # self.manager.update(time_delta) processes all UI animations and timers
        # Without this, tooltips won't show, buttons won't animate, etc.
        self.manager.update(time_delta)

    def draw(self, surface: pygame.Surface) -> None:
        # Draws ALL UI elements onto the given surface
        # surface: pygame.Surface - the screen surface to draw on (from pygame.display.set_mode)
        
        # self.manager.draw_ui(surface) tells pygame_gui to render all UI elements
        # It draws panels, labels, buttons, text inputs in the correct order
        # This must be called AFTER drawing the background but BEFORE pygame.display.flip()
        self.manager.draw_ui(surface)


# =============================================================================
# SCREEN BUILDERS
# Responsible for creating and updating the UI for each game screen
# =============================================================================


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
        entry.set_text(str(self.state.selected_tier))  # str() converts int to string

        # Set Tier button
        self.ui.create_button("btn_set_tier", pygame.Rect(center_x - 75, 440, 150, 30), "Set Tier")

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


# =============================================================================
# MAIN GAME CLASS
# Orchestrates everything: initializes pygame, runs the main loop, handles events
# =============================================================================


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
        self.battle_tick_accumulator = 0.0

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