"""The window for buying, selling and making things."""

import pygame

from obj.hud.chest_panel import draw_item_count, draw_quality, loot_icon
from obj.farm.quests import GIVERS
from obj.items.catalog import ITEMS, STATIONS, UPGRADES, make_item, sell_price

CELL, GAP, COLUMNS, ROWS = 42, 4, 8, 5
WIDTH, HEIGHT = 920, 470
MARGIN = 54  # room for the carved frame
TEXT, DIM, GOLD, BAD = (238, 222, 186), (176, 148, 108), (244, 196, 92), (206, 92, 66)
EDGE, FILL = (104, 66, 34), (9, 7, 6)
MANY = 5  # how many a Shift-click buys


class TradePanel:
    def __init__(self, hud):
        self.hud = hud
        self.shop = None
        self.station = None
        self.player = None
        self.recipe = 0
        self.tab = None
        self.on_sold = None
        self.on_brew = None  # called instead of packing what needs hours in a jar
        self.ask_quests = None  # opens the keeper's quests, for the shops that have them
        self.rect = pygame.Rect(0, 0, WIDTH, HEIGHT)

    @property
    def is_open(self):
        return self.shop is not None or self.station is not None

    def open_shop(self, shop, player, on_sold=None):
        self._opened()
        self.shop, self.station = shop, None
        self.player, self.on_sold = player, on_sold

    def open_station(self, station, player):
        self._opened()
        self.shop, self.station = None, station
        self.player, self.recipe = player, 0
        self.tab = next(iter(self.tabs()), None)

    def _opened(self):
        self.hud.panel_key = None
        self.hud.chest_panel.close()
        self.hud._clear_panel_hover()

    def close(self):
        self.shop = self.station = None

    # ---- places ----------------------------------------------------------
    def _layout(self, screen):
        self.rect.centerx = screen.get_width() // 2
        self.rect.centery = (screen.get_height() - self.hud.hud_height) // 2 + 6

    def _cell(self, side, index):
        width = COLUMNS * (CELL + GAP) - GAP
        left = self.rect.left + MARGIN if side == 0 else self.rect.right - MARGIN - width
        return pygame.Rect(
            left + index % COLUMNS * (CELL + GAP),
            self.rect.top + 108 + index // COLUMNS * (CELL + GAP),
            CELL, CELL,
        )

    def tabs(self):
        """The kinds of things made here, if they are sorted into kinds."""
        recipes = STATIONS[self.station][1].values()
        return list(dict.fromkeys(r["tab"] for r in recipes if r["tab"]))

    def shown(self):
        """The recipes in view, as (number, recipe)."""
        recipes = enumerate(STATIONS[self.station][1].values())
        return [(i, r) for i, r in recipes if self.tab is None or r["tab"] == self.tab]

    def _tab(self, index):
        return pygame.Rect(self.rect.left + MARGIN + index * 79, self.rect.top + 80, 75, 24)

    def _row(self, index):
        """The place of the recipe that is index-th in view."""
        top, step = (110, 40) if self.tab is not None else (86, 47)
        return pygame.Rect(
            self.rect.left + MARGIN, self.rect.top + top + index * step, 380, step - 4
        )

    def _craft_button(self):
        return pygame.Rect(self.rect.right - 254, self.rect.bottom - 92, 180, 36)

    def _quest_button(self):
        return pygame.Rect(self.rect.left + MARGIN, self.rect.top + 44, 104, 26)

    def _close_button(self):
        return pygame.Rect(self.rect.right - MARGIN - 26, self.rect.top + 44, 26, 26)

    def _hovered(self, position):
        """("buy", name), ("sell", item), ("recipe", number), "craft" or None."""
        if self._close_button().collidepoint(position):
            return "close"
        if self.shop is not None:
            if self._gives_quests() and self._quest_button().collidepoint(position):
                return "quests"
            for i, name in enumerate(self.shop.stock[: COLUMNS * ROWS]):
                if self._cell(0, i).collidepoint(position):
                    return "buy", name
            for i, item in enumerate(self.hud.inventory[: COLUMNS * ROWS]):
                if self._cell(1, i).collidepoint(position):
                    return "sell", item
        elif self.station is not None:
            for i, name in enumerate(self.tabs()):
                if self._tab(i).collidepoint(position):
                    return "tab", name
            for i, (number, _) in enumerate(self.shown()):
                if self._row(i).collidepoint(position):
                    return "recipe", number
            if self._craft_button().collidepoint(position):
                return "craft"
        return None

    # ---- doing -----------------------------------------------------------
    def handle_event(self, event):
        """Everything goes to this window while it is open."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.close()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            hit = self._hovered(event.pos)
            many = bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
            if hit == "close" or not self.rect.collidepoint(event.pos):
                self.close()
            elif hit == "quests":
                self.ask_quests(self.shop.key)
            elif hit == "craft":
                self.craft()
            elif hit is not None and hit[0] == "buy":
                self.buy(hit[1], MANY if many else 1)
            elif hit is not None and hit[0] == "sell":
                self.sell(hit[1], hit[1].get("count", 1) if many else 1)
            elif hit is not None and hit[0] == "tab":
                self.tab = hit[1]
                self.recipe = self.shown()[0][0]
            elif hit is not None:
                self.recipe = hit[1]
        return True

    def _gives_quests(self):
        """Whether the keeper has a second window: quests, or the pasture."""
        return self.ask_quests is not None and (self.shop.key in GIVERS or self.shop.key == "animals")

    def buy(self, name, count=1):
        item = make_item(name)
        bought = 0
        while (
            bought < count
            and self.player.gold >= ITEMS[name]["buy"]
            and self.hud.has_room_for(item)
        ):
            self.player.gold -= ITEMS[name]["buy"]
            self.hud.add_to_inventory(dict(item))
            bought += 1
        if bought:
            self.hud.add_message(f"You buy {name}{f' x{bought}' if bought > 1 else ''}.")
        elif not self.hud.has_room_for(item):
            self.hud.add_message("Your pack is full.")
        else:
            self.hud.add_message("You do not have enough gold.")
        return bought

    def takes(self, item):
        """Whether this shop buys such an item."""
        return sell_price(item) > 0 and ITEMS[item["name"]]["group"] in self.shop.buys

    def sell(self, item, count=1):
        if not self.takes(item):
            self.hud.add_message(f"{self.shop.keeper} does not want that.")
            return 0
        count = min(count, item.get("count", 1))
        gold = sell_price(item) * count
        self.player.gold += gold
        item["count"] = item.get("count", 1) - count
        if item["count"] <= 0:
            # By identity: two stacks of a crop may look alike.
            self.hud.inventory[:] = [entry for entry in self.hud.inventory if entry is not item]
        self.hud.add_message(
            f"You sell {item.get('title', item['name'])}{f' x{count}' if count > 1 else ''} for {gold} gold."
        )
        if self.on_sold is not None:
            self.on_sold(count)
        return count

    def _tool_for(self, recipe):
        """The carried tool that an upgrade would change."""
        wanted = UPGRADES[recipe["upgrade"]][0]
        for item in self.hud.item_slots + self.hud.inventory:
            if item is not None and item["name"] == wanted and "title" not in item:
                return item
        return None

    def is_known(self, recipe):
        return getattr(self.player, "farm_level", 1) >= recipe["level"]

    def can_craft(self, recipe):
        return self.is_known(recipe) and self.hud.has_items(recipe["ingredients"]) and (
            recipe["upgrade"] is None or self._tool_for(recipe) is not None
        )

    def craft(self):
        recipe = list(STATIONS[self.station][1].values())[self.recipe]
        if not self.is_known(recipe):
            self.hud.add_message(f"You need farming level {recipe['level']} for that.")
            return False
        if recipe["upgrade"] is not None and self._tool_for(recipe) is None:
            tool = UPGRADES[recipe["upgrade"]][0].lower()
            self.hud.add_message(f"You have no plain {tool} to improve.")
            return False
        if not self.hud.has_items(recipe["ingredients"]):
            self.hud.add_message("You don't have the materials.")
            return False
        if recipe["hours"] and self.on_brew is not None:
            self.hud.consume_items(recipe["ingredients"])
            self.on_brew(recipe)
            self.close()
            return True
        if recipe["upgrade"] is not None:
            _, title, words, changes = UPGRADES[recipe["upgrade"]]
            tool = self._tool_for(recipe)
            self.hud.consume_items(recipe["ingredients"])
            tool.update(changes, title=title, description=words)
        else:
            made = make_item(recipe["name"], recipe["makes"])
            if not self.hud.has_room_for(made):
                self.hud.add_message("Your pack is full.")
                return False
            self.hud.consume_items(recipe["ingredients"])
            self.hud.add_to_inventory(made)
        many = f" x{recipe['makes']}" if recipe["makes"] > 1 else ""
        self.hud.add_message(f"You make {recipe['name']}{many}.")
        return True

    # ---- drawing ---------------------------------------------------------
    def _text(self, screen, text, color, font=None, **place):
        surface = (font or self.hud.log_font).render(text, True, color)
        screen.blit(surface, surface.get_rect(**place))

    def _icon(self, screen, item, cell, faded=False):
        icon = self.hud._slot_icon(loot_icon(item["icon"]), cell)
        if faded:
            icon = icon.copy()
            icon.set_alpha(105)
        screen.blit(icon, icon.get_rect(center=cell.center))

    def draw(self, screen):
        if not self.is_open:
            return
        self._layout(screen)
        shade = pygame.Surface(self.rect.inflate(14, 14).size, pygame.SRCALPHA)
        shade.fill((0, 0, 0, 120))
        screen.blit(shade, self.rect.inflate(14, 14))
        self.hud.draw_window(screen, self.rect)
        hover = self._hovered(pygame.mouse.get_pos())
        close = self._close_button()
        pygame.draw.rect(screen, (99, 40, 28) if hover == "close" else (48, 24, 16), close)
        pygame.draw.rect(screen, EDGE, close, 1)
        self._text(screen, "X", TEXT, center=close.center)
        if self.shop is not None:
            self._draw_shop(screen, hover)
        else:
            self._draw_station(screen, hover)

    def _draw_shop(self, screen, hover):
        shop, rect = self.shop, self.rect
        self._text(screen, f"{shop.name} - {shop.trade}", GOLD, self.hud.title_font,
                   center=(rect.centerx, rect.top + 56))
        if self._gives_quests():
            button = self._quest_button()
            pygame.draw.rect(screen, (130, 94, 44) if hover == "quests" else (99, 73, 39), button, border_radius=3)
            pygame.draw.rect(screen, (184, 132, 54), button, 1, border_radius=3)
            self._text(screen, "Quests" if self.shop.key in GIVERS else "Pastulan", TEXT, self.hud.font, center=button.center)
        self._text(screen, "For sale", DIM, topleft=(self._cell(0, 0).left, rect.top + 86))
        self._text(screen, "Your pack", DIM, topleft=(self._cell(1, 0).left, rect.top + 86))
        self._text(screen, f"{self.player.gold} gold", GOLD, self.hud.font,
                   bottomright=(self._cell(1, 7).right, rect.top + 105))
        for side in (0, 1):
            for i in range(COLUMNS * ROWS):
                cell = self._cell(side, i)
                pygame.draw.rect(screen, FILL, cell)
                pygame.draw.rect(screen, EDGE, cell, 1)
        for i, name in enumerate(shop.stock[: COLUMNS * ROWS]):
            cell = self._cell(0, i)
            if hover == ("buy", name):
                pygame.draw.rect(screen, (60, 44, 24), cell.inflate(-2, -2))
            self._icon(screen, ITEMS[name], cell, ITEMS[name]["buy"] > self.player.gold)
        for i, item in enumerate(self.hud.inventory[: COLUMNS * ROWS]):
            cell = self._cell(1, i)
            if hover is not None and hover[0] == "sell" and hover[1] is item:
                pygame.draw.rect(screen, (60, 44, 24), cell.inflate(-2, -2))
            self._icon(screen, item, cell, not self.takes(item))
            draw_quality(screen, cell, item)
            if item.get("count", 1) > 1:
                draw_item_count(screen, cell, item["count"], self.hud.log_font, 2, 1)
        y = rect.top + 350
        if hover is not None and hover[0] == "buy":
            spec = ITEMS[hover[1]]
            enough = spec["buy"] <= self.player.gold
            self._text(screen, f"{hover[1]}:  {spec['buy']} gold", GOLD if enough else BAD,
                       self.hud.font, midtop=(rect.centerx, y))
            self._text(screen, spec["description"], TEXT, midtop=(rect.centerx, y + 24))
        elif hover is not None and hover[0] == "sell":
            item = hover[1]
            takes = self.takes(item)
            words = f"sells for {sell_price(item)} gold" if takes else "not wanted here"
            self._text(screen, f"{item.get('title', item['name'])}:  {words}", GOLD if takes else BAD,
                       self.hud.font, midtop=(rect.centerx, y))
            self._text(screen, item.get("description", ""), TEXT, midtop=(rect.centerx, y + 24))
        else:
            self._text(screen, f"{shop.keeper}: \"{shop.welcome}\"", TEXT, midtop=(rect.centerx, y + 4))
            self._text(screen, "Click to buy or sell one. Shift-click to buy 5 or sell the whole stack.",
                       DIM, midtop=(rect.centerx, y + 26))

    def _draw_station(self, screen, hover):
        name, recipes = STATIONS[self.station]
        rect = self.rect
        self._text(screen, name, GOLD, self.hud.title_font, center=(rect.centerx, rect.top + 56))
        recipes = list(recipes.values())
        for i, tab in enumerate(self.tabs()):
            box, chosen = self._tab(i), tab == self.tab
            fill = (99, 73, 39) if chosen else (48, 36, 22) if hover == ("tab", tab) else (28, 21, 15)
            pygame.draw.rect(screen, fill, box)
            pygame.draw.rect(screen, (184, 132, 54) if chosen else EDGE, box, 1)
            self._text(screen, tab, TEXT if chosen else DIM, center=box.center)
        for i, (number, recipe) in enumerate(self.shown()):
            row = self._row(i)
            ready = self.can_craft(recipe)
            chosen = number == self.recipe
            fill = (64, 46, 24) if chosen else (40, 30, 20) if hover == ("recipe", number) else (22, 17, 13)
            pygame.draw.rect(screen, fill, row)
            pygame.draw.rect(screen, (184, 132, 54) if chosen else EDGE, row, 1)
            box = pygame.Rect(row.left + 4, row.top + 1, 38, row.height - 2)
            self._icon(screen, self._shown(recipe), box, not ready)
            many = f" x{recipe['makes']}" if recipe["makes"] > 1 else ""
            self._text(screen, recipe["name"] + many, TEXT if ready else DIM, self.hud.font,
                       midleft=(box.right + 10, row.centery))
        recipe = recipes[self.recipe]
        left, y = rect.left + 466, rect.top + 92
        self._text(screen, recipe["name"], GOLD, self.hud.font, topleft=(left, y))
        y += 28
        from obj.hud.hud import _wrap_text  # hud.py imports this module

        for line in _wrap_text(self.hud.log_font, recipe["effect"], 380):
            self._text(screen, line, TEXT, topleft=(left, y))
            y += 19
        if recipe["hours"]:
            self._text(screen, f"Takes {recipe['hours']} hours in the jar.", GOLD, topleft=(left, y))
            y += 19
        y += 12
        needs = [(n, c, self.hud.item_count(n)) for n, c in recipe["ingredients"]]
        if recipe["upgrade"] is not None:
            needs.append((f"Plain {UPGRADES[recipe['upgrade']][0]}", 1, int(self._tool_for(recipe) is not None)))
        for need, count, have in needs:
            spec = ITEMS[need.removeprefix("Plain ")]
            box = pygame.Rect(left, y, 36, 36)
            pygame.draw.rect(screen, FILL, box)
            pygame.draw.rect(screen, EDGE, box, 1)
            self._icon(screen, spec, box, have < count)
            self._text(screen, f"{need}   {have} / {count}", TEXT if have >= count else BAD,
                       midleft=(box.right + 10, box.centery))
            y += 42
        ready, button = self.can_craft(recipe), self._craft_button()
        fill = (130, 94, 44) if ready and hover == "craft" else (99, 73, 39) if ready else (38, 33, 28)
        pygame.draw.rect(screen, fill, button, border_radius=3)
        pygame.draw.rect(screen, (184, 132, 54) if ready else EDGE, button, 1, border_radius=3)
        self._text(screen, (("Fill the jar" if recipe["hours"] else "Make") if ready else "Materials missing"
                            if self.is_known(recipe) else f"Farming level {recipe['level']}"), TEXT if ready else DIM,
                   self.hud.font, center=button.center)

    @staticmethod
    def _shown(recipe):
        name = UPGRADES[recipe["upgrade"]][0] if recipe["upgrade"] else recipe["name"]
        return ITEMS[name]
