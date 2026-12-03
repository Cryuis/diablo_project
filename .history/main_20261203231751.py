"""A tiny, dependency-free, grid-based dark fantasy dungeon prototype."""

import random
from collections import deque
from pathlib import Path
import tkinter as tk


TILE_WIDTH = 40
TILE_HEIGHT = 20
WALL_HEIGHT = 12
GRID_WIDTH = 30
GRID_HEIGHT = 18
HEADER_HEIGHT = 52
STATUS_HEIGHT = 34
HALF_TILE_WIDTH = TILE_WIDTH // 2
HALF_TILE_HEIGHT = TILE_HEIGHT // 2
WINDOW_WIDTH = (GRID_WIDTH + GRID_HEIGHT) * HALF_TILE_WIDTH
WORLD_HEIGHT = (GRID_WIDTH + GRID_HEIGHT) * HALF_TILE_HEIGHT
WINDOW_HEIGHT = HEADER_HEIGHT + WORLD_HEIGHT + STATUS_HEIGHT

WALL = 0
FLOOR = 1


def build_dungeon():
    """Carve connected rooms and corridors into a wall-filled tile grid."""
    grid = [[WALL for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
    rng = random.Random(12)
    rooms = []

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
        self.player_sprite = tk.PhotoImage(master=root)
        root.tk.call(
            self.player_sprite,
            "copy",
            self.sprite_sheet,
            "-from",
            42,
            789,
            100,
            918,
            "-zoom",
            2,
            2,
            "-subsample",
            5,
            5,
        )

        self.grid, (self.player_x, self.player_y) = build_dungeon()
        self.message = "Find your way through the forgotten halls."
        self.hover_tile = None
        self.path = []
        self.is_moving = False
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

        self.path.clear()
        next_x = self.player_x + direction[0]
        next_y = self.player_y + direction[1]
        if self.grid[next_y][next_x] == FLOOR:
            self.player_x, self.player_y = next_x, next_y
            self.message = "The stones whisper beneath your footsteps."
        else:
            self.message = "The ancient stone wall blocks your path."
        self.draw()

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
            self.path.clear()
            self.message = "That tile is blocked by an ancient stone wall."
            self.draw()
            return

        self.path = self.find_path(destination)
        if self.path is None:
            self.path = []
            self.message = "There is no clear path to that tile."
            self.draw()
            return
        if not self.path:
            self.message = "You are already standing there."
            self.draw()
            return

        self.message = "Moving through the forgotten halls..."
        self.draw()
        if not self.is_moving:
            self.is_moving = True
            self.root.after(110, self.advance_path)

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
        if not self.path:
            self.is_moving = False
            return

        self.player_x, self.player_y = self.path.pop(0)
        self.draw()
        if self.path:
            self.root.after(110, self.advance_path)
        else:
            self.is_moving = False
            self.message = "The stones whisper beneath your footsteps."
            self.draw()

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

        # Draw from the back of the isometric map toward the front.
        for depth in range(GRID_WIDTH + GRID_HEIGHT - 1):
            for grid_y in range(GRID_HEIGHT):
                grid_x = depth - grid_y
                if 0 <= grid_x < GRID_WIDTH:
                    self.draw_tile(grid_x, grid_y, self.grid[grid_y][grid_x])

        self.draw_selection()
        self.draw_player()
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
        )
        self.canvas.create_text(
            WINDOW_WIDTH - 12,
            status_y + 10,
            anchor="e",
            text="CLICK TO MOVE  |  WASD / ARROWS",
            fill="#777064",
            font=("Georgia", 8),
        )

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

    def draw_tile(self, grid_x, grid_y, tile):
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
            )
            self.canvas.create_line(
                center_x - 8, ground_y - 1,
                center_x - 3, ground_y + 2,
                fill="#514a43",
            )
            if rng.randrange(3) == 0:
                self.canvas.create_line(
                    center_x + 5, ground_y - 5,
                    center_x + 8, ground_y - 3,
                    fill="#514a43",
                )
            return

        raised_top = (center_x, ground_y - HALF_TILE_HEIGHT - WALL_HEIGHT)
        raised_right = (center_x + HALF_TILE_WIDTH, ground_y - WALL_HEIGHT)
        raised_bottom = (center_x, ground_y + HALF_TILE_HEIGHT - WALL_HEIGHT)
        raised_left = (center_x - HALF_TILE_WIDTH, ground_y - WALL_HEIGHT)
        self.canvas.create_polygon(
            *raised_left, *raised_bottom, *bottom, *left,
            fill="#211e1f", outline="#191718",
        )
        self.canvas.create_polygon(
            *raised_bottom, *raised_right, *right, *bottom,
            fill="#302a29", outline="#191718",
        )
        self.canvas.create_polygon(
            *raised_top, *raised_right, *raised_bottom, *raised_left,
            fill=rng.choice(("#393331", "#403936", "#373130")),
            outline="#211e1f",
        )
        self.canvas.create_line(
            raised_top[0], raised_top[1] + 3,
            raised_right[0] - 4, raised_right[1] + 2,
            fill="#514843",
        )
        if rng.randrange(4) == 0:
            self.canvas.create_line(
                center_x - 3, ground_y - WALL_HEIGHT - 3,
                center_x + 1, ground_y - WALL_HEIGHT,
                fill="#292525",
            )

    @staticmethod
    def tile_center(grid_x, grid_y):
        return (
            (grid_x - grid_y) * HALF_TILE_WIDTH + GRID_HEIGHT * HALF_TILE_WIDTH,
            HEADER_HEIGHT + (grid_x + grid_y + 1) * HALF_TILE_HEIGHT,
        )

    def draw_player(self):
        center_x, ground_y = self.tile_center(self.player_x, self.player_y)
        self.canvas.create_oval(
            center_x - 9, ground_y - 2, center_x + 9, ground_y + 3,
            fill="#171516", outline="",
        )
        self.canvas.create_image(
            center_x,
            ground_y,
            image=self.player_sprite,
            anchor="s",
        )


def main():
    root = tk.Tk()
    DungeonGame(root)
    root.mainloop()


if __name__ == "__main__":
    main()