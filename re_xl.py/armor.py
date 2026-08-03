class Armor:
    RARITY_WEIGHTS = {"Common": 100, "Uncommon": 40, "Rare": 15, "Epic": 5, "Legendary": 1}

    def __init__(self, name, slot, stats: list, value, rarity):
        self.name = name
        self.slot = slot
        self.stats = stats
        self.value = value
        self.rarity = rarity
        self.weight = Armor.RARITY_WEIGHTS[rarity]


ARMOR_POOL = [
    # ---- HEAD ----
    Armor(name="Iron Helm", slot="Head", stats=["HP"], value=15, rarity="Common"),
    Armor(name="Leather Cap", slot="Head", stats=["DODGE"], value=0.02, rarity="Common"),
    Armor(name="Ranger's Hood", slot="Head", stats=["DODGE", "CRIT"], value=0.03, rarity="Uncommon"),
    Armor(name="Warlord's Crown", slot="Head", stats=["ATK", "HP"], value=25, rarity="Rare"),
    Armor(name="Phoenix Diadem", slot="Head", stats=["HP", "ATK", "CRIT"], value=60, rarity="Epic"),
    Armor(name="Crown of Eternity", slot="Head",
          stats=["HP", "ATK", "CRIT", "DODGE", "PARRY", "COUNTER", "COUNTER_PARRY"],
          value=100, rarity="Legendary"),
    # New Head armors
    Armor(name="Bone Skullcap", slot="Head", stats=["HP", "PARRY"], value=12, rarity="Common"),
    Armor(name="Scholar's Cowl", slot="Head", stats=["CRIT"], value=0.025, rarity="Uncommon"),
    Armor(name="Sunfire Circlet", slot="Head", stats=["ATK", "DODGE"], value=0.035, rarity="Rare"),
    Armor(name="Moonweave Tiara", slot="Head", stats=["HP", "CRIT", "PARRY"], value=55, rarity="Epic"),
    Armor(name="Halo of the First Dawn", slot="Head",
          stats=["HP", "ATK", "CRIT", "DODGE", "PARRY", "COUNTER", "COUNTER_PARRY"],
          value=110, rarity="Legendary"),

    # ---- CHEST ----
    Armor(name="Padded Vest", slot="Chest", stats=["HP"], value=25, rarity="Common"),
    Armor(name="Chainmail", slot="Chest", stats=["HP", "PARRY"], value=0.03, rarity="Uncommon"),
    Armor(name="Duelist's Plate", slot="Chest", stats=["PARRY", "COUNTER"], value=0.04, rarity="Rare"),
    Armor(name="Dragonscale Breastplate", slot="Chest", stats=["HP", "ATK", "PARRY"], value=70, rarity="Epic"),
    Armor(name="Aegis of the Fallen God", slot="Chest",
          stats=["HP", "ATK", "CRIT", "DODGE", "PARRY", "COUNTER", "COUNTER_PARRY"],
          value=150, rarity="Legendary"),
    # New Chest armors
    Armor(name="Roughspun Tunic", slot="Chest", stats=["HP"], value=20, rarity="Common"),
    Armor(name="Brigandine Vest", slot="Chest", stats=["HP", "DODGE"], value=0.025, rarity="Uncommon"),
    Armor(name="Knight's Cuirass", slot="Chest", stats=["HP", "PARRY", "COUNTER"], value=35, rarity="Rare"),
    Armor(name="Celestial Hauberk", slot="Chest", stats=["HP", "ATK", "CRIT", "DODGE"], value=80, rarity="Epic"),
    Armor(name="Plate of the World Tree", slot="Chest",
          stats=["HP", "ATK", "CRIT", "DODGE", "PARRY", "COUNTER", "COUNTER_PARRY"],
          value=160, rarity="Legendary"),

    # ---- HANDS ----
    Armor(name="Worn Gloves", slot="Hands", stats=["ATK"], value=4, rarity="Common"),
    Armor(name="Sharp Gauntlets", slot="Hands", stats=["ATK", "CRIT"], value=0.02, rarity="Uncommon"),
    Armor(name="Assassin's Wraps", slot="Hands", stats=["CRIT", "COUNTER"], value=0.05, rarity="Rare"),
    Armor(name="Gauntlets of the Berserker", slot="Hands", stats=["ATK", "CRIT", "COUNTER"], value=45, rarity="Epic"),
    Armor(name="Fists of the Void", slot="Hands",
          stats=["HP", "ATK", "CRIT", "DODGE", "PARRY", "COUNTER", "COUNTER_PARRY"],
          value=120, rarity="Legendary"),
    # New Hands armors
    Armor(name="Leather Mitts", slot="Hands", stats=["ATK"], value=3, rarity="Common"),
    Armor(name="Runic Gloves", slot="Hands", stats=["ATK", "PARRY"], value=0.02, rarity="Uncommon"),
    Armor(name="Spellthief's Grips", slot="Hands", stats=["CRIT", "COUNTER_PARRY"], value=0.04, rarity="Rare"),
    Armor(name="Gauntlets of Annihilation", slot="Hands", stats=["ATK", "CRIT", "COUNTER_PARRY"], value=50, rarity="Epic"),
    Armor(name="Claws of the Primordial", slot="Hands",
          stats=["HP", "ATK", "CRIT", "DODGE", "PARRY", "COUNTER", "COUNTER_PARRY"],
          value=130, rarity="Legendary"),

    # ---- LEGS ----
    Armor(name="Cloth Leggings", slot="Legs", stats=["HP"], value=18, rarity="Common"),
    Armor(name="Swift Greaves", slot="Legs", stats=["DODGE"], value=0.03, rarity="Uncommon"),
    Armor(name="Windwalker Legguards", slot="Legs", stats=["DODGE", "COUNTER_PARRY"], value=0.02, rarity="Rare"),
    Armor(name="Titan Legplates", slot="Legs", stats=["HP", "ATK", "DODGE"], value=55, rarity="Epic"),
    Armor(name="Legs of the Endless Storm", slot="Legs",
          stats=["HP", "ATK", "CRIT", "DODGE", "PARRY", "COUNTER", "COUNTER_PARRY"],
          value=110, rarity="Legendary"),
    # New Legs armors
    Armor(name="Hide Trousers", slot="Legs", stats=["HP"], value=15, rarity="Common"),
    Armor(name="Strider's Chausses", slot="Legs", stats=["DODGE", "CRIT"], value=0.025, rarity="Uncommon"),
    Armor(name="Paladin's Poleyns", slot="Legs", stats=["HP", "PARRY", "COUNTER"], value=30, rarity="Rare"),
    Armor(name="Phantom Striders", slot="Legs", stats=["DODGE", "PARRY", "COUNTER_PARRY"], value=60, rarity="Epic"),
    Armor(name="Strides of the Infinite", slot="Legs",
          stats=["HP", "ATK", "CRIT", "DODGE", "PARRY", "COUNTER", "COUNTER_PARRY"],
          value=120, rarity="Legendary"),

    # ---- FEET ----
    Armor(name="Traveler's Boots", slot="Feet", stats=["DODGE"], value=0.015, rarity="Common"),
    Armor(name="Steel Sabatons", slot="Feet", stats=["HP", "COUNTER"], value=0.02, rarity="Uncommon"),
    Armor(name="Boots of Retribution", slot="Feet", stats=["COUNTER", "COUNTER_PARRY"], value=0.03, rarity="Rare"),
    Armor(name="Stormstep Sandals", slot="Feet", stats=["DODGE", "PARRY", "COUNTER"], value=40, rarity="Epic"),
    Armor(name="Sandals of the World Ender", slot="Feet",
          stats=["HP", "ATK", "CRIT", "DODGE", "PARRY", "COUNTER", "COUNTER_PARRY"],
          value=95, rarity="Legendary"),
    # New Feet armors
    Armor(name="Wool Socks", slot="Feet", stats=["HP"], value=8, rarity="Common"),
    Armor(name="Rogue's Treads", slot="Feet", stats=["DODGE", "CRIT"], value=0.02, rarity="Uncommon"),
    Armor(name="Greaves of Judgment", slot="Feet", stats=["HP", "PARRY", "COUNTER"], value=25, rarity="Rare"),
    Armor(name="Cloudwalker Slippers", slot="Feet", stats=["DODGE", "PARRY", "COUNTER_PARRY"], value=45, rarity="Epic"),
    Armor(name="Boots of the Final Step", slot="Feet",
          stats=["HP", "ATK", "CRIT", "DODGE", "PARRY", "COUNTER", "COUNTER_PARRY"],
          value=100, rarity="Legendary"),
]