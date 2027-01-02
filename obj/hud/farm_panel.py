"""The windows of the farm: work from the two sellers, a field for sale, and the quest list."""

import pygame

from obj.farm.fields import FIELDS
from obj.farm import ranch as pasture
from obj.farm.quests import GIVERS, MAX_LEVEL, level_span
from obj.hud.trade_panel import BAD, DIM, EDGE, GOLD, HEIGHT, MARGIN, TEXT, WIDTH, TradePanel
from obj.items.catalog import CROP_BY_SEED, CROPS, ITEMS

CARD, CARD_GAP = 78, 6
GOOD = (150, 190, 96)
SIZE_COLORS = {"Easy": (132, 164, 84), "Medium": (206, 158, 70), "Hard": (196, 88, 62)}
CROP_BY_NAME = {crop.name: crop for crop in CROPS.values()}


def days_words(days):
    return "today is the last day" if days <= 0 else f"{days} day{'s' if days > 1 else ''} left"


class FarmPanel(TradePanel):
    """Drawn like the trade window; `farm` is the game with its Farming side."""

    def __init__(self, hud):
        super().__init__(hud)
        self.farm = None
        self.giver = None
        self.field = None
        self.ranch_open = self.at_seller = False
        self._buttons = []  # (what it does, its place), as last drawn

    @property
    def is_open(self):
        return self.giver is not None or self.field is not None or self.ranch_open

    def _show(self, size):
        self._opened()
        self.hud.trade.close()
        self._buttons = []
        self.rect = pygame.Rect((0, 0), size)
        self._layout(self.hud.screen_size)

    def open_quests(self, giver):
        self._show((WIDTH, HEIGHT))
        self.giver, self.field = giver, None

    def open_field(self, key):
        self._show((560, 350))
        self.giver, self.field = None, key

    def open_ranch(self, at_seller):
        """The pasture: from its sign to look, at the seller's to pay."""
        self._show((680, HEIGHT))
        self.giver = self.field = None
        self.ranch_open, self.at_seller = True, at_seller

    def close(self):
        self.giver = self.field = None
        self.ranch_open = False

    def _layout(self, screen):
        size = screen.get_size() if hasattr(screen, "get_size") else screen
        self.rect.centerx = size[0] // 2
        self.rect.centery = (size[1] - self.hud.hud_height) // 2 + 6

    # ---- doing -----------------------------------------------------------
    def _hovered(self, position):
        if self._close_button().collidepoint(position):
            return "close"
        return next((what for what, rect in self._buttons if rect.collidepoint(position)), None)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.close()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            hit, farm = self._hovered(event.pos), self.farm
            if hit == "close" or not self.rect.collidepoint(event.pos):
                self.close()
            elif hit == "trade":
                giver = self.giver or pasture.SHOP
                self.close()
                farm.open_shop_window(giver)
            elif hit == "hand in":
                farm.hand_in_quest(self.giver)
            elif hit == "give up":
                farm.drop_quest(self.giver)
            elif hit == "start":
                if farm.start_field(self.field):
                    self.close()
            elif hit == "build":
                farm.ranch.build()
            elif hit == "hen":
                farm.ranch.buy_hen()
            elif isinstance(hit, int):
                farm.take_quest(farm.offers[self.giver][hit])
        return True

    # ---- drawing ---------------------------------------------------------
    def _press(self, screen, what, label, rect, hover, ready=True):
        fill = (130, 94, 44) if ready and hover == what else (99, 73, 39) if ready else (38, 33, 28)
        pygame.draw.rect(screen, fill, rect, border_radius=3)
        pygame.draw.rect(screen, (184, 132, 54) if ready else EDGE, rect, 1, border_radius=3)
        self._text(screen, label, TEXT if ready else DIM, center=rect.center)
        if ready:
            self._buttons.append((what, rect))

    def draw(self, screen):
        if not self.is_open:
            return
        self._layout(screen)
        shade = pygame.Surface(self.rect.inflate(14, 14).size, pygame.SRCALPHA)
        shade.fill((0, 0, 0, 120))
        screen.blit(shade, self.rect.inflate(14, 14))
        self.hud.draw_window(screen, self.rect)
        hover = self._hovered(pygame.mouse.get_pos())
        self._buttons = []
        close = self._close_button()
        pygame.draw.rect(screen, (99, 40, 28) if hover == "close" else (48, 24, 16), close)
        pygame.draw.rect(screen, EDGE, close, 1)
        self._text(screen, "X", TEXT, center=close.center)
        if self.giver is not None:
            self._draw_quests(screen, hover)
        elif self.ranch_open:
            self._draw_ranch(screen, hover)
        else:
            self._draw_field(screen, hover)

    def _draw_quests(self, screen, hover):
        farm, rect, hud = self.farm, self.rect, self.hud
        self._text(screen, f"Work for {GIVERS[self.giver]}", GOLD, hud.title_font,
                   center=(rect.centerx, rect.top + 56))
        self._press(screen, "trade", "Buy and sell", pygame.Rect(rect.left + MARGIN, rect.top + 44, 104, 26), hover)
        y = rect.top + 84
        active = farm.quests.get(self.giver)
        if active is not None:
            card = pygame.Rect(rect.left + MARGIN, y, rect.width - 2 * MARGIN, CARD)
            self._draw_card(screen, active, card, (64, 46, 24), True)
            ready = farm.quest_ready(self.giver)
            self._press(screen, "hand in", "Hand in", pygame.Rect(card.right - 116, card.top + 10, 104, 28), hover, ready)
            self._press(screen, "give up", "Give up", pygame.Rect(card.right - 116, card.top + 44, 104, 24), hover)
            y += CARD + CARD_GAP
        for i, quest in enumerate(farm.offers[self.giver]):
            card = pygame.Rect(rect.left + MARGIN, y, rect.width - 2 * MARGIN, CARD)
            self._draw_card(screen, quest, card, (22, 17, 13), False)
            self._press(screen, i, "Accept" if active is None else "One at a time",
                        pygame.Rect(card.right - 116, card.centery - 15, 104, 30), hover, active is None)
            y += CARD + CARD_GAP
        if not farm.offers[self.giver]:
            self._text(screen, "No more work today. Come back in the morning.", DIM, hud.font,
                       midtop=(rect.centerx, y + 20))

    def _draw_card(self, screen, quest, card, fill, active):
        hud = self.hud
        pygame.draw.rect(screen, fill, card)
        pygame.draw.rect(screen, (184, 132, 54) if active else EDGE, card, 1)
        pygame.draw.rect(screen, SIZE_COLORS[quest.size], (card.left + 1, card.top + 1, 4, card.height - 2))
        (name, count), *_ = quest.wants.items()
        box = pygame.Rect(card.left + 16, card.top + 15, 48, 48)
        pygame.draw.rect(screen, (9, 7, 6), box)
        pygame.draw.rect(screen, EDGE, box, 1)
        self._icon(screen, ITEMS[name], box)
        left = box.right + 14
        self._text(screen, quest.title, GOLD if active else TEXT, hud.font, topleft=(left, card.top + 8))
        have = min(count, hud.item_count(name))
        crop = CROP_BY_NAME.get(name)
        if active:
            words = f"{have} of {count}   -   {days_words(self.farm.days_left(quest))}"
        elif crop is not None:
            words = f"{quest.size}   -   {quest.days} days. {crop.english}, ripe in {crop.days} days."
        else:
            words = f"{quest.size}   -   {quest.days} days to make them"
        self._text(screen, words, GOOD if active and have >= count else DIM, topleft=(left, card.top + 32))
        seeds, many = quest.gift
        english = CROP_BY_SEED[seeds].name
        self._text(screen, f"Pays {quest.gold} gold, {quest.xp} farming XP, {many} {english} Seeds", TEXT,
                   topleft=(left, card.top + 53))

    def _draw_field(self, screen, hover):
        farm, rect, hud = self.farm, self.rect, self.hud
        field = FIELDS[self.field]
        self._text(screen, field.name, GOLD, hud.title_font, center=(rect.centerx, rect.top + 56))
        from obj.hud.hud import _wrap_text  # hud.py imports this module

        y = rect.top + 86
        for line in _wrap_text(hud.log_font, field.words, rect.width - 2 * MARGIN):
            self._text(screen, line, TEXT, midtop=(rect.centerx, y))
            y += 20
        y += 10
        if self.field in farm.field_work:
            self._text(screen, farm.field_state(self.field), GOLD, hud.title_font, midtop=(rect.centerx, y + 14))
            self._bar(screen, pygame.Rect(rect.left + 90, y + 64, rect.width - 180, 14),
                      1 - farm.hours_left(self.field) / field.hours)
            self._text(screen, "Sleeping makes the hours pass faster.", DIM, midtop=(rect.centerx, y + 92))
            return
        planks = hud.item_count("Planks")
        for words, fine in (
            (f"Farming level {field.level}   (you are {farm.player.farm_level})", farm.player.farm_level >= field.level),
            (f"{field.gold:,} gold   (you have {farm.player.gold:,})", farm.player.gold >= field.gold),
            (f"{field.planks} planks   (you have {planks})", planks >= field.planks),
        ):
            self._text(screen, words, GOOD if fine else BAD, hud.font, midtop=(rect.centerx, y))
            y += 27
        self._text(screen, f"The workers need {field.hours} hours.", DIM, midtop=(rect.centerx, y + 4))
        button = pygame.Rect(0, 0, 190, 34)
        button.midbottom = rect.centerx, rect.bottom - 40
        ready = farm.field_trouble(self.field) is None
        self._press(screen, "start", "Hire the workers" if ready else "Not yet", button, hover, ready)

    def _draw_ranch(self, screen, hover):
        farm, rect, hud, ranch = self.farm, self.rect, self.hud, self.farm.ranch
        self._text(screen, ranch.now.name, GOLD, hud.title_font, center=(rect.centerx, rect.top + 56))
        if self.at_seller:
            self._press(screen, "trade", "Buy and sell", pygame.Rect(rect.left + MARGIN, rect.top + 44, 104, 26), hover)
        self._text(screen, ranch.now.words, TEXT, midtop=(rect.centerx, rect.top + 84))
        left, right, y = rect.left + MARGIN, rect.centerx + 14, rect.top + 122
        # His hens, on the left.
        self._text(screen, f"Hens   {len(ranch.hens)} of {ranch.now.birds}", GOLD, hud.font, topleft=(left, y))
        row = y + 28
        today = farm.farm_day()
        for hen in ranch.hens:
            self._text(screen, hen.name, TEXT, topleft=(left, row))
            for k in range(5):
                self._heart(screen, left + 104 + k * 17, row + 8, hen.hearts >= (k + 1) * 20 - 10)
            state = "Hurt" if hen.hurt else "Stroked" if hen.petted == today else ""
            self._text(screen, state, BAD if hen.hurt else GOOD, topleft=(left + 200, row))
            row += 23
        if not ranch.hens:
            self._text(screen, "None yet." if ranch.stage else "Not in this wreck.", DIM, topleft=(left, row))
        if ranch.stage:
            self._text(screen, f"Food in the trough: {ranch.feed} of {ranch.now.birds * pasture.FEED_DAYS}",
                       BAD if ranch.hens and not ranch.feed else DIM, topleft=(left, rect.bottom - 122))
            if self.at_seller:
                room = len(ranch.hens) < ranch.now.birds
                button = pygame.Rect(left, rect.bottom - 92, 210, 34)
                self._press(screen, "hen", f"Buy a hen: {pasture.PRICE} gold" if room else "No room for more", button, hover,
                            room and farm.player.gold >= pasture.PRICE)
        # What can be built, on the right.
        stage = ranch.coming
        pygame.draw.line(screen, EDGE, (rect.centerx, y), (rect.centerx, rect.bottom - 58))
        if stage is None:
            self._text(screen, "Finished", GOLD, hud.font, topleft=(right, y))
            self._text(screen, "Nothing more to build.", DIM, topleft=(right, y + 28))
            return
        from obj.hud.hud import _wrap_text  # hud.py imports this module

        self._text(screen, f"Next: {stage.name}", GOLD, hud.font, topleft=(right, y))
        row = y + 28
        for line in _wrap_text(hud.log_font, stage.words, rect.right - MARGIN - right):
            self._text(screen, line, TEXT, topleft=(right, row))
            row += 19
        row += 12
        if ranch.work is not None:
            self._text(screen, ranch.words(), GOLD, hud.title_font, topleft=(right, row))
            self._bar(screen, pygame.Rect(right, row + 48, rect.right - MARGIN - right, 12),
                      1 - ranch.hours_left() / stage.hours)
            return
        planks = hud.item_count("Planks")
        for words, fine in (
            (f"Farming level {stage.level}   (you are {farm.player.farm_level})", farm.player.farm_level >= stage.level),
            (f"{stage.gold:,} gold   (you have {farm.player.gold:,})", farm.player.gold >= stage.gold),
            (f"{stage.planks} planks   (you have {planks})", planks >= stage.planks),
        ):
            self._text(screen, words, GOOD if fine else BAD, topleft=(right, row))
            row += 23
        self._text(screen, f"Takes {stage.hours} hours.", DIM, topleft=(right, row + 4))
        if self.at_seller:
            ready = ranch.trouble() is None
            self._press(screen, "build", ("Rebuild it" if ranch.stage == 0 else "Make it bigger") if ready else "Not yet",
                        pygame.Rect(right, rect.bottom - 92, 210, 34), hover, ready)
        else:
            self._text(screen, f"{pasture.KEEPER} in town can build it.", TEXT, topleft=(right, rect.bottom - 82))

    @staticmethod
    def _heart(screen, x, y, full):
        color = (206, 48, 54) if full else (58, 40, 36)
        pygame.draw.circle(screen, color, (x - 3, y - 2), 4)
        pygame.draw.circle(screen, color, (x + 3, y - 2), 4)
        pygame.draw.polygon(screen, color, ((x - 7, y), (x + 7, y), (x, y + 8)))

    @staticmethod
    def _bar(screen, rect, part):
        pygame.draw.rect(screen, (9, 7, 6), rect)
        inner = rect.inflate(-2, -2)
        inner.width = round(inner.width * max(0.0, min(1.0, part)))
        pygame.draw.rect(screen, (132, 164, 84), inner)
        pygame.draw.rect(screen, EDGE, rect, 1)

    def draw_journal(self, screen, content):
        """The quest list behind the HUD's quest button."""
        farm, hud = self.farm, self.hud
        if farm is None:
            return
        player, x, y = farm.player, content.left, content.top
        level = player.farm_level
        low, high = level_span(level)
        top = level >= MAX_LEVEL
        self._text(screen, f"Farming level {level}", GOLD, hud.font, topleft=(x, y))
        self._text(screen, "Master farmer" if top else f"{player.farm_xp} / {high} XP", DIM, topright=(content.right, y + 2))
        self._bar(screen, pygame.Rect(x, y + 24, content.width, 9), 1 if top else (player.farm_xp - low) / (high - low))
        y += 44
        for giver, keeper in GIVERS.items():
            quest = farm.quests.get(giver)
            if quest is None:
                place = "Binhi" if giver == "seeds" else "Gulayan"
                self._text(screen, f"{keeper} at {place} has work for you.", DIM, topleft=(x, y))
                y += 26
                continue
            (name, count), *_ = quest.wants.items()
            have = min(count, hud.item_count(name))
            self._text(screen, f"{keeper}: {quest.title}", TEXT, topleft=(x, y))
            words = f"{have} of {count}. Hand it in!" if have >= count else f"{have} of {count}, {days_words(farm.days_left(quest))}"
            self._text(screen, words, GOOD if have >= count else DIM, topleft=(x + 14, y + 19))
            y += 44
        y += 6
        pygame.draw.line(screen, EDGE, (x, y), (content.right, y))
        y += 10
        for key, field in FIELDS.items():
            self._text(screen, field.name, TEXT, topleft=(x, y))
            own = key in farm.own_fields
            self._text(screen, farm.field_state(key), GOOD if own else GOLD if key in farm.field_work else DIM,
                       topright=(content.right, y))
            y += 21
        self._text(screen, farm.ranch.now.name, TEXT, topleft=(x, y))
        self._text(screen, farm.ranch.words(), GOOD if farm.ranch.stage and farm.ranch.work is None else
                   GOLD if farm.ranch.work is not None else DIM, topright=(content.right, y))
