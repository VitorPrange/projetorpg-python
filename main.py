import os
import random
from time import sleep
from customtkinter import *


HP = 100
ATK = 10
SPIRIT_STONES = 0
STAMINA = 0
TALENT = 1
QI_GAIN = 1
QI_MULTIPLIER = 1
INT = 1
LUCK = 1
KARMA = 0
DEF = 1
WILLPOWER = 1
SPEED = 1
LIFESPAN = 1
BREAKTHROUGH_RATE = 1.0
RACE = {}

REBIRTH_LOG = []

RESTING = False


def save():
    list = [
        str(HP),
        str(ATK),
        str(SPIRIT_STONES),
        str(STAMINA),
        str(TALENT),
        str(QI_GAIN),
        str(QI_MULTIPLIER),
        str(INT),
        str(LUCK),
        str(KARMA),
        str(DEF),
        str(WILLPOWER),
        str(SPEED),
        str(LIFESPAN),
        str(BREAKTHROUGH_RATE),
        str(RACE)
    ]

    with open("save.txt", "w") as f:
        for item in list:
            f.write(item + "\n")
    f.close()

def rest():
    global RESTING
    if not RESTING:
        RESTING = True
        button_rest.configure(text="Stop Resting")
        _rest_loop()
    else:
        RESTING = False
        button_rest.configure(text="Rest")

def _rest_loop():
    global RESTING, STAMINA
    if RESTING:
        STAMINA += 10
        label_stamina.configure(text=f"Stamina: {STAMINA}")
        save()
        app.after(1000, _rest_loop)

def beg():
    global SPIRIT_STONES, STAMINA
    SPIRIT_STONES += 1
    STAMINA -= 5
    label_spt.configure(text=f"Spirit Stones: {SPIRIT_STONES}")
    label_stamina.configure(text=f"Stamina: {STAMINA}")
    save()


def roll_stat_with_luck(luck):
    """Roll 1-100 with luck influencing high rolls.
    LUCK=1: ~5% chance > 10
    LUCK=5: ~25% chance > 10
    LUCK=10: ~50% chance > 10
    LUCK=20: ~80% chance > 10
    """
    base = random.randint(1, 100)
    shift = int((luck - 1) * 2.5 + random.random() * luck)
    result = min(100, max(1, base + shift))
    return result


def rebirth():
    global HP, ATK, SPIRIT_STONES, STAMINA
    global TALENT, QI_GAIN, QI_MULTIPLIER, INT, LUCK, KARMA, DEF, WILLPOWER, SPEED, LIFESPAN, BREAKTHROUGH_RATE, RACE
    global REBIRTH_LOG
    
    REBIRTH_LOG = []
    
    stats_to_roll = [
        ("TALENT", TALENT),
        ("QI_GAIN", QI_GAIN),
        ("QI_MULTIPLIER", QI_MULTIPLIER),
        ("INT", INT),
        ("KARMA", KARMA),
        ("DEF", DEF),
        ("WILLPOWER", WILLPOWER),
        ("SPEED", SPEED),
        ("LIFESPAN", LIFESPAN),
        ("BREAKTHROUGH_RATE", BREAKTHROUGH_RATE),
    ]
    
    current_luck = LUCK
    for stat_name, old_val in stats_to_roll:
        new_val = roll_stat_with_luck(current_luck)
        if stat_name == "BREAKTHROUGH_RATE":
            new_val = round(new_val / 100.0, 2)
        globals()[stat_name] = new_val
        REBIRTH_LOG.append(f"{stat_name}: {old_val} -> {new_val} (luck: {current_luck})")
    
    old_luck = LUCK
    LUCK = 1
    REBIRTH_LOG.append(f"LUCK: {old_luck} -> 1 (reset on rebirth)")
    
    HP = 100
    ATK = 10
    SPIRIT_STONES = 0
    STAMINA = 0
    RACE = {}
    
    update_stat_labels()
    update_rebirth_log()
    save()


def update_stat_labels():
    """Update all statistic labels."""
    if 'label_talent' in globals():
        label_talent.configure(text=f"Talent: {TALENT}")
        label_qi_gain.configure(text=f"Qi Gain: {QI_GAIN}")
        label_qi_mult.configure(text=f"Qi Multiplier: {QI_MULTIPLIER}")
        label_int.configure(text=f"Intelligence: {INT}")
        label_luck.configure(text=f"Luck: {LUCK}")
        label_karma.configure(text=f"Karma: {KARMA}")
        label_def.configure(text=f"Defense: {DEF}")
        label_will.configure(text=f"Willpower: {WILLPOWER}")
        label_speed.configure(text=f"Speed: {SPEED}")
        label_life.configure(text=f"Lifespan: {LIFESPAN}")
        label_break.configure(text=f"Breakthrough Rate: {BREAKTHROUGH_RATE:.2f}")
        label_race.configure(text=f"Race: {RACE}, Subrace: {SUBRACE}, Tier: {TIER}, Rarity: {RARITY}, Weight: {WEIGHT}, Growth: {GROWTH}, Main Growth: {MAIN_GROWTH}, Secondary Growth: {SEC_GROWTH}, Tier Code: {TIER_CODE}, Tier Label: {TIER_LABEL}, Rarity Index: {RARITY_INDEX}, HP Multiplier: {HP_MULT}, ATK Multiplier: {ATK_MULT}, SS Multiplier: {SS_MULT}, Stamina Multiplier: {STAMINA_MULT}, Talent: {TALENT}, Qi Multiplier: {QI_MULT}, Intelligence Multiplier: {INT_MULT}, Luck Multiplier: {LUCK_MULT}, Karma Multiplier: {KARMA_MULT}, Defense Multiplier: {DEF_MULT}, Willpower Multiplier: {WILLPOWER_MULT}, Speed Multiplier: {SPEED_MULT}, Lifespan Multiplier: {LIFESPAN_MULT}, Breakthrough Rate Multiplier: {BR_RATE_MULT}")


def update_rebirth_log():
    """Display rebirth log in Logs tab."""
    if 'label_rebirth_log' in globals():
        log_text = "\n".join(REBIRTH_LOG) if REBIRTH_LOG else "No rebirths yet."
        label_rebirth_log.configure(text=log_text)


def increase_luck():
    """Increase luck during the run (e.g., from items/events)."""
    global LUCK
    LUCK += 1
    if 'label_luck' in globals():
        label_luck.configure(text=f"Luck: {LUCK}")
    save()


set_appearance_mode("System")
set_default_color_theme("blue")

app = CTk()
app.geometry("500x300")
app.title("CustomTkinter Example")

tabview = CTkTabview(master=app)
tabview.pack(expand=True, padx=20, pady=20, fill=BOTH)


tabview.add("Main")
tabview.add("Shop")
tabview.add("Missões")
tabview.add("Logs")
tabview.add("Statistics")

tabview.set("Main")

tabview.tab("Main").grid_columnconfigure(0, weight=1)
tabview.tab("Main").grid_columnconfigure(1, weight=1)
tabview.tab("Main").grid_columnconfigure(2, weight=1)


def load():
    global HP, ATK, SPIRIT_STONES, STAMINA
    try:
        with open("save.txt", "r") as f:
            lines = f.readlines()
            if len(lines) >= 4:
                HP = int(lines[0].strip())
                ATK = int(lines[1].strip())
                SPIRIT_STONES = int(lines[2].strip())
                STAMINA = int(lines[3].strip())
                TALENT = int(lines[4].strip())
                QI_GAIN = int(lines[5].strip())
                QI_MULTIPLIER = int(lines[6].strip())
                INT = int(lines[7].strip())
                LUCK = int(lines[8].strip())
                KARMA = int(lines[9].strip())
                DEF = int(lines[10].strip())
                WILLPOWER = int(lines[11].strip())
                SPEED = int(lines[12].strip())
                LIFESPAN = int(lines[13].strip())
                BREAKTHROUGH_RATE = int(lines[14].strip())
                RACE = lines[15].strip()
    except (FileNotFoundError, ValueError, IndexError):
        pass

load()

label_spt = CTkLabel(master=tabview.tab("Main"), text=f"Spirit Stones: {SPIRIT_STONES}")
label_spt.grid(row=0, column=0, sticky="w", padx=10, pady=5)  

label_stamina = CTkLabel(master=tabview.tab("Main"), text=f"Stamina: {STAMINA}")
label_stamina.grid(row=3, column=0, sticky="w", padx=10, pady=5) 

button_rest = CTkButton(master=tabview.tab("Main"), text="Rest", command=rest)
button_rest.grid(row=0, column=1, sticky="ew", padx=10, pady=5)

button_beg = CTkButton(master=tabview.tab("Main"), text="Beg", command=beg)
button_beg.grid(row=1, column=1, sticky="ew", padx=10, pady=5)

button_rebirth = CTkButton(master=tabview.tab("Main"), text="Rebirth", command=rebirth)
button_rebirth.grid(row=2, column=1, sticky="ew", padx=10, pady=5)

# Add empty row for spacing
tabview.tab("Main").grid_rowconfigure(4, weight=1)


label_hp = CTkLabel(master=tabview.tab("Statistics"), text=f"HP: {HP}")
label_hp.grid(row=1, column=0, sticky="w", padx=10, pady=5)

label_atk = CTkLabel(master=tabview.tab("Statistics"), text=f"ATK: {ATK}")
label_atk.grid(row=2, column=0, sticky="w", padx=10, pady=5)

label_def = CTkLabel(master=tabview.tab("Statistics"), text=f"DEF: {DEF}")
label_def.grid(row=3, column=0, sticky="w", padx=10, pady=5)

label_talent = CTkLabel(master=tabview.tab("Statistics"), text=f"Talent: {TALENT}")
label_talent.grid(row=4, column=0, sticky="w", padx=10, pady=5)

label_qi_gain = CTkLabel(master=tabview.tab("Statistics"), text=f"Qi Gain: {QI_GAIN}")
label_qi_gain.grid(row=5, column=0, sticky="w", padx=10, pady=5)

label_qi_mult = CTkLabel(master=tabview.tab("Statistics"), text=f"Qi Multiplier: {QI_MULTIPLIER}")
label_qi_mult.grid(row=6, column=0, sticky="w", padx=10, pady=5)

label_int = CTkLabel(master=tabview.tab("Statistics"), text=f"Intelligence: {INT}")
label_int.grid(row=7, column=0, sticky="w", padx=10, pady=5)

label_luck = CTkLabel(master=tabview.tab("Statistics"), text=f"Luck: {LUCK}")
label_luck.grid(row=8, column=0, sticky="w", padx=10, pady=5)

label_karma = CTkLabel(master=tabview.tab("Statistics"), text=f"Karma: {KARMA}")
label_karma.grid(row=9, column=0, sticky="w", padx=10, pady=5)

label_will = CTkLabel(master=tabview.tab("Statistics"), text=f"Willpower: {WILLPOWER}")
label_will.grid(row=10, column=0, sticky="w", padx=10, pady=5)

label_speed = CTkLabel(master=tabview.tab("Statistics"), text=f"Speed: {SPEED}")
label_speed.grid(row=11, column=0, sticky="w", padx=10, pady=5)

label_life = CTkLabel(master=tabview.tab("Statistics"), text=f"Lifespan: {LIFESPAN}")
label_life.grid(row=12, column=0, sticky="w", padx=10, pady=5)

label_break = CTkLabel(master=tabview.tab("Statistics"), text=f"Breakthrough Rate: {BREAKTHROUGH_RATE:.2f}")
label_break.grid(row=13, column=0, sticky="w", padx=10, pady=5)

label_race = CTkLabel(master=tabview.tab("Statistics"), text=f"Race: {RACE}, Subrace: {SUBRACE}, Tier: {TIER}, Rarity: {RARITY}, Weight: {WEIGHT}, Growth: {GROWTH}, Main Growth: {MAIN_GROWTH}, Secondary Growth: {SEC_GROWTH}, Tier Code: {TIER_CODE}, Tier Label: {TIER_LABEL}, Rarity Index: {RARITY_INDEX}, HP Multiplier: {HP_MULT}, ATK Multiplier: {ATK_MULT}, SS Multiplier: {SS_MULT}, Stamina Multiplier: {STAMINA_MULT}, Talent: {TALENT}, Qi Multiplier: {QI_MULT}, Intelligence Multiplier: {INT_MULT}, Luck Multiplier: {LUCK_MULT}, Karma Multiplier: {KARMA_MULT}, Defense Multiplier: {DEF_MULT}, Willpower Multiplier: {WILLPOWER_MULT}, Speed Multiplier: {SPEED_MULT}, Lifespan Multiplier: {LIFESPAN_MULT}, Breakthrough Rate Multiplier: {BR_RATE_MULT}")
label_race.grid(row=14, column=0, sticky="w", padx=10, pady=5)



app.mainloop()
