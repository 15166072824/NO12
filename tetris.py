import pygame
import random
import json
import os
import math
from enum import Enum

class GameState(Enum):
    MENU = 0
    GAME = 1
    PAUSE = 2
    GAME_OVER = 3

class Direction(Enum):
    LEFT = 0
    RIGHT = 1
    DOWN = 2

class TetrominoType(Enum):
    I = 0
    J = 1
    L = 2
    O = 3
    S = 4
    T = 5
    Z = 6

class Tetris:
    def __new__(cls):
        if not hasattr(cls, 'instance'):
            cls.instance = super(Tetris, cls).__new__(cls)
        return cls.instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            self.grid_width = 10
            self.grid_height = 20
            self.cell_size = 30
            self.screen_width = self.grid_width * self.cell_size + 300
            self.screen_height = self.grid_height * self.cell_size
            self.fps = 60
            self.game_state = GameState.MENU
            self.score = 0
            self.level = 1
            self.lines = 0
            self.high_score = 0
            self.combo = 0
            self.lock_delay = 30
            self.lock_counter = 0
            self.soft_drop_speed = 5
            self.hard_drop_distance = 0
            self.keys = {
                'left': pygame.K_LEFT,
                'right': pygame.K_RIGHT,
                'down': pygame.K_DOWN,
                'up': pygame.K_UP,
                'space': pygame.K_SPACE,
                'pause': pygame.K_p
            }
            self.tetrominoes = {
                TetrominoType.I: [[0, 0, 0, 0], [1, 1, 1, 1], [0, 0, 0, 0], [0, 0, 0, 0]],
                TetrominoType.J: [[1, 0, 0], [1, 1, 1], [0, 0, 0]],
                TetrominoType.L: [[0, 0, 1], [1, 1, 1], [0, 0, 0]],
                TetrominoType.O: [[1, 1], [1, 1]],
                TetrominoType.S: [[0, 1, 1], [1, 1, 0], [0, 0, 0]],
                TetrominoType.T: [[0, 1, 0], [1, 1, 1], [0, 0, 0]],
                TetrominoType.Z: [[1, 1, 0], [0, 1, 1], [0, 0, 0]]
            }
            self.colors = {
                TetrominoType.I: (0, 255, 255),
                TetrominoType.J: (0, 0, 255),
                TetrominoType.L: (255, 165, 0),
                TetrominoType.O: (255, 255, 0),
                TetrominoType.S: (0, 255, 0),
                TetrominoType.T: (128, 0, 128),
                TetrominoType.Z: (255, 0, 0)
            }
            self.grid = [[0 for _ in range(self.grid_width)] for _ in range(self.grid_height)]
            self.current_tetromino = None
            self.next_tetromino = None
            self.hold_tetromino = None
            self.can_hold = True
            self.bag = []
            self.particles = []
            self.vibration = 0
            self.load_high_score()
            self.init_pygame()
            self.reset_game()
    
    def init_pygame(self):
        pygame.init()
        pygame.display.set_caption('Tetris')
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
    
    def load_high_score(self):
        if os.path.exists('high_score.json'):
            with open('high_score.json', 'r') as f:
                data = json.load(f)
                self.high_score = data.get('high_score', 0)
    
    def save_high_score(self):
        with open('high_score.json', 'w') as f:
            json.dump({'high_score': self.high_score}, f)
    
    def reset_game(self):
        self.grid = [[0 for _ in range(self.grid_width)] for _ in range(self.grid_height)]
        self.score = 0
        self.level = 1
        self.lines = 0
        self.combo = 0
        self.lock_counter = 0
        self.hard_drop_distance = 0
        self.can_hold = True
        self.particles = []
        self.vibration = 0
        self.bag = []
        self.current_tetromino = self.get_next_tetromino()
        self.next_tetromino = self.get_next_tetromino()
        self.hold_tetromino = None
    
    def get_next_tetromino(self):
        if not self.bag:
            self.bag = list(TetrominoType)
            random.shuffle(self.bag)
        tetromino_type = self.bag.pop()
        return {
            'type': tetromino_type,
            'shape': self.tetrominoes[tetromino_type],
            'x': self.grid_width // 2 - len(self.tetrominoes[tetromino_type][0]) // 2,
            'y': 0,
            'rotation': 0
        }
    
    def rotate(self, tetromino):
        shape = tetromino['shape']
        rotated = list(zip(*reversed(shape)))
        rotated = [list(row) for row in rotated]
        return rotated
    
    def check_collision(self, tetromino, offset_x=0, offset_y=0):
        shape = tetromino['shape']
        for y, row in enumerate(shape):
            for x, cell in enumerate(row):
                if cell:
                    new_x = tetromino['x'] + x + offset_x
                    new_y = tetromino['y'] + y + offset_y
                    if (new_x < 0 or new_x >= self.grid_width or
                        new_y >= self.grid_height or
                        (new_y >= 0 and self.grid[new_y][new_x])):
                        return True
        return False
    
    def move(self, direction):
        if self.game_state != GameState.GAME:
            return
        
        if direction == Direction.LEFT:
            if not self.check_collision(self.current_tetromino, -1, 0):
                self.current_tetromino['x'] -= 1
                self.lock_counter = 0
        elif direction == Direction.RIGHT:
            if not self.check_collision(self.current_tetromino, 1, 0):
                self.current_tetromino['x'] += 1
                self.lock_counter = 0
        elif direction == Direction.DOWN:
            if not self.check_collision(self.current_tetromino, 0, 1):
                self.current_tetromino['y'] += 1
                self.lock_counter = 0
                self.hard_drop_distance += 1
            else:
                self.lock_counter += 1
                if self.lock_counter >= self.lock_delay:
                    self.lock_tetromino()
    
    def hard_drop(self):
        if self.game_state != GameState.GAME:
            return
        
        distance = 0
        while not self.check_collision(self.current_tetromino, 0, distance + 1):
            distance += 1
        self.current_tetromino['y'] += distance
        self.score += distance
        self.lock_tetromino()
    
    def rotate_tetromino(self):
        if self.game_state != GameState.GAME:
            return
        
        rotated_shape = self.rotate(self.current_tetromino)
        test_tetromino = {
            'type': self.current_tetromino['type'],
            'shape': rotated_shape,
            'x': self.current_tetromino['x'],
            'y': self.current_tetromino['y'],
            'rotation': (self.current_tetromino['rotation'] + 1) % 4
        }
        
        kick_offsets = [(0, 0), (-1, 0), (1, 0), (0, -1), (-2, 0), (2, 0)]
        for offset_x, offset_y in kick_offsets:
            test_tetromino['x'] = self.current_tetromino['x'] + offset_x
            test_tetromino['y'] = self.current_tetromino['y'] + offset_y
            if not self.check_collision(test_tetromino):
                self.current_tetromino = test_tetromino
                self.lock_counter = 0
                break
    
    def lock_tetromino(self):
        shape = self.current_tetromino['shape']
        for y, row in enumerate(shape):
            for x, cell in enumerate(row):
                if cell:
                    grid_y = self.current_tetromino['y'] + y
                    grid_x = self.current_tetromino['x'] + x
                    if grid_y >= 0:
                        self.grid[grid_y][grid_x] = self.current_tetromino['type']
        
        self.clear_lines()
        self.current_tetromino = self.next_tetromino
        self.next_tetromino = self.get_next_tetromino()
        self.can_hold = True
        self.lock_counter = 0
        self.hard_drop_distance = 0
        
        if self.check_collision(self.current_tetromino):
            self.game_state = GameState.GAME_OVER
            if self.score > self.high_score:
                self.high_score = self.score
                self.save_high_score()
    
    def clear_lines(self):
        lines_cleared = 0
        lines_to_clear = []
        
        for y in range(self.grid_height - 1, -1, -1):
            if all(self.grid[y]):
                lines_to_clear.append(y)
                lines_cleared += 1
        
        for y in lines_to_clear:
            del self.grid[y]
            self.grid.insert(0, [0 for _ in range(self.grid_width)])
        
        if lines_cleared > 0:
            self.combo += 1
            self.lines += lines_cleared
            self.level = self.lines // 10 + 1
            
            points = [0, 100, 300, 500, 800]
            score = points[lines_cleared] * self.level
            if self.combo > 1:
                score += (self.combo - 1) * 50
            self.score += score
            
            self.create_particles(lines_to_clear)
            self.vibration = 10
    
    def create_particles(self, lines):
        for line in lines:
            for x in range(self.grid_width):
                particle = {
                    'x': x * self.cell_size + self.cell_size // 2,
                    'y': line * self.cell_size + self.cell_size // 2,
                    'vx': random.uniform(-2, 2),
                    'vy': random.uniform(-5, -2),
                    'life': 60,
                    'color': (255, 255, 255)
                }
                self.particles.append(particle)
    
    def update_particles(self):
        for particle in self.particles[:]:
            particle['x'] += particle['vx']
            particle['y'] += particle['vy']
            particle['vy'] += 0.2
            particle['life'] -= 1
            if particle['life'] <= 0:
                self.particles.remove(particle)
    
    def hold(self):
        if self.game_state != GameState.GAME or not self.can_hold:
            return
        
        if self.hold_tetromino:
            self.current_tetromino, self.hold_tetromino = self.hold_tetromino, self.current_tetromino
            self.current_tetromino['x'] = self.grid_width // 2 - len(self.current_tetromino['shape'][0]) // 2
            self.current_tetromino['y'] = 0
            self.current_tetromino['rotation'] = 0
        else:
            self.hold_tetromino = self.current_tetromino
            self.current_tetromino = self.next_tetromino
            self.next_tetromino = self.get_next_tetromino()
        
        self.can_hold = False
    
    def get_shadow_position(self, tetromino):
        y = tetromino['y']
        while not self.check_collision(tetromino, 0, y - tetromino['y'] + 1):
            y += 1
        return y
    
    def draw_grid(self):
        for y in range(self.grid_height):
            for x in range(self.grid_width):
                rect = pygame.Rect(x * self.cell_size, y * self.cell_size, self.cell_size, self.cell_size)
                pygame.draw.rect(self.screen, (30, 30, 30), rect, 1)
                if self.grid[y][x]:
                    color = self.colors[self.grid[y][x]]
                    pygame.draw.rect(self.screen, color, rect)
                    pygame.draw.rect(self.screen, (255, 255, 255), rect, 1)
    
    def draw_tetromino(self, tetromino, offset_x=0, offset_y=0, alpha=255):
        shape = tetromino['shape']
        color = self.colors[tetromino['type']]
        color = (color[0], color[1], color[2], alpha)
        surface = pygame.Surface((len(shape[0]) * self.cell_size, len(shape) * self.cell_size), pygame.SRCALPHA)
        
        for y, row in enumerate(shape):
            for x, cell in enumerate(row):
                if cell:
                    rect = pygame.Rect(x * self.cell_size, y * self.cell_size, self.cell_size, self.cell_size)
                    pygame.draw.rect(surface, color, rect)
                    pygame.draw.rect(surface, (255, 255, 255, alpha), rect, 1)
        
        self.screen.blit(surface, ((tetromino['x'] + offset_x) * self.cell_size, (tetromino['y'] + offset_y) * self.cell_size))
    
    def draw_shadow(self, tetromino):
        shadow_y = self.get_shadow_position(tetromino)
        shadow_tetromino = tetromino.copy()
        shadow_tetromino['y'] = shadow_y
        self.draw_tetromino(shadow_tetromino, 0, 0, 100)
    
    def draw_next_tetromino(self):
        if self.next_tetromino:
            self.draw_tetromino(self.next_tetromino, 12, 2)
    
    def draw_hold_tetromino(self):
        if self.hold_tetromino:
            self.draw_tetromino(self.hold_tetromino, 12, 10)
    
    def draw_ui(self):
        # Score
        score_text = self.font.render(f'Score: {self.score}', True, (255, 255, 255))
        self.screen.blit(score_text, (self.grid_width * self.cell_size + 20, 20))
        
        # High Score
        high_score_text = self.small_font.render(f'High Score: {self.high_score}', True, (255, 255, 255))
        self.screen.blit(high_score_text, (self.grid_width * self.cell_size + 20, 60))
        
        # Level
        level_text = self.font.render(f'Level: {self.level}', True, (255, 255, 255))
        self.screen.blit(level_text, (self.grid_width * self.cell_size + 20, 100))
        
        # Lines
        lines_text = self.font.render(f'Lines: {self.lines}', True, (255, 255, 255))
        self.screen.blit(lines_text, (self.grid_width * self.cell_size + 20, 140))
        
        # Combo
        if self.combo > 1:
            combo_text = self.font.render(f'Combo: {self.combo}', True, (255, 215, 0))
            self.screen.blit(combo_text, (self.grid_width * self.cell_size + 20, 180))
        
        # Next
        next_text = self.font.render('Next:', True, (255, 255, 255))
        self.screen.blit(next_text, (self.grid_width * self.cell_size + 20, 220))
        
        # Hold
        hold_text = self.font.render('Hold:', True, (255, 255, 255))
        self.screen.blit(hold_text, (self.grid_width * self.cell_size + 20, 320))
        
        # Controls
        controls_text = self.small_font.render('Controls:', True, (255, 255, 255))
        self.screen.blit(controls_text, (self.grid_width * self.cell_size + 20, 420))
        
        control_keys = [
            'Left: Left Arrow',
            'Right: Right Arrow',
            'Down: Down Arrow',
            'Rotate: Up Arrow',
            'Hard Drop: Space',
            'Hold: C',
            'Pause: P'
        ]
        
        for i, key in enumerate(control_keys):
            key_text = self.small_font.render(key, True, (200, 200, 200))
            self.screen.blit(key_text, (self.grid_width * self.cell_size + 20, 450 + i * 25))
    
    def draw_particles(self):
        for particle in self.particles:
            pygame.draw.circle(self.screen, particle['color'], (int(particle['x']), int(particle['y'])), 3)
    
    def draw_menu(self):
        self.screen.fill((0, 0, 0))
        
        title_text = self.font.render('Tetris', True, (255, 255, 255))
        self.screen.blit(title_text, (self.screen_width // 2 - title_text.get_width() // 2, 100))
        
        start_text = self.font.render('Press Space to Start', True, (255, 255, 255))
        self.screen.blit(start_text, (self.screen_width // 2 - start_text.get_width() // 2, 200))
        
        high_score_text = self.font.render(f'High Score: {self.high_score}', True, (255, 215, 0))
        self.screen.blit(high_score_text, (self.screen_width // 2 - high_score_text.get_width() // 2, 250))
    
    def draw_game_over(self):
        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        
        game_over_text = self.font.render('Game Over', True, (255, 255, 255))
        self.screen.blit(game_over_text, (self.screen_width // 2 - game_over_text.get_width() // 2, 150))
        
        score_text = self.font.render(f'Score: {self.score}', True, (255, 255, 255))
        self.screen.blit(score_text, (self.screen_width // 2 - score_text.get_width() // 2, 200))
        
        restart_text = self.font.render('Press Space to Restart', True, (255, 255, 255))
        self.screen.blit(restart_text, (self.screen_width // 2 - restart_text.get_width() // 2, 250))
    
    def draw_pause(self):
        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        
        pause_text = self.font.render('Paused', True, (255, 255, 255))
        self.screen.blit(pause_text, (self.screen_width // 2 - pause_text.get_width() // 2, 150))
        
        resume_text = self.font.render('Press P to Resume', True, (255, 255, 255))
        self.screen.blit(resume_text, (self.screen_width // 2 - resume_text.get_width() // 2, 200))
    
    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            if event.type == pygame.KEYDOWN:
                if self.game_state == GameState.MENU:
                    if event.key == pygame.K_SPACE:
                        self.game_state = GameState.GAME
                elif self.game_state == GameState.GAME:
                    if event.key == self.keys['left']:
                        self.move(Direction.LEFT)
                    elif event.key == self.keys['right']:
                        self.move(Direction.RIGHT)
                    elif event.key == self.keys['down']:
                        self.move(Direction.DOWN)
                    elif event.key == self.keys['up']:
                        self.rotate_tetromino()
                    elif event.key == self.keys['space']:
                        self.hard_drop()
                    elif event.key == pygame.K_c:
                        self.hold()
                    elif event.key == self.keys['pause']:
                        self.game_state = GameState.PAUSE
                elif self.game_state == GameState.PAUSE:
                    if event.key == self.keys['pause']:
                        self.game_state = GameState.GAME
                elif self.game_state == GameState.GAME_OVER:
                    if event.key == pygame.K_SPACE:
                        self.reset_game()
                        self.game_state = GameState.GAME
        
        return True
    
    def update(self):
        if self.game_state == GameState.GAME:
            # Soft drop
            keys = pygame.key.get_pressed()
            if keys[self.keys['down']]:
                if pygame.time.get_ticks() % (self.fps // self.soft_drop_speed) == 0:
                    self.move(Direction.DOWN)
            else:
                # Automatic drop
                drop_speed = max(1, 60 - (self.level - 1) * 5)
                if pygame.time.get_ticks() % drop_speed == 0:
                    self.move(Direction.DOWN)
            
            # Update particles
            self.update_particles()
            
            # Update vibration
            if self.vibration > 0:
                self.vibration -= 1
    
    def draw(self):
        self.screen.fill((0, 0, 0))
        
        if self.game_state == GameState.MENU:
            self.draw_menu()
        elif self.game_state == GameState.GAME:
            self.draw_grid()
            self.draw_shadow(self.current_tetromino)
            self.draw_tetromino(self.current_tetromino)
            self.draw_next_tetromino()
            self.draw_hold_tetromino()
            self.draw_ui()
            self.draw_particles()
        elif self.game_state == GameState.PAUSE:
            self.draw_grid()
            self.draw_shadow(self.current_tetromino)
            self.draw_tetromino(self.current_tetromino)
            self.draw_next_tetromino()
            self.draw_hold_tetromino()
            self.draw_ui()
            self.draw_pause()
        elif self.game_state == GameState.GAME_OVER:
            self.draw_grid()
            for y in range(self.grid_height):
                for x in range(self.grid_width):
                    if self.grid[y][x]:
                        rect = pygame.Rect(x * self.cell_size, y * self.cell_size, self.cell_size, self.cell_size)
                        color = self.colors[self.grid[y][x]]
                        pygame.draw.rect(self.screen, color, rect)
                        pygame.draw.rect(self.screen, (255, 255, 255), rect, 1)
            self.draw_game_over()
        
        # Vibration effect
        if self.vibration > 0:
            offset = random.randint(-1, 1)
            temp_surface = self.screen.copy()
            self.screen.fill((0, 0, 0))
            self.screen.blit(temp_surface, (offset, offset))
        
        pygame.display.flip()
    
    def run(self):
        running = True
        while running:
            running = self.handle_input()
            self.update()
            self.draw()
            self.clock.tick(self.fps)
        
        pygame.quit()

if __name__ == '__main__':
    game = Tetris()
    game.run()