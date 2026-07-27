import os
from time import sleep
from customtkinter import *


HP = 100
ATK = 10
SPIRIT_STONES = 0
STAMINA = 0

RESTING = False


def save():
    list = [
        str(HP),
        str(ATK),
        str(SPIRIT_STONES),
        str(STAMINA)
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


set_appearance_mode("System")
set_default_color_theme("blue")

app = CTk()
app.geometry("500x300")
app.title("CustomTkinter Example")

tabview = CTkTabview(master=app)
tabview.pack(expand=True, padx=20, pady=20, fill=BOTH)


tabview.add("Main")
tabview.set("Main")

tabview.add("Shop")
tabview.set("Shop")

tabview.add("Missões")
tabview.set("Missões")

tabview.add("Logs")
tabview.set("Logs")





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
    except (FileNotFoundError, ValueError, IndexError):
        pass

load()

label_spt = CTkLabel(master=tabview.tab("Main"), text=f"Spirit Stones: {SPIRIT_STONES}")
label_spt.grid(row=0, column=0, sticky="w", padx=10, pady=5)  

label_hp = CTkLabel(master=tabview.tab("Main"), text=f"HP: {HP}")
label_hp.grid(row=1, column=0, sticky="w", padx=10, pady=5)

label_atk = CTkLabel(master=tabview.tab("Main"), text=f"ATK: {ATK}")
label_atk.grid(row=2, column=0, sticky="w", padx=10, pady=5) 

label_stamina = CTkLabel(master=tabview.tab("Main"), text=f"Stamina: {STAMINA}")
label_stamina.grid(row=3, column=0, sticky="w", padx=10, pady=5) 

button_rest = CTkButton(master=tabview.tab("Main"), text="Rest", command=rest)
button_rest.grid(row=0, column=1, sticky="w", padx=10, pady=5)


button_beg = CTkButton(master=tabview.tab("Main"), text="Beg", command=beg)
button_beg.grid(row=1, column=1, sticky="w", padx=10, pady=5)







app.mainloop()
