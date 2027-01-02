"""Who lives on the island: where they stay, what they do, and what they say."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Villager:
    key: str
    name: str
    look: str  # assets/char/npc/villager_<look>.png
    home: tuple  # where they appear in the morning and go at night
    lines: tuple  # said in turn when spoken to
    night_lines: tuple = ()
    roam: int = 8
    posts: tuple = ()  # places to walk between, instead of roaming freely
    stays_up: bool = False  # keeps watch at night instead of going home


VILLAGERS = (
    Villager(
        "townsman", "Isagani", "townsman", (99, 119), roam=10,
        lines=(
            "Welcome to Bayan. Walk in through the hut doors that stand open.",
            "Your farm is outside the wall. Leave by the south-west gate and follow the road.",
            "Your tools are on your belt. There are spares in the chest at home.",
            "Lost? Open the map. Every place on the island is marked there.",
        ),
    ),
    Villager(
        "elder", "Apo Lakan", "elder", (95, 121), roam=4,
        lines=(
            "Sit a while, child. The carved anito has watched this square longer than I have.",
            "The old temple in the north was built by hands no one remembers.",
            "Spirits rest in the burial jars. Pass them quietly.",
        ),
    ),
    Villager(
        "guard", "Dakila", "guard", (114, 112),
        posts=((114, 112), (109, 116), (104, 119)), stays_up=True,
        lines=(
            "The gate is safe on my watch.",
            "Put torches on your farm. They keep the dark away all night.",
        ),
        night_lines=(
            "Stay near the torches. I will keep the gate.",
            "Go home and sleep. The night belongs to other things.",
        ),
    ),
    Villager(
        "watchman", "Magat", "watchman", (86, 124),
        posts=((86, 124), (93, 127), (97, 128), (89, 120)), stays_up=True,
        lines=(
            "From the tall lookout you can see all the way to the ruins.",
            "I walk this square until sunrise. Someone must.",
        ),
        night_lines=("All quiet. So far.",),
    ),
    Villager(
        "guard_gate", "Lakandula", "spearman", (78, 128),
        posts=((78, 128), (80, 122), (86, 129)), stays_up=True,
        lines=(
            "Wolves keep to the forest and the old ruins. Do not go there without a sword.",
            "A kampilan is for cutting. Put it on your belt and ready it before you need it.",
        ),
        night_lines=(
            "The dead walk at night. If they follow you, bring them to us.",
            "We hold the south-west gate. Run here if you must.",
        ),
    ),
    Villager(
        "watch_square", "Sumakwel", "sentry", (101, 117),
        posts=((101, 117), (106, 121), (96, 117)), stays_up=True,
        lines=(
            "I have speared more of the dead than I can count.",
            "In the Gubat the wolves rise on two legs when the sun is gone.",
        ),
        night_lines=("Steel in hand, friend. They come in threes.",),
    ),
    Villager(
        "merchant", "Banog", "merchant", (99, 122), roam=3,
        lines=(
            "Binhi sells the seeds of every fruit. For vegetables and rice, go to Gulayan.",
            "Mang Tano at Alagaan dreams of the old pasture across from your house. Help him raise it.",
            "Aling Sinta and Mang Berto always need something grown. Ask them for work.",
            "The albularyo has a potion table. Spinach and a log, brewed together, close a wound.",
            "The general store buys almost anything. The others only want what they trade in.",
        ),
    ),
    Villager(
        "porter", "Silong", "porter", (104, 126), roam=12,
        lines=(
            "Careful! This basket has not fallen once in ten years.",
            "Docks to market, market to docks. My feet know every stone.",
        ),
    ),
    Villager(
        "fisher", "Agos", "fisher", (154, 109), roam=7,
        lines=(
            "Walk to the end of a pier and a boat will take you to the islands.",
            "The boats sail to Isla ng Guho, Munting Isla, and Hilagang Isla.",
            "Fill your watering can at any water. Even the sea, if you are not proud.",
        ),
    ),
    Villager(
        "farmer", "Luntian", "farmer", (24, 114), roam=8,
        lines=(
            "Till your field with a hoe, sow your seeds, then water them. Simple, and never easy.",
            "Plow wherever you like on your own land. The village is no place for a hoe.",
            "Water each plot once a day. Three dry nights and the crop is dead.",
            "Hold the button and pull your hoe along the row. Seeds and water go the same way.",
            "A scarecrow or a ring of garlic keeps the night out of your field.",
            "When the rice turns gold, the whole valley smells of it.",
        ),
    ),
    Villager(
        "planter", "Tala", "planter", (109, 74), roam=8,
        lines=(
            "The plateau gives good taro, but the stones! Bring a pickaxe.",
            "A golden mark over a plant means it is ready to pick.",
        ),
    ),
    Villager(
        "woodcutter", "Bagani", "woodcutter", (50, 95), roam=7,
        lines=(
            "Most trees fall after six to nine good blows.",
            "Swing from the shoulder. Let the axe do the work.",
            "Fell a tree, plant a sapling. The forest keeps count.",
        ),
    ),
    Villager(
        "hermit", "Matandang Alon", "hermit", (168, 172), roam=5,
        lines=(
            "Few people sail to Munting Isla. Fewer stay.",
            "I came for one night. That was thirty years ago.",
        ),
        night_lines=("Listen. The sea is telling the same story again.",),
    ),
)

GREETINGS = (  # from this hour on
    (4, "Magandang umaga!"),
    (11, "Magandang tanghali!"),
    (13, "Magandang hapon!"),
    (18, "Magandang gabi."),
)


def greeting(hour):
    """Good morning, noon, afternoon or evening."""
    text = GREETINGS[-1][1]
    for start, words in GREETINGS:
        if hour >= start:
            text = words
    return text
