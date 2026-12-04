"""A small isometric grid prototype with Diablo-style click-to-move controls."""

from collections import deque

import pygame

from obj.player.player import Player
from obj.pr_dummy.pr_dummy import PracticeDummy
from obj.tree.tree import Tree
from world_editor.world_data import (
    GRID_HEIGHT,
    GRID_WIDTH,
    HALF_TILE_HEIGHT,
    HALF_TILE_WIDTH,
    TILE_HEIGHT,
    TILE_WIDTH,
    load_tile_image,
    load_world,
    tile_reference_key,
)

FPS = 60
WINDOW_WIDTH = (GRID_WIDTH + GRID_HEIGHT) * HALF_TILE_WIDTH
WINDOW_HEIGHT = (GRID_WIDTH + GRID_HEIGHT) * HALF_TILE_HEIGHT
MELEE_DAMAGE = 10
MELEE_ATTACK_INTERVAL = 0.6
ATTACK_EFFECT_DURATION = 0.16

GRID_NEIGHBORS = (
    (1, 0),
    (-1, 0),
    (0, 1),
    (0, -1),
    (1, 1),
    (1, -1),
    (-1, 1),
    (-1, -1),
)

KEY_DIRECTIONS = {
    pygame.K_w: (0, -1),
    pygame.K_UP: (0, -1),
    pygame.K_s: (0, 1),
    pygame.K_DOWN: (0, 1),
    pygame.K_a: (-1, 0),
    pygame.K_LEFT: (-1, 0),
    pygame.K_d: (1, 0),
    pygame.K_RIGHT: (1, 0),
}


class GridGame:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption(
            "Warrior walk test | Hold left-click: move / attack | "
            "WASD / arrows: step"
        )
        self.clock = pygame.time.Clock()

        self.world = load_world()
        self.tile_images = {}
        self.tree = Tree()
        self.practice_dummy = PracticeDummy()
        spawn_x, spawn_y = self.find_open_spawn()
        self.player = Player(
            spawn_x,
            spawn_y,
            TILE_WIDTH,
            TILE_HEIGHT,
        )
        self.move_path = []
        self.hover_tile = None
        self.mouse_move_held = False
        self.mouse_destination = None
        self.held_movement_keys = set()
        self.attack_target = None
        self.attack_button_held = False
        self.attack_pending = False
        self.attack_cooldown = 0.0
        self.attack_effect_remaining = 0.0
        self.attack_effect_target = None

    def get_tile_image(self, asset_path):
        cache_key = tile_reference_key(asset_path)
        if cache_key not in self.tile_images:
            self.tile_images[cache_key] = load_tile_image(asset_path)
        return self.tile_images[cache_key]

    @staticmethod
    def is_inside_grid(grid_x, grid_y):
        return 0 <= grid_x < GRID_WIDTH and 0 <= grid_y < GRID_HEIGHT

    @staticmethod
    def tile_center(grid_x, grid_y):
        return (
            (grid_x - grid_y) * HALF_TILE_WIDTH
            + GRID_HEIGHT * HALF_TILE_WIDTH,
            (grid_x + grid_y + 1) * HALF_TILE_HEIGHT,
        )

    def pick_tile(self, screen_x, screen_y):
        for depth in range(GRID_WIDTH + GRID_HEIGHT - 2, -1, -1):
            for grid_y in range(GRID_HEIGHT - 1, -1, -1):
                grid_x = depth - grid_y
                if not self.is_inside_grid(grid_x, grid_y):
                    continue
                center_x, center_y = self.tile_center(grid_x, grid_y)
                if (
                    abs(screen_x - center_x) / HALF_TILE_WIDTH
                    + abs(screen_y - center_y) / HALF_TILE_HEIGHT
                    <= 1
                ):
                    return grid_x, grid_y
        return None

    def pick_practice_dummy(self, position):
        dummy_tiles = [
            (grid_x, grid_y)
            for grid_y, row in enumerate(self.world["tiles"])
            for grid_x, tile in enumerate(row)
            if tile["practice_dummy"]
        ]
        dummy_tiles.sort(
            key=lambda tile: (tile[0] + tile[1], tile[0]),
            reverse=True,
        )
        for grid_x, grid_y in dummy_tiles:
            rectangle = self.practice_dummy.get_rect(
                self.tile_center(grid_x, grid_y)
            ).inflate(8, 8)
            if rectangle.collidepoint(position):
                return grid_x, grid_y
        return None

    def move_player_to(self, destination):
        if destination is None:
            return
        target_x, target_y = destination
        if not self.is_inside_grid(target_x, target_y):
            return
        start = (round(self.player.x), round(self.player.y))
        path = self.find_path(start, destination)
        if path is None:
            return
        self.move_path = path
        if self.move_path:
            self.player.move_to(self.move_path.pop(0))
        else:
            self.player.move_to(destination)

    def update_mouse_move(self, destination):
        if (
            not self.mouse_move_held
            or self.attack_target is not None
            or destination is None
            or destination == self.mouse_destination
        ):
            return
        self.mouse_destination = destination
        self.move_player_to(destination)

    def is_blocked(self, grid_x, grid_y):
        tile = self.world["tiles"][grid_y][grid_x]
        return tile["tree"] or tile["practice_dummy"]

    def is_in_attack_range(self, target):
        player_tile = (round(self.player.x), round(self.player.y))
        distance = max(
            abs(player_tile[0] - target[0]),
            abs(player_tile[1] - target[1]),
        )
        return distance == 1

    def move_player_into_attack_range(self, target):
        start = (round(self.player.x), round(self.player.y))
        if self.is_in_attack_range(target):
            self.move_path = []
            if self.player.move_target is not None:
                self.player.move_to(start)
            return True

        options = []
        for offset_x, offset_y in GRID_NEIGHBORS:
            destination = (
                target[0] + offset_x,
                target[1] + offset_y,
            )
            if (
                not self.is_inside_grid(*destination)
                or self.is_blocked(*destination)
            ):
                continue
            path = self.find_path(start, destination)
            if path is not None:
                options.append((destination, path))

        if not options:
            return False

        destination, path = min(
            options,
            key=lambda option: (len(option[1]), option[0]),
        )
        self.move_path = path
        if self.move_path:
            self.player.move_to(self.move_path.pop(0))
        else:
            self.player.move_to(destination)
        return True

    def start_attack(self, target):
        self.attack_target = target
        self.attack_button_held = True
        self.attack_pending = True
        self.attack_cooldown = 0.0
        if not self.move_player_into_attack_range(target):
            self.cancel_attack()

    def cancel_attack(self):
        self.attack_target = None
        self.attack_button_held = False
        self.attack_pending = False

    def update_attack(self, delta_seconds):
        self.attack_cooldown = max(
            0.0,
            self.attack_cooldown - delta_seconds,
        )
        self.attack_effect_remaining = max(
            0.0,
            self.attack_effect_remaining - delta_seconds,
        )
        if self.attack_target is None:
            return

        target_x, target_y = self.attack_target
        if not self.world["tiles"][target_y][target_x]["practice_dummy"]:
            self.cancel_attack()
            return
        if self.player.move_target is not None or self.move_path:
            return
        if not self.is_in_attack_range(self.attack_target):
            if not self.move_player_into_attack_range(self.attack_target):
                self.cancel_attack()
            return
        if not self.attack_pending and not self.attack_button_held:
            self.cancel_attack()
            return
        if self.attack_cooldown > 0:
            return

        damage = self.practice_dummy.take_damage(MELEE_DAMAGE)
        self.attack_pending = False
        self.attack_cooldown = MELEE_ATTACK_INTERVAL
        if damage:
            self.attack_effect_target = self.attack_target
            self.attack_effect_remaining = ATTACK_EFFECT_DURATION
            delta_x = target_x - self.player.x
            delta_y = target_y - self.player.y
            self.player.attack(delta_x, delta_y)
        if not self.attack_button_held:
            self.attack_target = None

    def find_open_spawn(self):
        center = (GRID_WIDTH // 2, GRID_HEIGHT // 2)
        candidates = sorted(
            (
                (grid_x, grid_y)
                for grid_y in range(GRID_HEIGHT)
                for grid_x in range(GRID_WIDTH)
            ),
            key=lambda point: (
                abs(point[0] - center[0]) + abs(point[1] - center[1])
            ),
        )
        for grid_x, grid_y in candidates:
            if not self.is_blocked(grid_x, grid_y):
                return grid_x, grid_y
        raise ValueError("The world has no open tile for the player to spawn on.")

    def find_path(self, start, destination):
        if (
            not self.is_inside_grid(*destination)
            or self.is_blocked(*destination)
            or self.is_blocked(*start)
        ):
            return None

        frontier = deque([start])
        previous = {start: None}
        while frontier:
            current = frontier.popleft()
            if current == destination:
                break
            for direction_x, direction_y in GRID_NEIGHBORS:
                neighbor = (
                    current[0] + direction_x,
                    current[1] + direction_y,
                )
                if (
                    not self.is_inside_grid(*neighbor)
                    or neighbor in previous
                    or self.is_blocked(*neighbor)
                ):
                    continue
                if direction_x and direction_y and (
                    self.is_blocked(
                        current[0] + direction_x,
                        current[1],
                    )
                    or self.is_blocked(
                        current[0],
                        current[1] + direction_y,
                    )
                ):
                    continue
                previous[neighbor] = current
                frontier.append(neighbor)

        if destination not in previous:
            return None

        path = []
        current = destination
        while current != start:
            path.append(current)
            current = previous[current]
        path.reverse()
        return path

    def pressed_direction(self):
        direction_x = sum(
            KEY_DIRECTIONS[key][0] for key in self.held_movement_keys
        )
        direction_y = sum(
            KEY_DIRECTIONS[key][1] for key in self.held_movement_keys
        )
        return (
            max(-1, min(1, direction_x)),
            max(-1, min(1, direction_y)),
        )

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False
            if event.key in KEY_DIRECTIONS:
                self.cancel_attack()
                self.mouse_move_held = False
                self.mouse_destination = None
                self.held_movement_keys.add(event.key)
                direction = self.pressed_direction()
                if direction != (0, 0):
                    self.move_player_to(
                        (
                            round(self.player.x) + direction[0],
                            round(self.player.y) + direction[1],
                        )
                    )
        elif event.type == pygame.KEYUP:
            self.held_movement_keys.discard(event.key)
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.held_movement_keys.clear()
            self.mouse_move_held = False
            self.mouse_destination = None
            self.cancel_attack()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.mouse_move_held = True
            self.mouse_destination = None
            target = self.pick_practice_dummy(event.pos)
            if target is None:
                tile = self.pick_tile(*event.pos)
                if (
                    tile is not None
                    and self.world["tiles"][tile[1]][tile[0]][
                        "practice_dummy"
                    ]
                ):
                    target = tile
            if target is None:
                self.cancel_attack()
                self.update_mouse_move(self.pick_tile(*event.pos))
            else:
                self.start_attack(target)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.mouse_move_held = False
            self.mouse_destination = None
            self.attack_button_held = False
        return True

    def update(self, delta_seconds):
        self.practice_dummy.update(delta_seconds)
        self.hover_tile = self.pick_tile(*pygame.mouse.get_pos())
        self.update_mouse_move(self.hover_tile)
        self.player.update(
            delta_seconds,
            continue_walking=bool(self.move_path),
        )
        if self.player.move_target is None and self.move_path:
            self.player.move_to(self.move_path.pop(0))
        self.update_attack(delta_seconds)

    def draw_grid(self):
        self.screen.fill("#111012")
        for depth in range(GRID_WIDTH + GRID_HEIGHT - 1):
            for grid_y in range(GRID_HEIGHT):
                grid_x = depth - grid_y
                if not self.is_inside_grid(grid_x, grid_y):
                    continue
                center_x, center_y = self.tile_center(grid_x, grid_y)
                points = [
                    (center_x, center_y - HALF_TILE_HEIGHT),
                    (center_x + HALF_TILE_WIDTH, center_y),
                    (center_x, center_y + HALF_TILE_HEIGHT),
                    (center_x - HALF_TILE_WIDTH, center_y),
                ]
                tile = self.world["tiles"][grid_y][grid_x]
                if tile["ground"] is None:
                    pygame.draw.polygon(self.screen, "#171618", points)
                else:
                    ground = self.get_tile_image(tile["ground"])
                    self.screen.blit(
                        ground,
                        ground.get_rect(center=(center_x, center_y)),
                    )
                if tile["overlay"] is not None:
                    overlay = self.get_tile_image(tile["overlay"])
                    self.screen.blit(
                        overlay,
                        overlay.get_rect(center=(center_x, center_y)),
                    )

        if self.hover_tile is not None:
            center_x, center_y = self.tile_center(*self.hover_tile)
            points = [
                (center_x, center_y - HALF_TILE_HEIGHT),
                (center_x + HALF_TILE_WIDTH, center_y),
                (center_x, center_y + HALF_TILE_HEIGHT),
                (center_x - HALF_TILE_WIDTH, center_y),
            ]
            pygame.draw.polygon(self.screen, "#c4a66e", points, width=2)

        drawables = []
        for grid_y, row in enumerate(self.world["tiles"]):
            for grid_x, tile in enumerate(row):
                if tile["tree"]:
                    drawables.append(
                        (
                            grid_x + grid_y,
                            grid_x,
                            "tree",
                            self.tile_center(grid_x, grid_y),
                        )
                    )
                if tile["practice_dummy"]:
                    drawables.append(
                        (
                            grid_x + grid_y,
                            grid_x,
                            "practice_dummy",
                            self.tile_center(grid_x, grid_y),
                        )
                    )
        drawables.append(
            (
                self.player.x + self.player.y,
                self.player.x,
                "player",
                self.tile_center(self.player.x, self.player.y),
            )
        )
        for _, _, drawable_type, ground_position in sorted(drawables):
            if drawable_type == "tree":
                self.tree.draw(self.screen, ground_position)
            elif drawable_type == "practice_dummy":
                self.practice_dummy.draw(self.screen, ground_position)
            else:
                self.player.draw(self.screen, ground_position)
        if self.attack_effect_remaining and self.attack_effect_target:
            target_x, target_y = self.tile_center(*self.attack_effect_target)
            color_strength = round(
                140
                * self.attack_effect_remaining
                / ATTACK_EFFECT_DURATION
            )
            pygame.draw.line(
                self.screen,
                (255, 180 + color_strength // 2, color_strength),
                (target_x - 7, target_y - 36),
                (target_x + 7, target_y - 22),
                width=2,
            )
        pygame.display.flip()

    def run(self):
        running = True
        try:
            while running:
                delta_seconds = min(self.clock.tick(FPS) / 1000.0, 0.05)
                for event in pygame.event.get():
                    running = self.handle_event(event) and running
                self.update(delta_seconds)
                self.draw_grid()
        except KeyboardInterrupt:
            pass
        finally:
            pygame.quit()


def main():
    GridGame().run()


if __name__ == "__main__":
    main()
