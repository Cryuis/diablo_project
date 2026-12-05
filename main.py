"""A small isometric grid prototype with Diablo-style click-to-move controls."""

from collections import deque
import heapq
import math

import pygame

from obj.fence.fence import FENCE_VARIANTS, Fence
from obj.player.player import Player
from obj.pr_dummy.pr_dummy import PracticeDummy
from obj.tent.tent import TENT_VARIANTS, Tent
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
WORLD_PIXEL_WIDTH = (GRID_WIDTH + GRID_HEIGHT) * HALF_TILE_WIDTH
WORLD_PIXEL_HEIGHT = (GRID_WIDTH + GRID_HEIGHT) * HALF_TILE_HEIGHT
MAX_WINDOW_WIDTH = 1280
MAX_WINDOW_HEIGHT = 720
# The view shrinks to fit small worlds; otherwise the camera scrolls.
WINDOW_WIDTH = min(MAX_WINDOW_WIDTH, WORLD_PIXEL_WIDTH)
WINDOW_HEIGHT = min(MAX_WINDOW_HEIGHT, WORLD_PIXEL_HEIGHT)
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
            "Diablo Remake | Hold left-click: move / attack | "
            "Shift+click: stand & attack | WASD / arrows: step"
        )
        self.clock = pygame.time.Clock()
        self.world_surface = pygame.Surface(
            (WORLD_PIXEL_WIDTH, WORLD_PIXEL_HEIGHT)
        )
        self.camera_x = 0
        self.camera_y = 0

        self.world = load_world()
        self.tile_images = {}
        self.tree = Tree()
        self.practice_dummy = PracticeDummy()
        self.fence = Fence()
        self.tent = Tent(sheet=self.fence.sheet)
        spawn_x, spawn_y = self.find_open_spawn()
        self.player = Player(
            spawn_x,
            spawn_y,
            TILE_WIDTH,
            TILE_HEIGHT,
        )
        self.center_camera_on_player()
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

    def camera_limits(self):
        return (
            max(0, WORLD_PIXEL_WIDTH - WINDOW_WIDTH),
            max(0, WORLD_PIXEL_HEIGHT - WINDOW_HEIGHT),
        )

    def clamp_camera(self, camera_x, camera_y):
        limit_x, limit_y = self.camera_limits()
        return (
            max(0, min(limit_x, round(camera_x))),
            max(0, min(limit_y, round(camera_y))),
        )

    def center_camera_on_player(self):
        player_x, player_y = self.tile_center(
            self.player.x,
            self.player.y,
        )
        self.camera_x, self.camera_y = self.clamp_camera(
            player_x - WINDOW_WIDTH / 2,
            player_y - WINDOW_HEIGHT / 2,
        )

    def screen_to_world(self, position):
        """Convert window coordinates into world-surface coordinates."""
        return (
            position[0] + getattr(self, "camera_x", 0),
            position[1] + getattr(self, "camera_y", 0),
        )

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

    @staticmethod
    def screen_to_grid(screen_x, screen_y):
        dx = (screen_x / HALF_TILE_WIDTH) - GRID_HEIGHT
        dy = (screen_y / HALF_TILE_HEIGHT) - 1
        return (dx + dy) / 2, (dy - dx) / 2

    def nearest_tile(self, screen_x, screen_y):
        grid_x, grid_y = self.screen_to_grid(screen_x, screen_y)
        return (
            max(0, min(GRID_WIDTH - 1, round(grid_x))),
            max(0, min(GRID_HEIGHT - 1, round(grid_y))),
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

    def is_player_attacking(self):
        return (
            getattr(
                getattr(self.player, "animation", None),
                "attack_frame",
                None,
            )
            is not None
        )

    def current_step_tile(self):
        move_target = getattr(self.player, "move_target", None)
        if move_target is not None:
            return (round(move_target[0]), round(move_target[1]))
        return (round(self.player.x), round(self.player.y))

    def move_player_to(self, destination):
        if destination is None:
            return
        target_x, target_y = destination
        if not self.is_inside_grid(target_x, target_y):
            return
        start = self.current_step_tile()
        if destination == start:
            self.move_path = []
            return
        path = self.find_path(start, destination)
        if path is None:
            fallback = self.find_closest_reachable_tile(start, destination)
            if fallback is None or fallback == start:
                return
            path = self.find_path(start, fallback)
            if path is None:
                return
        self.move_path = path
        if (
            getattr(self.player, "move_target", None) is None
            and not self.is_player_attacking()
            and self.move_path
        ):
            self.player.move_to(self.move_path.pop(0))

    def find_closest_reachable_tile(self, start, goal):
        if self.is_blocked(*start):
            return None
        frontier = deque([start])
        visited = {start}
        best_tile = None
        best_distance = float("inf")
        goal_cx, goal_cy = self.tile_center(*goal)
        while frontier:
            current = frontier.popleft()
            if current != start:
                cx, cy = self.tile_center(*current)
                distance = math.hypot(cx - goal_cx, cy - goal_cy)
                if distance < best_distance:
                    best_distance = distance
                    best_tile = current
            for direction_x, direction_y in GRID_NEIGHBORS:
                neighbor = (
                    current[0] + direction_x,
                    current[1] + direction_y,
                )
                if (
                    not self.is_inside_grid(*neighbor)
                    or neighbor in visited
                    or self.is_blocked(*neighbor)
                ):
                    continue
                if direction_x and direction_y and (
                    self.is_blocked(current[0] + direction_x, current[1])
                    or self.is_blocked(current[0], current[1] + direction_y)
                ):
                    continue
                visited.add(neighbor)
                frontier.append(neighbor)
        return best_tile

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
        return bool(
            tile["tree"] or tile["practice_dummy"] or tile.get("object")
        )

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

        def heuristic(point):
            dx = point[0] - destination[0]
            dy = point[1] - destination[1]
            return math.hypot(
                (dx - dy) * HALF_TILE_WIDTH,
                (dx + dy) * HALF_TILE_HEIGHT,
            )

        frontier = [(heuristic(start), 0.0, start)]
        best_cost = {start: 0.0}
        previous = {start: None}
        while frontier:
            _, cost_so_far, current = heapq.heappop(frontier)
            if current == destination:
                break
            if cost_so_far > best_cost.get(current, float("inf")):
                continue
            for direction_x, direction_y in GRID_NEIGHBORS:
                neighbor = (
                    current[0] + direction_x,
                    current[1] + direction_y,
                )
                if (
                    not self.is_inside_grid(*neighbor)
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
                step_cost = math.hypot(
                    (direction_x - direction_y) * HALF_TILE_WIDTH,
                    (direction_x + direction_y) * HALF_TILE_HEIGHT,
                )
                new_cost = cost_so_far + step_cost
                if new_cost + 1e-9 < best_cost.get(neighbor, float("inf")):
                    best_cost[neighbor] = new_cost
                    previous[neighbor] = current
                    heapq.heappush(
                        frontier,
                        (new_cost + heuristic(neighbor), new_cost, neighbor),
                    )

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
            shift_held = (
                pygame.display.get_init()
                and bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
            )
            mouse_pos = self.screen_to_world(event.pos)
            if shift_held:
                self.stand_and_attack(mouse_pos)
                return True
            self.mouse_move_held = True
            self.mouse_destination = None
            target = self.pick_practice_dummy(mouse_pos)
            if target is None:
                tile = self.pick_tile(*mouse_pos)
                if (
                    tile is not None
                    and self.world["tiles"][tile[1]][tile[0]][
                        "practice_dummy"
                    ]
                ):
                    target = tile
            if target is None:
                self.cancel_attack()
                destination = self.pick_tile(*mouse_pos)
                if destination is None and getattr(self, "player", None) is not None:
                    destination = self.nearest_tile(*mouse_pos)
                self.update_mouse_move(destination)
            else:
                self.start_attack(target)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.mouse_move_held = False
            self.mouse_destination = None
            self.attack_button_held = False
        return True

    def stand_and_attack(self, screen_pos):
        self.cancel_attack()
        self.mouse_move_held = False
        self.mouse_destination = None
        self.move_path = []
        if self.attack_cooldown > 0:
            return
        grid_x, grid_y = self.screen_to_grid(*screen_pos)
        delta_x = grid_x - self.player.x
        delta_y = grid_y - self.player.y
        if abs(delta_x) < 1e-3 and abs(delta_y) < 1e-3:
            delta_x, delta_y = 1.0, 1.0
        self.player.attack(delta_x, delta_y)
        self.attack_cooldown = MELEE_ATTACK_INTERVAL
        step_x = 0 if abs(delta_x) < 0.35 * max(abs(delta_x), abs(delta_y)) else (1 if delta_x > 0 else -1)
        step_y = 0 if abs(delta_y) < 0.35 * max(abs(delta_x), abs(delta_y)) else (1 if delta_y > 0 else -1)
        target = (round(self.player.x) + step_x, round(self.player.y) + step_y)
        if (
            self.is_inside_grid(*target)
            and self.world["tiles"][target[1]][target[0]]["practice_dummy"]
        ):
            self.practice_dummy.take_damage(MELEE_DAMAGE)

    def update(self, delta_seconds):
        self.practice_dummy.update(delta_seconds)
        mouse_pos = self.screen_to_world(pygame.mouse.get_pos())
        self.hover_tile = self.pick_tile(*mouse_pos)
        follow_tile = self.hover_tile
        if follow_tile is None and self.mouse_move_held:
            follow_tile = self.nearest_tile(*mouse_pos)
        self.update_mouse_move(follow_tile)
        if (
            self.player.move_target is None
            and not self.move_path
            and self.held_movement_keys
            and not self.is_player_attacking()
        ):
            direction = self.pressed_direction()
            if direction != (0, 0):
                self.move_player_to(
                    (
                        round(self.player.x) + direction[0],
                        round(self.player.y) + direction[1],
                    )
                )
        continuing = bool(self.move_path or self.held_movement_keys)
        leftover = self.player.update(
            delta_seconds,
            continue_walking=continuing,
        )
        while (
            self.player.move_target is None
            and self.move_path
            and not self.is_player_attacking()
        ):
            self.player.move_to(self.move_path.pop(0))
            if leftover <= 0:
                break
            leftover = self.player.step_movement(
                leftover,
                continue_walking=bool(
                    self.move_path or self.held_movement_keys
                ),
            )
        self.update_attack(delta_seconds)
        self.center_camera_on_player()

    def draw_grid(self):
        surface = self.world_surface
        surface.fill("#111012")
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
                    pygame.draw.polygon(surface, "#171618", points)
                else:
                    ground = self.get_tile_image(tile["ground"])
                    surface.blit(
                        ground,
                        ground.get_rect(center=(center_x, center_y)),
                    )
                if tile["overlay"] is not None:
                    overlay = self.get_tile_image(tile["overlay"])
                    surface.blit(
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
            pygame.draw.polygon(surface, "#c4a66e", points, width=2)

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
                world_object = tile.get("object")
                if world_object is not None:
                    drawables.append(
                        (
                            grid_x + grid_y,
                            grid_x,
                            world_object,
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
                self.tree.draw(surface, ground_position)
            elif drawable_type == "practice_dummy":
                self.practice_dummy.draw(surface, ground_position)
            elif drawable_type in FENCE_VARIANTS:
                self.fence.draw(
                    surface,
                    ground_position,
                    variant=drawable_type,
                )
            elif drawable_type in TENT_VARIANTS:
                self.tent.draw(
                    surface,
                    ground_position,
                    variant=drawable_type,
                )
            else:
                self.player.draw(surface, ground_position)
        self.screen.blit(
            surface,
            (0, 0),
            pygame.Rect(
                self.camera_x,
                self.camera_y,
                WINDOW_WIDTH,
                WINDOW_HEIGHT,
            ),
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
