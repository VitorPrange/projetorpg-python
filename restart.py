import os
import random
from time import sleep
from customtkinter import *

app = CTk()
app.geometry("800x600")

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
    update_stat_labels()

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


def update_stat_labels():
    label_hp_player.configure(text=f"HP: {player.hp}/{player.max_hp}")
    label_atk_player.configure(text=f"ATK: {player.atk}")
    label_coins_player.configure(text=f"Coins: {player.coins}")
    button_buy_status.configure(text=f"{int(CUSTO)}")
    button_selected_difficulty.configure(text=f"Select tier(max: {MAX_UNLOCKED_TIER})")

    

    label_hp_enemy.configure(text=f"HP: {enemy.hp}/{enemy.max_hp}")
    label_atk_enemy.configure(text=f"ATK: {enemy.atk}")
    save()


def start():
    global BATTLING
    if not BATTLING:
        BATTLING = True
        player.attacked = False
        button_start.configure(text="Stop")
        _battle_loop()

    else:
        BATTLING = False
        button_start.configure(text="Start")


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

    update_stat_labels()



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
        update_stat_labels()
        round_over = True

    elif player.hp <= 0:
        player.hp = player.max_hp
        create_random_enemy()
        round_over = True

    update_stat_labels()
    save()

    if round_over:
        if checkbox_auto_battle.get() == 1:
            app.after(100, _battle_loop)
        else:
            BATTLING = False
            button_start.configure(text="Start")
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
        update_stat_labels()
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

tabview = CTkTabview(master=app)
tabview.pack(expand=True, padx=20, pady=20, fill=BOTH)




tabview.add("Main")
tabview.add("Shop")

#----------------------------------------------------------------------------------------------------------

container_main = CTkFrame(master=tabview.tab("Main"), fg_color="transparent")
container_main.pack(fill="both", expand=True)

container_main.grid_columnconfigure(0, weight=0)
container_main.grid_columnconfigure(1, weight=1)
container_main.grid_columnconfigure(2, weight=0)



container_shop = CTkFrame(master=tabview.tab("Shop"), fg_color="transparent")
container_shop.pack(fill="both", expand=True)

container_shop.grid_columnconfigure(0, weight=0)
container_shop.grid_columnconfigure(1, weight=1)
container_shop.grid_columnconfigure(2, weight=0)

#----------------------------------------------------------------------------------------------------------

framePlayer = CTkFrame(master=container_main, width=200, height=200, fg_color="grey20")
framePlayer.grid(sticky="w", padx=20, pady=20, row=0, column=0)
framePlayer.grid_propagate(False)

label_hp_player = CTkLabel(master=framePlayer, text=f"HP: {player.hp}/{player.max_hp}")
label_hp_player.grid(row=0, column=0, sticky="w", padx=10, pady=5)

label_atk_player = CTkLabel(master=framePlayer, text=f"ATK: {player.atk}")
label_atk_player.grid(row=1, column=0, sticky="w", padx=10, pady=5)

label_coins_player = CTkLabel(master=framePlayer, text=f"Coins: {player.coins}")
label_coins_player.grid(row=2, column=0, sticky="w", padx=10, pady=5)


#----------------------------------------------------------------------------------------------------------

frameEnemy = CTkFrame(master=container_main, width=200, height=200, fg_color="grey20")
frameEnemy.grid(sticky="e", padx=20, pady=20, row=0, column=2)
frameEnemy.grid_propagate(False)

label_hp_enemy = CTkLabel(master=frameEnemy, text=f"HP: {enemy.hp}/{enemy.max_hp}")
label_hp_enemy.grid(row=0, column=0, sticky="w", padx=10, pady=5)

label_atk_enemy = CTkLabel(master=frameEnemy, text=f"ATK: {enemy.atk}")
label_atk_enemy.grid(row=1, column=0, sticky="w", padx=10, pady=5)

#----------------------------------------------------------------------------------------------------------





#----------------------------------------------------------------------------------------------------------

frameMiddle = CTkFrame(master=container_main, width=200, height=200, fg_color="grey20")
frameMiddle.grid(padx=20, pady=20, row=1, column=1)
frameMiddle.grid_columnconfigure(0, weight=1)
frameMiddle.grid_rowconfigure(0, weight=1)
frameMiddle.grid_rowconfigure(1, weight=1)
frameMiddle.grid_rowconfigure(2, weight=1)
frameMiddle.grid_rowconfigure(3, weight=1)
frameMiddle.grid_rowconfigure(4, weight=1)
frameMiddle.grid_propagate(False)

button_start = CTkButton(master=frameMiddle, text="Start", command=start)
button_start.grid(row=0, column=0, padx=10, pady=5)

button_new_enemy = CTkButton(master=frameMiddle, text="Generate new Enemy", command=create_random_enemy)
button_new_enemy.grid(row=1, column=0, padx=10, pady=5)

checkbox_auto_battle = CTkCheckBox(master=frameMiddle, text="Auto Battle")
checkbox_auto_battle.grid(row=2, column=0)

input_selected_tier = CTkEntry(master=frameMiddle, placeholder_text="Tier")
input_selected_tier.grid(row=3, column=0)

button_selected_difficulty = CTkButton(master=frameMiddle, text=f"Select tier(max: {MAX_UNLOCKED_TIER})", command=set_tier)
button_selected_difficulty.grid(row=4, column=0)

#----------------------------------------------------------------------------------------------------------
#----------------------------------------------------------------------------------------------------------



frame_column_0_row_0 = CTkFrame(master=container_shop, width=200, height=200, fg_color="grey20")
frame_column_0_row_0.grid(padx=20, pady=20, row=0, column=0)
frame_column_0_row_0.grid_rowconfigure(0, weight=1)
frame_column_0_row_0.grid_rowconfigure(1, weight=1)
frame_column_0_row_0.grid_rowconfigure(2, weight=1)
frame_column_0_row_0.grid_rowconfigure(3, weight=1)
frame_column_0_row_0.grid_rowconfigure(4, weight=1)
frame_column_0_row_0.grid_columnconfigure(0, weight=1)
frame_column_0_row_0.grid_propagate(False)

label_buy_max_hp = CTkLabel(master=frame_column_0_row_0, text=f"Buy max hp and attack")
label_buy_max_hp.grid(row=1, column=0, padx=10, pady=5)

button_buy_status = CTkButton(master=frame_column_0_row_0, text=f"{CUSTO}", command=lambda: upgrade_status_by_coins(10, CUSTO))
button_buy_status.grid(row=2, column=0, padx=10, pady=5)

button_buy_status_max = CTkButton(master=frame_column_0_row_0, text="Buy max", command=upgrade_status_by_coins_max)
button_buy_status_max.grid(row=3, column=0, padx=10, pady=5)

frame_column_1_row_i = CTkFrame(master=container_shop, width=200, height=200, fg_color="grey20")
frame_column_1_row_i.grid(padx=20, pady=20, row=0, column=1)
frame_column_1_row_i.grid_rowconfigure(0, weight=1)
frame_column_1_row_i.grid_rowconfigure(1, weight=1)
frame_column_1_row_i.grid_rowconfigure(2, weight=1)
frame_column_1_row_i.grid_rowconfigure(3, weight=1)
frame_column_1_row_i.grid_rowconfigure(4, weight=1)
frame_column_1_row_i.grid_columnconfigure(0, weight=1)
frame_column_1_row_i.grid_propagate(False)

frame_column_2_row_i = CTkFrame(master=container_shop, width=200, height=200, fg_color="grey20")
frame_column_2_row_i.grid(padx=20, pady=20, row=0, column=2)
frame_column_2_row_i.grid_propagate(False)

app.mainloop()