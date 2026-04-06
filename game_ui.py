import pygame
from typing import Tuple, Dict
from game_logic import Grid, Piece, Score, GameLogic

SCREEN_WIDTH, SCREEN_HEIGHT = 800, 600
CELL_SIZE = 30
GRID_WIDTH, GRID_HEIGHT = 10, 20
GRID_X, GRID_Y = 200, 50

COLORS = {
    'I': (0, 255, 255), 'O': (255, 255, 0), 'T': (128, 0, 128),
    'S': (0, 255, 0), 'Z': (255, 0, 0), 'J': (0, 0, 255), 'L': (255, 165, 0),
    'bg': (20, 20, 30), 'grid': (50, 50, 70), 'text': (255, 255, 255),
    'shadow': (80, 80, 100)
}

KEYS = {
    'left': pygame.K_LEFT, 'right': pygame.K_RIGHT, 'down': pygame.K_DOWN,
    'up': pygame.K_UP, 'drop': pygame.K_SPACE, 'rotate': pygame.K_z, 'pause': pygame.K_p
}

def get_shadow_color(color: Tuple[int, int, int]) -> Tuple[int, int, int]:
    r = max(0, color[0] - 80)
    g = max(0, color[1] - 80)
    b = max(0, color[2] - 80)
    return (r, g, b)

class Renderer:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.font = pygame.font.Font(None, 36)
    
    def draw_cell(self, x: int, y: int, color: Tuple[int, int, int], alpha: int = 255, is_shadow: bool = False):
        rect = pygame.Rect(GRID_X + x * CELL_SIZE + 1, GRID_Y + y * CELL_SIZE + 1, CELL_SIZE - 2, CELL_SIZE - 2)
        
        if is_shadow:
            shadow_color = get_shadow_color(color)
            surface = pygame.Surface((CELL_SIZE - 2, CELL_SIZE - 2), pygame.SRCALPHA)
            surface.fill((*shadow_color, alpha))
            self.screen.blit(surface, rect)
        else:
            pygame.draw.rect(self.screen, color, rect)
            highlight = (min(255, color[0] + 60), min(255, color[1] + 60), min(255, color[2] + 60))
            pygame.draw.rect(self.screen, highlight, rect, 2)
    
    def draw_grid(self, grid: Grid):
        for y, row in enumerate(grid.grid):
            for x, cell in enumerate(row):
                if cell:
                    self.draw_cell(x, y, cell)
        
        for x in range(GRID_WIDTH):
            for y in range(GRID_HEIGHT):
                rect = pygame.Rect(GRID_X + x * CELL_SIZE, GRID_Y + y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                pygame.draw.rect(self.screen, COLORS['grid'], rect, 1)
    
    def draw_piece(self, piece: Piece, shadow_y: int = None):
        if shadow_y is not None:
            for dy, row in enumerate(piece.shape):
                for dx, cell in enumerate(row):
                    if cell:
                        self.draw_cell(piece.x + dx, shadow_y + dy, piece.color, alpha=120, is_shadow=True)
        
        for dy, row in enumerate(piece.shape):
            for dx, cell in enumerate(row):
                if cell:
                    self.draw_cell(piece.x + dx, piece.y + dy, piece.color)
    
    def draw_ui(self, score: Score, state: str):
        text = self.font.render(f'SCORE: {score.score}', True, COLORS['text'])
        self.screen.blit(text, (20, 20))
        
        text = self.font.render(f'LEVEL: {score.level}', True, COLORS['text'])
        self.screen.blit(text, (20, 60))
        
        text = self.font.render(f'LINES: {score.lines}', True, COLORS['text'])
        self.screen.blit(text, (20, 100))
        
        text = self.font.render(f'COMBO: {score.combo}', True, COLORS['text'])
        self.screen.blit(text, (20, 140))
        
        text = self.font.render(f'HIGH: {score.high}', True, (255, 215, 0))
        self.screen.blit(text, (20, 180))
        
        if state == 'paused':
            text = self.font.render('PAUSED', True, (255, 255, 0))
            self.screen.blit(text, (SCREEN_WIDTH // 2 - 80, SCREEN_HEIGHT // 2))
        
        if state == 'gameover':
            text = self.font.render('GAME OVER', True, (255, 0, 0))
            self.screen.blit(text, (SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2))

class InputHandler:
    def __init__(self):
        self.last_move_time = 0
        self.move_delay = 150
        self.last_rotate_time = 0
        self.rotate_delay = 200
    
    def get_events(self):
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()
        return events
    
    def get_keys(self):
        return pygame.key.get_pressed()
    
    def handle_movement(self, game: GameLogic, current_time: int):
        keys = self.get_keys()
        
        if game.state != 'playing':
            return
        
        if keys[KEYS['left']] and current_time - self.last_move_time > self.move_delay:
            game.move_left()
            self.last_move_time = current_time
        
        if keys[KEYS['right']] and current_time - self.last_move_time > self.move_delay:
            game.move_right()
            self.last_move_time = current_time
        
        if keys[KEYS['down']]:
            game.move_down()
        
        if keys[KEYS['rotate']] and current_time - self.last_rotate_time > self.rotate_delay:
            game.rotate()
            self.last_rotate_time = current_time
        
        if keys[KEYS['drop']]:
            game.hard_drop()
        
        if keys[KEYS['pause']]:
            game.toggle_pause()
            pygame.time.wait(200)
