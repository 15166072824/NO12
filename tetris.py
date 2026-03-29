import pygame
import random
from typing import List, Tuple, Optional

# 颜色定义
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
RED = (255, 0, 0)
CYAN = (0, 255, 255)
YELLOW = (255, 255, 0)
MAGENTA = (255, 0, 255)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
ORANGE = (255, 165, 0)

# 游戏常量
CELL_SIZE = 30
GRID_WIDTH = 10
GRID_HEIGHT = 20
SCREEN_WIDTH = CELL_SIZE * (GRID_WIDTH + 8)
SCREEN_HEIGHT = CELL_SIZE * GRID_HEIGHT

# 方块形状定义 (7种标准形状)
SHAPES = [
    [[1, 1, 1, 1]],
    [[1, 1, 1],
     [0, 1, 0]],
    [[0, 1, 1],
     [1, 1, 0]],
    [[1, 1, 0],
     [0, 1, 1]],
    [[1, 1],
     [1, 1]],
    [[1, 1, 1],
     [1, 0, 0]],
    [[1, 1, 1],
     [0, 0, 1]]
]

# 方块颜色
SHAPE_COLORS = [CYAN, YELLOW, MAGENTA, GREEN, RED, BLUE, ORANGE]

class SingletonMeta(type):
    _instances = {}
    
    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            instance = super().__call__(*args, **kwargs)
            cls._instances[cls] = instance
        return cls._instances[cls]

class TetrisGame(metaclass=SingletonMeta):
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("俄罗斯方块")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        
        self.grid = [[None for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
        self.current_shape = None
        self.current_color = 0
        self.current_x = 0
        self.current_y = 0
        self.score = 0
        self.game_over = False
        self.fall_speed = 0.5
        self.fall_time = 0
        self.last_fall_time = pygame.time.get_ticks()
        
        self._spawn_new_shape()

    def _spawn_new_shape(self):
        shape_idx = random.randint(0, len(SHAPES) - 1)
        self.current_shape = SHAPES[shape_idx]
        self.current_color = SHAPE_COLORS[shape_idx]
        self.current_x = GRID_WIDTH // 2 - len(self.current_shape[0]) // 2
        self.current_y = 0
        
        if self._check_collision():
            self.game_over = True

    def _check_collision(self, offset_x: int = 0, offset_y: int = 0, shape: Optional[List[List[int]]] = None) -> bool:
        if shape is None:
            shape = self.current_shape
        
        for y, row in enumerate(shape):
            for x, cell in enumerate(row):
                if cell:
                    new_x = self.current_x + x + offset_x
                    new_y = self.current_y + y + offset_y
                    
                    if new_x < 0 or new_x >= GRID_WIDTH:
                        return True
                    if new_y >= GRID_HEIGHT:
                        return True
                    if new_y >= 0 and self.grid[new_y][new_x] is not None:
                        return True
        return False

    def _rotate_shape(self) -> List[List[int]]:
        return [list(row) for row in zip(*self.current_shape[::-1])]

    def rotate(self):
        rotated = self._rotate_shape()
        if not self._check_collision(shape=rotated):
            self.current_shape = rotated

    def move(self, dx: int, dy: int):
        if not self._check_collision(dx, dy):
            self.current_x += dx
            self.current_y += dy
            return True
        return False

    def _lock_shape(self):
        for y, row in enumerate(self.current_shape):
            for x, cell in enumerate(row):
                if cell:
                    if self.current_y + y >= 0:
                        self.grid[self.current_y + y][self.current_x + x] = self.current_color
        self._clear_lines()
        self._spawn_new_shape()

    def _clear_lines(self):
        lines_cleared = 0
        new_grid = []
        
        for row in self.grid:
            if all(cell is not None for cell in row):
                lines_cleared += 1
            else:
                new_grid.append(row)
        
        for _ in range(lines_cleared):
            new_grid.insert(0, [None for _ in range(GRID_WIDTH)])
        
        self.grid = new_grid
        self.score += lines_cleared * 100

    def update(self):
        if self.game_over:
            return
        
        current_time = pygame.time.get_ticks()
        if current_time - self.last_fall_time > self.fall_speed * 1000:
            if not self.move(0, 1):
                self._lock_shape()
            self.last_fall_time = current_time

    def _draw_grid(self):
        for y in range(GRID_HEIGHT):
            for x in range(GRID_WIDTH):
                rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE - 1, CELL_SIZE - 1)
                pygame.draw.rect(self.screen, GRAY, rect, 1)

    def _draw_shapes(self):
        for y in range(GRID_HEIGHT):
            for x in range(GRID_WIDTH):
                if self.grid[y][x]:
                    rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE - 1, CELL_SIZE - 1)
                    pygame.draw.rect(self.screen, self.grid[y][x], rect)
                    pygame.draw.rect(self.screen, GRAY, rect, 1)
        
        for y, row in enumerate(self.current_shape):
            for x, cell in enumerate(row):
                if cell:
                    rect = pygame.Rect((self.current_x + x) * CELL_SIZE, (self.current_y + y) * CELL_SIZE, CELL_SIZE - 1, CELL_SIZE - 1)
                    pygame.draw.rect(self.screen, self.current_color, rect)
                    pygame.draw.rect(self.screen, GRAY, rect, 1)

    def _draw_info(self):
        score_text = self.font.render(f"得分: {self.score}", True, WHITE)
        self.screen.blit(score_text, (GRID_WIDTH * CELL_SIZE + 10, 10))
        
        if self.game_over:
            game_over_text = self.font.render("游戏结束!", True, RED)
            self.screen.blit(game_over_text, (GRID_WIDTH * CELL_SIZE + 10, 50))
            
            restart_text = self.font.render("按 R 重新开始", True, WHITE)
            self.screen.blit(restart_text, (GRID_WIDTH * CELL_SIZE + 10, 90))

    def draw(self):
        self.screen.fill(BLACK)
        self._draw_grid()
        self._draw_shapes()
        self._draw_info()
        pygame.display.flip()

    def reset(self):
        self.grid = [[None for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
        self.score = 0
        self.game_over = False
        self._spawn_new_shape()

    def run(self):
        running = True
        while running:
            self.clock.tick(60)
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_LEFT:
                        self.move(-1, 0)
                    elif event.key == pygame.K_RIGHT:
                        self.move(1, 0)
                    elif event.key == pygame.K_DOWN:
                        self.move(0, 1)
                    elif event.key == pygame.K_UP:
                        self.rotate()
                    elif event.key == pygame.K_r and self.game_over:
                        self.reset()
            
            self.update()
            self.draw()

        pygame.quit()

def main():
    game = TetrisGame()
    game.run()

if __name__ == "__main__":
    main()
