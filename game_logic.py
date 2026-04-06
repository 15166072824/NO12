import json
import random
from typing import List, Dict

GRID_WIDTH, GRID_HEIGHT = 10, 20
SHAPES = {
    'I': [[1,1,1,1]], 'O': [[1,1],[1,1]], 'T': [[0,1,0],[1,1,1]],
    'S': [[0,1,1],[1,1,0]], 'Z': [[1,1,0],[0,1,1]], 'J': [[1,0,0],[1,1,1]], 'L': [[0,0,1],[1,1,1]]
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
    
    def lock(self, piece) -> int:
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
        self.color = None
        self.rotation = 0
    
    def rotate(self) -> List[List[int]]:
        return [list(row) for row in zip(*self.shape[::-1])]
    
    def get_shadow_y(self, grid: Grid) -> int:
        sy = self.y
        while grid.is_valid(self.x, sy + 1, self.shape):
            sy += 1
        return sy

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

class GameLogic(Singleton):
    def __init__(self):
        if hasattr(self, 'state'): return
        self.state = 'playing'
        self.grid = Grid()
        self.bag = Bag()
        self.score = Score()
        self.piece = Piece()
        self.next_piece = self.bag.next()
        self.lock_time = 0
        self.lock_limit = 500
        self.locked = False
    
    def spawn_piece(self, colors: Dict):
        self.piece = Piece()
        self.piece.type = self.next_piece
        self.piece.shape = SHAPES[self.next_piece]
        self.piece.color = colors[self.next_piece]
        self.piece.x = GRID_WIDTH//2 - len(self.piece.shape[0])//2
        self.piece.y = 0
        self.next_piece = self.bag.next()
        if not self.grid.is_valid(self.piece.x, self.piece.y, self.piece.shape):
            self.state = 'gameover'
            self.score.save()
    
    def move_left(self):
        if self.grid.is_valid(self.piece.x-1, self.piece.y, self.piece.shape):
            self.piece.x -= 1
            self.lock_time = 0
            self.locked = False
    
    def move_right(self):
        if self.grid.is_valid(self.piece.x+1, self.piece.y, self.piece.shape):
            self.piece.x += 1
            self.lock_time = 0
            self.locked = False
    
    def move_down(self) -> bool:
        if self.grid.is_valid(self.piece.x, self.piece.y+1, self.piece.shape):
            self.piece.y += 1
            self.lock_time = 0
            self.locked = False
            return True
        return False
    
    def rotate(self):
        rotated = self.piece.rotate()
        if self.grid.is_valid(self.piece.x, self.piece.y, rotated):
            self.piece.shape = rotated
            self.lock_time = 0
            self.locked = False
        else:
            for dx, dy in [(-1,0),(1,0),(0,-1),(-2,0),(2,0)]:
                if self.grid.is_valid(self.piece.x+dx, self.piece.y+dy, rotated):
                    self.piece.x += dx
                    self.piece.y += dy
                    self.piece.shape = rotated
                    self.lock_time = 0
                    self.locked = False
                    break
    
    def hard_drop(self):
        while self.grid.is_valid(self.piece.x, self.piece.y+1, self.piece.shape):
            self.piece.y += 1
            self.score.score += 2
        self.lock_piece()
    
    def lock_piece(self):
        lines = self.grid.lock(self.piece)
        if lines > 0:
            self.score.add(lines)
        else:
            self.score.combo = 0
        self.spawn_piece({})
        self.locked = False
    
    def toggle_pause(self):
        if self.state == 'playing':
            self.state = 'paused'
        elif self.state == 'paused':
            self.state = 'playing'
