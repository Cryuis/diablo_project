"""A tiny, dependency-free, grid-based dark fantasy dungeon prototype."""

import random
import tkinter as tk


TILE_SIZE = 32
GRID_WIDTH = 30
GRID_HEIGHT = 18
HEADER_HEIGHT = 52
STATUS_HEIGHT = 34
WINDOW_WIDTH = GRID_WIDTH * TILE_SIZE
WINDOW_HEIGHT = HEADER_HEIGHT + GRID_HEIGHT * TILE_SIZE + STATUS_HEIGHT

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

        self.grid, (self.player_x, self.player_y) = build_dungeon()
        self.message = "Find your way through the forgotten halls."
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

        next_x = self.player_x + direction[0]
        next_y = self.player_y + direction[1]
        if self.grid[next_y][next_x] == FLOOR:
            self.player_x, self.player_y = next_x, next_y
            self.message = "The stones whisper beneath your footsteps."
        else:
            self.message = "The ancient stone wall blocks your path."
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

        for y, row in enumerate(self.grid):
            for x, tile in enumerate(row):
                self.draw_tile(x, y, tile)

        self.draw_player()
        status_y = HEADER_HEIGHT + GRID_HEIGHT * TILE_SIZE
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
            text="MOVE: WASD / ARROWS",
            fill="#777064",
            font=("Georgia", 8),
        )

    def draw_tile(self, grid_x, grid_y, tile):
        x = grid_x * TILE_SIZE
        y = HEADER_HEIGHT + grid_y * TILE_SIZE
        rng = random.Random(grid_x * 991 + grid_y * 313)

        if tile == FLOOR:
            shade = rng.choice(("#383535", "#3b3836", "#403b38", "#373637"))
            self.canvas.create_rectangle(
                x, y, x + TILE_SIZE, y + TILE_SIZE, fill=shade, outline="#292727"
            )
            self.canvas.create_line(
                x + 3, y + 3, x + TILE_SIZE - 3, y + 3, fill="#4a4541"
            )
            for _ in range(3):
                speck_x = x + rng.randint(5, TILE_SIZE - 5)
                speck_y = y + rng.randint(7, TILE_SIZE - 5)
                self.canvas.create_rectangle(
                    speck_x, speck_y, speck_x + 2, speck_y + 2, fill="#514a43", outline=""
                )
        else:
            shade = rng.choice(("#292526", "#302a29", "#332e2c"))
            self.canvas.create_rectangle(
                x, y, x + TILE_SIZE, y + TILE_SIZE, fill=shade, outline="#191718"
            )
            self.canvas.create_line(
                x + 2, y + 7, x + TILE_SIZE - 2, y + 7, fill="#403a38"
            )
            self.canvas.create_line(
                x + 7, y + 8, x + 7, y + TILE_SIZE - 1, fill="#1e1b1c"
            )
            self.canvas.create_line(
                x + 19, y + 8, x + 16, y + 13, x + 20, y + 17, fill="#1d1a1b"
            )

    def draw_player(self):
        x = self.player_x * TILE_SIZE
        y = HEADER_HEIGHT + self.player_y * TILE_SIZE
        center_x = x + TILE_SIZE // 2
        self.canvas.create_oval(
            x + 6, y + 24, x + 27, y + 30, fill="#171516", outline=""
        )
        self.canvas.create_polygon(
            center_x - 8, y + 17, center_x + 8, y + 17,
            center_x + 10, y + 27, center_x, y + 24,
            center_x - 10, y + 27,
            fill="#74352e", outline="#44231f",
        )
        self.canvas.create_rectangle(
            center_x - 5, y + 12, center_x + 5, y + 22,
            fill="#9b7756", outline="#503c30",
        )
        self.canvas.create_rectangle(
            center_x - 5, y + 9, center_x + 5, y + 14,
            fill="#302b2a", outline="#1c1a1b",
        )
        self.canvas.create_line(
            center_x + 7, y + 14, center_x + 11, y + 23, fill="#c2b9a2", width=2
        )


def main():
    root = tk.Tk()
    DungeonGame(root)
    root.mainloop()


if __name__ == "__main__":
    main()