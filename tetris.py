import pygame
import random
import sys

class Singleton(type):
    _instances = {}
    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]

class TetrisGame(metaclass=Singleton):
    SHAPES = [
        [[1,1,1,1]],
        [[1,1],[1,1]],
        [[1,1,1],[0,1,0]],
        [[1,1,1],[1,0,0]],
        [[1,1,1],[0,0,1]],
        [[1,1,0],[0,1,1]],
        [[0,1,1],[1,1,0]]
    ]
    COLORS = [(0,255,255),(255,255,0),(128,0,128),(255,165,0),(0,0,255),(0,255,0),(255,0,0)]
    
    def __init__(self):
        pygame.init()
        self.width, self.height = 800, 600
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption('Tetris')
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 40)
        self.cell_size = 30
        self.grid_cols = 10
        self.grid_rows = 20
        self.grid_x = (self.width - self.grid_cols * self.cell_size) // 2
        self.grid_y = (self.height - self.grid_rows * self.cell_size) // 2
        self.reset()
    
    def reset(self):
        self.grid = [[0]*self.grid_cols for _ in range(self.grid_rows)]
        self.current_piece = self.new_piece()
        self.score = 0
        self.game_over = False
        self.fall_time = 0
        self.fall_speed = 500
    
    def new_piece(self):
        idx = random.randint(0, len(self.SHAPES)-1)
        return {
            'shape': self.SHAPES[idx],
            'color': self.COLORS[idx],
            'x': self.grid_cols//2 - len(self.SHAPES[idx][0])//2,
            'y': 0
        }
    
    def check_collision(self, piece, dx=0, dy=0):
        for y, row in enumerate(piece['shape']):
            for x, cell in enumerate(row):
                if cell:
                    nx, ny = piece['x']+x+dx, piece['y']+y+dy
                    if nx<0 or nx>=self.grid_cols or ny>=self.grid_rows:
                        return True
                    if ny>=0 and self.grid[ny][nx]:
                        return True
        return False
    
    def rotate(self, piece):
        rotated = [list(row) for row in zip(*piece['shape'][::-1])]
        if not self.check_collision({'shape':rotated,'x':piece['x'],'y':piece['y']}):
            piece['shape'] = rotated
    
    def lock_piece(self):
        for y, row in enumerate(self.current_piece['shape']):
            for x, cell in enumerate(row):
                if cell:
                    self.grid[self.current_piece['y']+y][self.current_piece['x']+x] = self.current_piece['color']
        self.clear_lines()
        self.current_piece = self.new_piece()
        if self.check_collision(self.current_piece):
            self.game_over = True
    
    def clear_lines(self):
        lines = 0
        self.grid = [row for row in self.grid if any(c==0 for c in row)]
        lines = self.grid_rows - len(self.grid)
        self.grid = [[0]*self.grid_cols for _ in range(lines)] + self.grid
        self.score += lines*100*lines
    
    def draw(self):
        self.screen.fill((0,0,0))
        for y in range(self.grid_rows):
            for x in range(self.grid_cols):
                rect = (self.grid_x+x*self.cell_size, self.grid_y+y*self.cell_size, self.cell_size-1, self.cell_size-1)
                if self.grid[y][x]:
                    pygame.draw.rect(self.screen, self.grid[y][x], rect)
                pygame.draw.rect(self.screen, (50,50,50), rect, 1)
        if self.current_piece:
            for y, row in enumerate(self.current_piece['shape']):
                for x, cell in enumerate(row):
                    if cell:
                        rect = (self.grid_x+(self.current_piece['x']+x)*self.cell_size,
                               self.grid_y+(self.current_piece['y']+y)*self.cell_size,
                               self.cell_size-1, self.cell_size-1)
                        pygame.draw.rect(self.screen, self.current_piece['color'], rect)
        text = self.font.render(f'Score: {self.score}', True, (255,255,255))
        self.screen.blit(text, (20,20))
        if self.game_over:
            text = self.font.render('Game Over! Press R to Restart', True, (255,0,0))
            self.screen.blit(text, (self.width//2-180, self.height//2))
        pygame.display.flip()
    
    def run(self):
        while True:
            dt = self.clock.tick(60)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if e.type == pygame.KEYDOWN:
                    if self.game_over and e.key == pygame.K_r:
                        self.reset()
                    if not self.game_over:
                        if e.key == pygame.K_LEFT and not self.check_collision(self.current_piece, -1, 0):
                            self.current_piece['x'] -= 1
                        if e.key == pygame.K_RIGHT and not self.check_collision(self.current_piece, 1, 0):
                            self.current_piece['x'] += 1
                        if e.key == pygame.K_DOWN and not self.check_collision(self.current_piece, 0, 1):
                            self.current_piece['y'] += 1
                        if e.key == pygame.K_UP:
                            self.rotate(self.current_piece)
            if not self.game_over:
                self.fall_time += dt
                if self.fall_time >= self.fall_speed:
                    self.fall_time = 0
                    if not self.check_collision(self.current_piece, 0, 1):
                        self.current_piece['y'] += 1
                    else:
                        self.lock_piece()
            self.draw()

if __name__ == '__main__':
    TetrisGame().run()
