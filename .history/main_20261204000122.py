"""A tiny, dependency-free, grid-based dark fantasy dungeon prototype."""

import random
from collections import deque
from pathlib import Path
import time
import tkinter as tk


TILE_WIDTH = 40
TILE_HEIGHT = 20
WALL_HEIGHT = 12
GRID_WIDTH = 30
GRID_HEIGHT = 18
HEADER_HEIGHT = 52
STATUS_HEIGHT = 34
MOVEMENT_STEP_SECONDS = 0.22
WALK_FRAME_SECONDS = 0.11
ANIMATION_TICK_MS = 16
HALF_TILE_WIDTH = TILE_WIDTH // 2
HALF_TILE_HEIGHT = TILE_HEIGHT // 2
WINDOW_WIDTH = (GRID_WIDTH + GRID_HEIGHT) * HALF_TILE_WIDTH
WORLD_HEIGHT = (GRID_WIDTH + GRID_HEIGHT) * HALF_TILE_HEIGHT
WINDOW_HEIGHT = HEADER_HEIGHT + WORLD_HEIGHT + STATUS_HEIGHT

WALL = 0
FLOOR = 1

DIRECTION_BY_DELTA = {
    (0, -1): "northeast",
    (0, 1): "southwest",
    (1, 0): "southeast",
    (-1, 0): "northwest",
}


def build_dungeon():
    """Carve connected rooms and corridors into a wall-filled tile grid."""
    grid = [[WALL for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
    rng = random.Random(12)
    rooms = [(2, 2, 9, 7)]

    for _ in range(9):
        width = rng.randint(4, 8)
        height = rng.randint(4, 7)
        x = rng.randint(1, GRID_WIDTH - width - 1)
        y = rng.randint(1, GRID_HEIGHT - height - 1)
        room = (x, y, width, height)

        if any(
            x < other_x + other_width + 1
            and x + width + 1 > other_x
            and y < other_y + other_height + 1
            and y + height + 1 > other_y
            for other_x, other_y, other_width, other_height in rooms
        ):
            continue
        rooms.append(room)

    if not rooms:
        rooms.append((2, 2, 6, 5))

    centers = []
    for x, y, width, height in rooms:
        for row in range(y, y + height):
            for column in range(x, x + width):
                grid[row][column] = FLOOR
        centers.append((x + width // 2, y + height // 2))

    for index in range(1, len(centers)):
        start_x, start_y = centers[index - 1]
        end_x, end_y = centers[index]
        for column in range(min(start_x, end_x), max(start_x, end_x) + 1):
            grid[start_y][column] = FLOOR
        for row in range(min(start_y, end_y), max(start_y, end_y) + 1):
            grid[row][end_x] = FLOOR

    return grid, centers[0]


class DungeonGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Ashen Depths — Dungeon Prototype")
        self.root.resizable(False, False)

        self.canvas = tk.Canvas(
            root,
            width=WINDOW_WIDTH,
            height=WINDOW_HEIGHT,
            background="#100f10",
            highlightthickness=0,
        )
        self.canvas.pack()

        self.sprite_sheet = tk.PhotoImage(
            master=root,
            file=str(Path(__file__).resolve().parent / "assets" / "me.png"),
        )
        self.idle_sprite = self.crop_sprite((42, 789, 100, 918))
        sprite_rows = {
            "south": ([205, 328, 451, 575], 15),
            "southwest": ([205, 328, 451, 575], 188),
            "west": ([205, 328, 451, 575], 361),
            "northwest": ([205, 328, 451, 575], 534),
            "southeast": ([980, 1103, 1225, 1348], 15),
            "east": ([980, 1103, 1225, 1348], 188),
            "northeast": ([980, 1103, 1225, 1348], 361),
            "north": ([980, 1103, 1225, 1348], 534),
        }
        self.walk_sprites = {
            direction: [
                self.crop_sprite((center_x - 40, row_y, center_x + 40, row_y + 145))
                for center_x in centers
            ]
            for direction, (centers, row_y) in sprite_rows.items()
        }

        self.grid, (self.player_x, self.player_y) = build_dungeon()
        self.message = "Find your way through the forgotten halls."
        self.hover_tile = None
        self.path = []
        self.is_moving = False
        self.facing = "south"
        self.animation_frame = 0
        self.visual_x = float(self.player_x)
        self.visual_y = float(self.player_y)
        self.segment_target = None
        self.segment_started_at = None
        self.movement_started_at = None
        self.pending_destination = None
        self.pending_key_direction = None
        self.pending_stop_message = None
        self.player_layer_depth = None
        self.canvas.bind("<Motion>", self.on_mouse_move)
        self.canvas.bind("<Button-1>", self.on_mouse_click)
        self.draw()
        self.root.bind("<KeyPress>", self.on_key_press)
        self.root.focus_set()

    def on_key_press(self, event):
        directions = {
            "w": (0, -1),
            "Up": (0, -1),
            "s": (0, 1),
            "Down": (0, 1),
            "a": (-1, 0),
            "Left": (-1, 0),
            "d": (1, 0),
            "Right": (1, 0),
        }
        direction = directions.get(event.keysym)
        if direction is None:
            return

        if self.is_moving:
            self.path.clear()
            self.pending_destination = None
            self.pending_key_direction = direction
            self.pending_stop_message = None
            self.set_message("Changing direction...")
            return

        next_x = self.player_x + direction[0]
        next_y = self.player_y + direction[1]
        if self.grid[next_y][next_x] == FLOOR:
            self.path = [(next_x, next_y)]
            self.set_message("The stones whisper beneath your footsteps.")
            self.start_movement()
        else:
            self.set_message("The ancient stone wall blocks your path.")

    def on_mouse_move(self, event):
        tile = self.pick_tile(event.x, event.y)
        if tile != self.hover_tile:
            self.hover_tile = tile
            self.canvas.delete("selection")
            self.draw_selection()

    def on_mouse_click(self, event):
        destination = self.pick_tile(event.x, event.y)
        if destination is None:
            return

        target_x, target_y = destination
        if self.grid[target_y][target_x] != FLOOR:
            self.path = []
            self.pending_destination = None
            self.pending_key_direction = None
            if self.is_moving:
                self.pending_stop_message = (
                    "That tile is blocked by an ancient stone wall."
                )
            self.set_message("That tile is blocked by an ancient stone wall.")
            return

        if self.is_moving:
            self.path.clear()
            self.pending_destination = destination
            self.pending_key_direction = None
            self.pending_stop_message = None
            self.set_message("Changing course...")
            return

        self.path = self.find_path(destination)
        if self.path is None:
            self.path = []
            self.set_message("There is no clear path to that tile.")
            return
        if not self.path:
            self.set_message("You are already standing there.")
            return

        self.set_message("Moving through the forgotten halls...")
        self.start_movement()

    def start_movement(self):
        if not self.path:
            return
        self.is_moving = True
        self.movement_started_at = time.perf_counter()
        self.animation_frame = 0
        self.pending_stop_message = None
        self.start_next_segment()
        self.update_player_items()
        self.root.after(ANIMATION_TICK_MS, self.advance_path)

    def start_next_segment(self):
        target_x, target_y = self.path.pop(0)
        delta = (target_x - self.player_x, target_y - self.player_y)
        self.facing = DIRECTION_BY_DELTA[delta]
        self.segment_target = (target_x, target_y)
        self.segment_started_at = time.perf_counter()

    def crop_sprite(self, bounds):
        sprite = tk.PhotoImage(master=self.root)
        self.root.tk.call(
            sprite,
            "copy",
            self.sprite_sheet,
            "-from",
            *bounds,
            "-zoom",
            2,
            2,
            "-subsample",
            6,
            6,
        )
        return sprite

    def pick_tile(self, screen_x, screen_y):
        for depth in range(GRID_WIDTH + GRID_HEIGHT - 2, -1, -1):
            for grid_y in range(GRID_HEIGHT - 1, -1, -1):
                grid_x = depth - grid_y
                if not 0 <= grid_x < GRID_WIDTH:
                    continue
                center_x, ground_y = self.tile_center(grid_x, grid_y)
                tile = self.grid[grid_y][grid_x]
                center_y = ground_y - (WALL_HEIGHT if tile == WALL else 0)
                inside_diamond = (
                    abs(screen_x - center_x) / HALF_TILE_WIDTH
                    + abs(screen_y - center_y) / HALF_TILE_HEIGHT
                    <= 1
                )
                if inside_diamond:
                    return grid_x, grid_y
        return None

    def find_path(self, destination):
        start = (self.player_x, self.player_y)
        parents = {start: None}
        queue = deque([start])

        while queue:
            current = queue.popleft()
            if current == destination:
                path = []
                while current != start:
                    path.append(current)
                    current = parents[current]
                return list(reversed(path))

            x, y = current
            for next_tile in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                next_x, next_y = next_tile
                if (
                    0 <= next_x < GRID_WIDTH
                    and 0 <= next_y < GRID_HEIGHT
                    and self.grid[next_y][next_x] == FLOOR
                    and next_tile not in parents
                ):
                    parents[next_tile] = current
                    queue.append(next_tile)
        return None

    def advance_path(self):
        if not self.is_moving or self.segment_target is None:
            return

        now = time.perf_counter()
        progress = min(
            (now - self.segment_started_at) / MOVEMENT_STEP_SECONDS,
            1.0,
        )
        target_x, target_y = self.segment_target
        self.visual_x = self.player_x + (target_x - self.player_x) * progress
        self.visual_y = self.player_y + (target_y - self.player_y) * progress
        self.animation_frame = int(
            (now - self.movement_started_at) / WALK_FRAME_SECONDS
        ) % 4

        if progress >= 1.0:
            self.player_x, self.player_y = target_x, target_y
            self.visual_x, self.visual_y = float(target_x), float(target_y)
            self.segment_target = None
            self.segment_started_at = None
            self.resolve_pending_movement()
            if self.path:
                self.start_next_segment()
            else:
                self.is_moving = False
                self.movement_started_at = None
                self.set_message(
                    self.pending_stop_message
                    or "The stones whisper beneath your footsteps."
                )
                self.pending_stop_message = None
        self.update_player_items()

        if self.is_moving:
            self.root.after(ANIMATION_TICK_MS, self.advance_path)

    def resolve_pending_movement(self):
        if self.pending_destination is not None:
            destination = self.pending_destination
            self.pending_destination = None
            path = self.find_path(destination)
            self.path = path or []
            if path is None:
                self.pending_stop_message = "There is no clear path to that tile."
                self.set_message(self.pending_stop_message)
            return

        if self.pending_key_direction is not None:
            dx, dy = self.pending_key_direction
            self.pending_key_direction = None
            next_x, next_y = self.player_x + dx, self.player_y + dy
            if self.grid[next_y][next_x] == FLOOR:
                self.path = [(next_x, next_y)]
            else:
                self.path = []
                self.pending_stop_message = (
                    "The ancient stone wall blocks your path."
                )
                self.set_message(self.pending_stop_message)

    def draw(self):
        self.canvas.delete("all")
        self.canvas.create_rectangle(
            0, 0, WINDOW_WIDTH, HEADER_HEIGHT, fill="#171414", outline=""
        )
        self.canvas.create_text(
            18,
            15,
            anchor="nw",
            text="ASHEN DEPTHS",
            fill="#d2b579",
            font=("Georgia", 16, "bold"),
        )
        self.canvas.create_text(
            19,
            37,
            anchor="nw",
            text="THE FORGOTTEN CATACOMBS",
            fill="#756b5a",
            font=("Georgia", 8),
        )

        player_drawn = False
        # Draw from the back of the isometric map toward the front.
        for depth in range(GRID_WIDTH + GRID_HEIGHT - 1):
            for grid_y in range(GRID_HEIGHT):
                grid_x = depth - grid_y
                if 0 <= grid_x < GRID_WIDTH:
                    self.draw_tile(
                        grid_x,
                        grid_y,
                        self.grid[grid_y][grid_x],
                        depth,
                    )
                    if (grid_x, grid_y) == (self.player_x, self.player_y):
                        self.draw_player()
                        player_drawn = True

        if not player_drawn:
            self.draw_player()
        self.update_player_layer()
        self.draw_selection()
        status_y = HEADER_HEIGHT + WORLD_HEIGHT
        self.canvas.create_rectangle(
            0, status_y, WINDOW_WIDTH, WINDOW_HEIGHT, fill="#171414", outline=""
        )
        self.canvas.create_text(
            12,
            status_y + 10,
            anchor="w",
            text=self.message,
            fill="#b9ad96",
            font=("Georgia", 9),
            tags="message",
        )
        self.canvas.create_text(
            WINDOW_WIDTH - 12,
            status_y + 10,
            anchor="e",
            text="CLICK TO MOVE  |  WASD / ARROWS",
            fill="#777064",
            font=("Georgia", 8),
        )

    def set_message(self, message):
        self.message = message
        self.canvas.itemconfigure("message", text=message)

    def draw_selection(self):
        if self.hover_tile is None:
            return
        grid_x, grid_y = self.hover_tile
        center_x, ground_y = self.tile_center(grid_x, grid_y)
        if self.grid[grid_y][grid_x] == WALL:
            ground_y -= WALL_HEIGHT
            color = "#8b5143"
        else:
            color = "#c5a96c"
        self.canvas.create_polygon(
            center_x, ground_y - HALF_TILE_HEIGHT,
            center_x + HALF_TILE_WIDTH, ground_y,
            center_x, ground_y + HALF_TILE_HEIGHT,
            center_x - HALF_TILE_WIDTH, ground_y,
            fill="", outline=color, width=2, tags="selection",
        )

    def draw_tile(self, grid_x, grid_y, tile, depth=None):
        if depth is None:
            depth = grid_x + grid_y
        tile_tags = (f"depth-{depth}",)
        center_x, ground_y = self.tile_center(grid_x, grid_y)
        rng = random.Random(grid_x * 991 + grid_y * 313)
        top = (center_x, ground_y - HALF_TILE_HEIGHT)
        right = (center_x + HALF_TILE_WIDTH, ground_y)
        bottom = (center_x, ground_y + HALF_TILE_HEIGHT)
        left = (center_x - HALF_TILE_WIDTH, ground_y)

        if tile == FLOOR:
            shade = rng.choice(("#383535", "#3b3836", "#403b38", "#373637"))
            self.canvas.create_polygon(
                *top, *right, *bottom, *left,
                fill=shade, outline="#292727",
                tags=tile_tags,
            )
            self.canvas.create_line(
                center_x - 8, ground_y - 1,
                center_x - 3, ground_y + 2,
                fill="#514a43",
                tags=tile_tags,
            )
            if rng.randrange(3) == 0:
                self.canvas.create_line(
                    center_x + 5, ground_y - 5,
                    center_x + 8, ground_y - 3,
                    fill="#514a43",
                    tags=tile_tags,
                )
            return

        raised_top = (center_x, ground_y - HALF_TILE_HEIGHT - WALL_HEIGHT)
        raised_right = (center_x + HALF_TILE_WIDTH, ground_y - WALL_HEIGHT)
        raised_bottom = (center_x, ground_y + HALF_TILE_HEIGHT - WALL_HEIGHT)
        raised_left = (center_x - HALF_TILE_WIDTH, ground_y - WALL_HEIGHT)
        self.canvas.create_polygon(
            *raised_left, *raised_bottom, *bottom, *left,
            fill="#211e1f", outline="#191718",
            tags=tile_tags,
        )
        self.canvas.create_polygon(
            *raised_bottom, *raised_right, *right, *bottom,
            fill="#302a29", outline="#191718",
            tags=tile_tags,
        )
        self.canvas.create_polygon(
            *raised_top, *raised_right, *raised_bottom, *raised_left,
            fill=rng.choice(("#393331", "#403936", "#373130")),
            outline="#211e1f",
            tags=tile_tags,
        )
        self.canvas.create_line(
            raised_top[0], raised_top[1] + 3,
            raised_right[0] - 4, raised_right[1] + 2,
            fill="#514843",
            tags=tile_tags,
        )
        if rng.randrange(4) == 0:
            self.canvas.create_line(
                center_x - 3, ground_y - WALL_HEIGHT - 3,
                center_x + 1, ground_y - WALL_HEIGHT,
                fill="#292525",
                tags=tile_tags,
            )

    @staticmethod
    def tile_center(grid_x, grid_y):
        return (
            (grid_x - grid_y) * HALF_TILE_WIDTH + GRID_HEIGHT * HALF_TILE_WIDTH,
            HEADER_HEIGHT + (grid_x + grid_y + 1) * HALF_TILE_HEIGHT,
        )

    def draw_player(self):
        center_x, ground_y = self.tile_center(self.visual_x, self.visual_y)
        self.canvas.create_oval(
            center_x - 9, ground_y - 2, center_x + 9, ground_y + 3,
            fill="#171516", outline="",
            tags=("player", "player-shadow"),
        )
        sprite = (
            self.walk_sprites[self.facing][self.animation_frame]
            if self.is_moving
            else self.idle_sprite
        )
        self.canvas.create_image(
            center_x,
            ground_y,
            image=sprite,
            anchor="s",
            tags=("player", "player-sprite"),
        )

    def update_player_items(self):
        center_x, ground_y = self.tile_center(self.visual_x, self.visual_y)
        self.canvas.coords(
            "player-shadow",
            center_x - 9,
            ground_y - 2,
            center_x + 9,
            ground_y + 3,
        )
        self.canvas.coords("player-sprite", center_x, ground_y)
        self.canvas.itemconfigure(
            "player-sprite",
            image=(
                self.walk_sprites[self.facing][self.animation_frame]
                if self.is_moving
                else self.idle_sprite
            ),
        )
        self.update_player_layer()

    def update_player_layer(self):
        depth = int(self.visual_x + self.visual_y)
        if depth == self.player_layer_depth:
            return
        next_depth = depth + 1
        if next_depth < GRID_WIDTH + GRID_HEIGHT - 1:
            self.canvas.tag_lower("player", f"depth-{next_depth}")
        else:
            self.canvas.tag_raise("player")
        self.player_layer_depth = depth


def main():
    root = tk.Tk()
    DungeonGame(root)
    root.mainloop()


if __name__ == "__main__":
    main()