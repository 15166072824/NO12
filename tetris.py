import pygame
import json
import random
import os
import sys
from typing import Optional, Tuple, List, Dict

pygame.init()
pygame.mixer.init()

SCREEN_WIDTH, SCREEN_HEIGHT = 800, 600
CELL_SIZE = 30
GRID_WIDTH, GRID_HEIGHT = 10, 20
GRID_X, GRID_Y = 200, 50

COLORS = {
    'I': (0, 255, 255), 'O': (255, 255, 0), 'T': (128, 0, 128),
    'S': (0, 255, 0), 'Z': (255, 0, 0), 'J': (0, 0, 255), 'L': (255, 165, 0),
    'bg': (20, 20, 30), 'grid': (50, 50, 70), 'text': (255, 255, 255),
    'shadow': (100, 100, 100, 100)
}

SHAPES = {
    'I': [[1,1,1,1]], 'O': [[1,1],[1,1]], 'T': [[0,1,0],[1,1,1]],
    'S': [[0,1,1],[1,1,0]], 'Z': [[1,1,0],[0,1,1]], 'J': [[1,0,0],[1,1,1]], 'L': [[0,0,1],[1,1,1]]
}

KEYS = {
    'left': pygame.K_LEFT, 'right': pygame.K_RIGHT, 'down': pygame.K_DOWN,
    'up': pygame.K_UP, 'drop': pygame.K_SPACE, 'rotate': pygame.K_z, 'pause': pygame.K_p
}

class Singleton:
    _instances = {}
    def __new__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super().__new__(cls)
        return cls._instances[cls]

class Grid(Singleton):
    def __init__(self):
        if hasattr(self, 'grid'): return
        self.grid = [[None for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
    
    def is_valid(self, x: int, y: int, shape: List[List[int]]) -> bool:
        for dy, row in enumerate(shape):
            for dx, cell in enumerate(row):
                if cell:
                    nx, ny = x + dx, y + dy
                    if nx < 0 or nx >= GRID_WIDTH or ny >= GRID_HEIGHT or (ny >= 0 and self.grid[ny][nx]):
                        return False
        return True
    
    def lock(self, piece) -> bool:
        for dy, row in enumerate(piece.shape):
            for dx, cell in enumerate(row):
                if cell and piece.y + dy >= 0:
                    self.grid[piece.y + dy][piece.x + dx] = piece.color
        return self.clear_lines()
    
    def clear_lines(self) -> int:
        lines = [i for i, row in enumerate(self.grid) if all(row)]
        for i in lines:
            self.grid.pop(i)
            self.grid.insert(0, [None]*GRID_WIDTH)
        return len(lines)

class Piece(Singleton):
    def __init__(self, x: int = GRID_WIDTH//2, y: int = 0):
        if hasattr(self, 'shape'): return
        self.x, self.y = x, y
        self.type = random.choice(list(SHAPES.keys()))
        self.shape = SHAPES[self.type]
        self.color = COLORS[self.type]
        self.rotation = 0
    
    def rotate(self) -> List[List[int]]:
        return [list(row) for row in zip(*self.shape[::-1])]
    
    def get_shadow(self, grid: Grid) -> int:
        sy = self.y
        while grid.is_valid(self.x, sy + 1, self.shape):
            sy += 1
        return sy
    
    def wall_kick(self, grid: Grid, dx: int, dy: int) -> bool:
        if grid.is_valid(self.x + dx, self.y + dy, self.shape):
            self.x += dx; self.y += dy; return True
        return False

class Bag(Singleton):
    def __init__(self):
        if hasattr(self, 'pieces'): return
        self.pieces = []
        self.fill()
    
    def fill(self):
        self.pieces = list(SHAPES.keys())
        random.shuffle(self.pieces)
    
    def next(self) -> str:
        if not self.pieces: self.fill()
        return self.pieces.pop()

class Input(Singleton):
    def __init__(self):
        if hasattr(self, 'keys'): return
        self.keys = KEYS.copy()
        self.last = pygame.time.get_ticks()
        self.delay = 150
    
    def get(self) -> Dict:
        events = pygame.event.get()
        for e in events:
            if e.type == pygame.QUIT: sys.exit()
        return {k: pygame.key.get_pressed()[v] for k, v in self.keys.items()}

class Render(Singleton):
    def __init__(self, screen: pygame.Surface):
        if hasattr(self, 'screen'): return
        self.screen = screen
        self.font = pygame.font.Font(None, 36)
    
    def draw_cell(self, x: int, y: int, color: Tuple, alpha: int = 255):
        r = pygame.Rect(GRID_X + x*CELL_SIZE + 1, GRID_Y + y*CELL_SIZE + 1, CELL_SIZE-2, CELL_SIZE-2)
        if alpha < 255:
            s = pygame.Surface((CELL_SIZE-2, CELL_SIZE-2), pygame.SRCALPHA)
            s.fill((*color, alpha))
            self.screen.blit(s, r)
        else:
            pygame.draw.rect(self.screen, color, r)
            pygame.draw.rect(self.screen, (*color, 100), r, 2)
    
    def draw_grid(self, grid: Grid):
        for y, row in enumerate(grid.grid):
            for x, cell in enumerate(row):
                if cell: self.draw_cell(x, y, cell)
        for x in range(GRID_WIDTH):
            for y in range(GRID_HEIGHT):
                r = pygame.Rect(GRID_X + x*CELL_SIZE, GRID_Y + y*CELL_SIZE, CELL_SIZE, CELL_SIZE)
                pygame.draw.rect(self.screen, COLORS['grid'], r, 1)
    
    def draw_piece(self, piece: Piece, shadow: int = None):
        if shadow is not None:
            for dy, row in enumerate(piece.shape):
                for dx, cell in enumerate(row):
                    if cell: self.draw_cell(piece.x+dx, shadow+dy, piece.color, 100)
        for dy, row in enumerate(piece.shape):
            for dx, cell in enumerate(row):
                if cell: self.draw_cell(piece.x+dx, piece.y+dy, piece.color)
    
    def draw_ui(self, score: 'Score', state: str):
        t = self.font.render(f'SCORE: {score.score}', True, COLORS['text'])
        self.screen.blit(t, (20, 20))
        t = self.font.render(f'LEVEL: {score.level}', True, COLORS['text'])
        self.screen.blit(t, (20, 60))
        t = self.font.render(f'LINES: {score.lines}', True, COLORS['text'])
        self.screen.blit(t, (20, 100))
        t = self.font.render(f'COMBO: {score.combo}', True, COLORS['text'])
        self.screen.blit(t, (20, 140))
        if state == 'pause':
            t = self.font.render('PAUSED', True, (255, 255, 0))
            self.screen.blit(t, (SCREEN_WIDTH//2 - 80, SCREEN_HEIGHT//2))

class Sound(Singleton):
    def __init__(self):
        if hasattr(self, 'sounds'): return
        self.sounds = {}
        try:
            self.sounds['drop'] = pygame.mixer.Sound(buffer=bytes([0]*1000))
            self.sounds['clear'] = pygame.mixer.Sound(buffer=bytes([0]*1000))
        except: pass
    
    def play(self, name: str):
        if name in self.sounds: self.sounds[name].play()

class Score(Singleton):
    def __init__(self):
        if hasattr(self, 'score'): return
        self.score = 0
        self.lines = 0
        self.level = 1
        self.combo = 0
        self.high = self.load()
    
    def load(self) -> int:
        try:
            with open('tetris_save.json') as f: return json.load(f).get('high', 0)
        except: return 0
    
    def save(self):
        with open('tetris_save.json', 'w') as f: json.dump({'high': max(self.score, self.high)}, f)
    
    def add(self, lines: int, tspin: bool = False):
        base = [0, 100, 300, 500, 800][lines] * self.level
        if tspin: base *= 1.5
        base *= (1 + self.combo * 0.5)
        self.score += int(base)
        self.lines += lines
        self.combo += 1
        self.level = self.lines // 10 + 1
    
    def reset(self):
        self.score = 0
        self.lines = 0
        self.level = 1
        self.combo = 0

class Game(Singleton):
    def __init__(self):
        if hasattr(self, 'state'): return
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption('Tetris')
        self.clock = pygame.time.Clock()
        self.state = 'playing'
        self.grid = Grid()
        self.bag = Bag()
        self.input = Input()
        self.render = Render(self.screen)
        self.sound = Sound()
        self.score = Score()
        self.piece = Piece()
        self.next_piece = self.bag.next()
        self.last_drop = pygame.time.get_ticks()
        self.lock_time = 0
        self.lock_limit = 500
        self.locked = False
    
    def spawn(self):
        self.piece = Piece()
        self.piece.type = self.next_piece
        self.piece.shape = SHAPES[self.next_piece]
        self.piece.color = COLORS[self.next_piece]
        self.piece.x, self.piece.y = GRID_WIDTH//2 - len(self.piece.shape[0])//2, 0
        self.next_piece = self.bag.next()
        if not self.grid.is_valid(self.piece.x, self.piece.y, self.piece.shape):
            self.state = 'gameover'
            self.score.save()
    
    def update(self):
        if self.state != 'playing': return
        keys = self.input.get()
        now = pygame.time.get_ticks()
        drop_speed = max(50, 800 - self.score.level * 50)
        
        if keys['left'] and now - self.input.last > self.input.delay:
            if self.grid.is_valid(self.piece.x-1, self.piece.y, self.piece.shape):
                self.piece.x -= 1; self.lock_time = now
            self.input.last = now
        if keys['right'] and now - self.input.last > self.input.delay:
            if self.grid.is_valid(self.piece.x+1, self.piece.y, self.piece.shape):
                self.piece.x += 1; self.lock_time = now
            self.input.last = now
        if keys['down']:
            if self.grid.is_valid(self.piece.x, self.piece.y+1, self.piece.shape):
                self.piece.y += 1; self.score.score += 1
                self.lock_time = now
        if keys['rotate'] and now - self.input.last > 200:
            rotated = self.piece.rotate()
            if self.grid.is_valid(self.piece.x, self.piece.y, rotated):
                self.piece.shape = rotated; self.lock_time = now
            else:
                for dx, dy in [(-1,0),(1,0),(0,-1),(-2,0),(2,0)]:
                    if self.grid.is_valid(self.piece.x+dx, self.piece.y+dy, rotated):
                        self.piece.x += dx; self.piece.y += dy
                        self.piece.shape = rotated; self.lock_time = now; break
            self.input.last = now
        if keys['drop']:
            while self.grid.is_valid(self.piece.x, self.piece.y+1, self.piece.shape):
                self.piece.y += 1; self.score.score += 2
            self.lock()
        if keys['pause']:
            self.state = 'pause' if self.state == 'playing' else 'playing'
            keys['pause'] = False
        
        if now - self.last_drop > drop_speed:
            if self.grid.is_valid(self.piece.x, self.piece.y+1, self.piece.shape):
                self.piece.y += 1
                self.locked = False
            else:
                if not self.locked:
                    self.lock_time = now
                    self.locked = True
                elif now - self.lock_time > self.lock_limit:
                    self.lock()
            self.last_drop = now
    
    def lock(self):
        lines = self.grid.lock(self.piece)
        if lines > 0:
            self.score.add(lines)
            self.sound.play('clear')
        else:
            self.score.combo = 0
            self.sound.play('drop')
        self.spawn()
        self.locked = False
    
    def draw(self):
        self.screen.fill(COLORS['bg'])
        self.render.draw_grid(self.grid)
        shadow = self.piece.get_shadow(self.grid)
        self.render.draw_piece(self.piece, shadow)
        self.render.draw_ui(self.score, self.state)
        pygame.display.flip()
    
    def run(self):
        while True:
            self.update()
            self.draw()
            self.clock.tick(60)

if __name__ == '__main__':
    game = Game()
    game.run()
