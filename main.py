"""A small isometric grid prototype with Diablo-style click-to-move controls."""

import pygame

from obj.player.player import Player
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
            "Warrior walk test | Left-click: move | WASD / arrows: step"
        )
        self.clock = pygame.time.Clock()

        self.world = load_world()
        self.tile_images = {}
        self.player = Player(
            GRID_WIDTH // 2,
            GRID_HEIGHT // 2,
            TILE_WIDTH,
            TILE_HEIGHT,
        )
        self.hover_tile = None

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

    def move_player_to(self, destination):
        if destination is None:
            return
        target_x, target_y = destination
        if not self.is_inside_grid(target_x, target_y):
            return
        self.player.move_to(destination)

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False
            direction = KEY_DIRECTIONS.get(event.key)
            if direction is not None:
                self.move_player_to(
                    (
                        round(self.player.x) + direction[0],
                        round(self.player.y) + direction[1],
                    )
                )
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.move_player_to(self.pick_tile(*event.pos))
        return True

    def update(self, delta_seconds):
        self.hover_tile = self.pick_tile(*pygame.mouse.get_pos())
        self.player.update(delta_seconds)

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
                pygame.draw.polygon(self.screen, "#514b45", points, width=1)

        if self.hover_tile is not None:
            center_x, center_y = self.tile_center(*self.hover_tile)
            points = [
                (center_x, center_y - HALF_TILE_HEIGHT),
                (center_x + HALF_TILE_WIDTH, center_y),
                (center_x, center_y + HALF_TILE_HEIGHT),
                (center_x - HALF_TILE_WIDTH, center_y),
            ]
            pygame.draw.polygon(self.screen, "#c4a66e", points, width=2)

        self.player.draw(
            self.screen,
            self.tile_center(self.player.x, self.player.y),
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
