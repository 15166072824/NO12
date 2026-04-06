import pygame
import random
import json
import os
import time
from collections import deque

class Singleton:
    _instance = None
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Singleton, cls).__new__(cls)
        return cls._instance

class Game(Singleton):
    def __init__(self):
        pygame.init()
        self.width, self.height = 800, 600
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Advanced Tetris")
        self.clock = pygame.time.Clock()
        self.fps = 60
        
        self.grid = Grid()
        self.piece_manager = PieceManager()
        self.input_handler = InputHandler()
        self.renderer = Renderer()
        self.sound_manager = SoundManager()
        self.score_manager = ScoreManager()
        self.save_manager = SaveManager()
        
        self.state = "menu"
        self.states = {"menu": self.menu_state, "game": self.game_state, "game_over": self.game_over_state}
        
        self.current_piece = None
        self.next_pieces = []
        self.hold_piece = None
        self.can_hold = True
        
        self.drop_timer = 0
        self.drop_delay = 1000
        self.soft_drop_delay = 50
        self.lock_delay = 500
        self.lock_timer = 0
        
        self.level = 1
        self.score = 0
        self.lines = 0
        self.combo = 0
        
        self.high_score = self.save_manager.load_high_score()
        self.key_config = self.save_manager.load_key_config()
        
        self.particles = []
        self.shake_duration = 0
        
        self.power_up = None
        self.power_up_timer = 0
        
        self.generate_next_pieces()
        self.new_piece()
    
    def generate_next_pieces(self):
        while len(self.next_pieces) < 3:
            self.next_pieces.extend(self.piece_manager.get_next_bag())
    
    def new_piece(self):
        if not self.next_pieces:
            self.generate_next_pieces()
        self.current_piece = self.next_pieces.pop(0)
        self.current_piece.x, self.current_piece.y = 3, 0
        self.can_hold = True
        self.lock_timer = 0
        
        if not self.grid.is_valid_position(self.current_piece):
            self.state = "game_over"
    
    def hold(self):
        if not self.can_hold:
            return
        if self.hold_piece:
            self.hold_piece, self.current_piece = self.current_piece, self.hold_piece
            self.current_piece.x, self.current_piece.y = 3, 0
        else:
            self.hold_piece = self.current_piece
            self.new_piece()
        self.can_hold = False
    
    def move(self, dx, dy):
        self.current_piece.x += dx
        self.current_piece.y += dy
        if not self.grid.is_valid_position(self.current_piece):
            self.current_piece.x -= dx
            self.current_piece.y -= dy
            return False
        return True
    
    def rotate(self):
        old_rotation = self.current_piece.rotation
        self.current_piece.rotate()
        
        for offset in [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]:
            self.current_piece.x += offset[0]
            self.current_piece.y += offset[1]
            if self.grid.is_valid_position(self.current_piece):
                return True
            self.current_piece.x -= offset[0]
            self.current_piece.y -= offset[1]
        
        self.current_piece.rotation = old_rotation
        self.current_piece.shape = self.current_piece.shapes[old_rotation]
        return False
    
    def hard_drop(self):
        while self.move(0, 1):
            pass
        self.lock_piece()
    
    def soft_drop(self):
        if self.move(0, 1):
            self.score += 1
    
    def lock_piece(self):
        for y, row in enumerate(self.current_piece.shape):
            for x, cell in enumerate(row):
                if cell:
                    self.grid.cells[self.current_piece.y + y][self.current_piece.x + x] = self.current_piece.color
        
        lines_cleared = self.grid.clear_lines()
        if lines_cleared > 0:
            self.score_manager.calculate_score(lines_cleared, self.combo)
            self.combo += 1
            self.lines += lines_cleared
            self.check_level_up()
            self.create_particles()
            self.shake_duration = 10
        else:
            self.combo = 0
        
        self.new_piece()
    
    def check_level_up(self):
        new_level = self.lines // 10 + 1
        if new_level > self.level:
            self.level = new_level
            self.drop_delay = max(100, 1000 - (self.level - 1) * 100)
    
    def create_particles(self):
        for _ in range(20):
            self.particles.append(Particle(
                random.randint(100, 300),
                random.randint(100, 500),
                random.uniform(-2, 2),
                random.uniform(-5, -2),
                random.randint(10, 20)
            ))
    
    def update_particles(self):
        self.particles = [p for p in self.particles if p.update()]
    
    def update_power_up(self):
        if self.power_up_timer > 0:
            self.power_up_timer -= 1
        elif self.power_up:
            self.power_up = None
    
    def menu_state(self):
        self.renderer.draw_menu(self)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    self.state = "game"
                    self.reset_game()
                elif event.key == pygame.K_ESCAPE:
                    return False
        return True
    
    def game_state(self):
        self.renderer.draw_game(self)
        
        delta_time = self.clock.get_rawtime()
        self.drop_timer += delta_time
        
        keys = pygame.key.get_pressed()
        if keys[self.key_config["left"]]:
            self.move(-1, 0)
        if keys[self.key_config["right"]]:
            self.move(1, 0)
        if keys[self.key_config["down"]]:
            if self.drop_timer >= self.soft_drop_delay:
                self.soft_drop()
                self.drop_timer = 0
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == self.key_config["rotate"]:
                    self.rotate()
                elif event.key == self.key_config["hard_drop"]:
                    self.hard_drop()
                elif event.key == self.key_config["hold"]:
                    self.hold()
                elif event.key == pygame.K_ESCAPE:
                    self.state = "menu"
        
        if self.drop_timer >= self.drop_delay:
            if not self.move(0, 1):
                self.lock_timer += delta_time
                if self.lock_timer >= self.lock_delay:
                    self.lock_piece()
                    self.lock_timer = 0
            else:
                self.lock_timer = 0
            self.drop_timer = 0
        
        self.update_particles()
        self.update_power_up()
        
        if self.shake_duration > 0:
            self.shake_duration -= 1
        
        return True
    
    def game_over_state(self):
        self.renderer.draw_game_over(self)
        if self.score > self.high_score:
            self.high_score = self.score
            self.save_manager.save_high_score(self.high_score)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    self.reset_game()
                    self.state = "game"
                elif event.key == pygame.K_ESCAPE:
                    self.state = "menu"
        return True
    
    def reset_game(self):
        self.grid.reset()
        self.next_pieces = []
        self.hold_piece = None
        self.can_hold = True
        self.score = 0
        self.lines = 0
        self.level = 1
        self.combo = 0
        self.drop_delay = 1000
        self.generate_next_pieces()
        self.new_piece()
        self.particles = []
        self.power_up = None
        self.power_up_timer = 0
    
    def run(self):
        running = True
        while running:
            running = self.states[self.state]()
            pygame.display.flip()
            self.clock.tick(self.fps)
        pygame.quit()

class Grid:
    def __init__(self):
        self.width = 10
        self.height = 20
        self.cell_size = 30
        self.reset()
    
    def reset(self):
        self.cells = [[0 for _ in range(self.width)] for _ in range(self.height)]
    
    def is_valid_position(self, piece):
        for y, row in enumerate(piece.shape):
            for x, cell in enumerate(row):
                if cell:
                    if x + piece.x < 0 or x + piece.x >= self.width:
                        return False
                    if y + piece.y >= self.height:
                        return False
                    if y + piece.y >= 0 and self.cells[y + piece.y][x + piece.x]:
                        return False
        return True
    
    def clear_lines(self):
        lines_cleared = 0
        new_cells = []
        for row in self.cells:
            if all(cell for cell in row):
                lines_cleared += 1
                new_cells.insert(0, [0 for _ in range(self.width)])
            else:
                new_cells.append(row)
        self.cells = new_cells
        return lines_cleared

class Piece:
    def __init__(self, shape, color):
        self.shape = shape
        self.shapes = self.get_rotations(shape)
        self.color = color
        self.rotation = 0
        self.x = 0
        self.y = 0
    
    def get_rotations(self, shape):
        rotations = [shape]
        for _ in range(3):
            new_shape = list(zip(*reversed(shape)))
            rotations.append([list(row) for row in new_shape])
            shape = new_shape
        return rotations
    
    def rotate(self):
        self.rotation = (self.rotation + 1) % 4
        self.shape = self.shapes[self.rotation]

class PieceManager:
    def __init__(self):
        self.pieces = [
            ([[1, 1, 1, 1]], (0, 255, 255)),  # I
            ([[1, 1], [1, 1]], (255, 255, 0)),  # O
            ([[0, 1, 1], [1, 1, 0]], (128, 0, 128)),  # S
            ([[1, 1, 0], [0, 1, 1]], (0, 255, 0)),  # Z
            ([[1, 1, 1], [0, 1, 0]], (255, 165, 0)),  # T
            ([[1, 1, 1], [1, 0, 0]], (0, 0, 255)),  # J
            ([[1, 1, 1], [0, 0, 1]], (255, 0, 0))   # L
        ]
    
    def get_next_bag(self):
        bag = [Piece(shape, color) for shape, color in self.pieces]
        random.shuffle(bag)
        return bag

class InputHandler:
    def __init__(self):
        self.keys = {
            "left": pygame.K_LEFT,
            "right": pygame.K_RIGHT,
            "down": pygame.K_DOWN,
            "rotate": pygame.K_UP,
            "hard_drop": pygame.K_SPACE,
            "hold": pygame.K_c
        }

class Renderer:
    def __init__(self):
        self.colors = {
            0: (50, 50, 50),
            (0, 255, 255): (0, 200, 200),
            (255, 255, 0): (200, 200, 0),
            (128, 0, 128): (100, 0, 100),
            (0, 255, 0): (0, 200, 0),
            (255, 165, 0): (200, 130, 0),
            (0, 0, 255): (0, 0, 200),
            (255, 0, 0): (200, 0, 0)
        }
        self.font = pygame.font.Font(None, 36)
    
    def draw_menu(self, game):
        game.screen.fill((30, 30, 30))
        title = self.font.render("Advanced Tetris", True, (255, 255, 255))
        start = self.font.render("Press SPACE to start", True, (200, 200, 200))
        high_score = self.font.render(f"High Score: {game.high_score}", True, (200, 200, 200))
        
        game.screen.blit(title, (game.width // 2 - title.get_width() // 2, 200))
        game.screen.blit(start, (game.width // 2 - start.get_width() // 2, 300))
        game.screen.blit(high_score, (game.width // 2 - high_score.get_width() // 2, 350))
    
    def draw_game(self, game):
        game.screen.fill((30, 30, 30))
        
        if game.shake_duration > 0:
            offset_x = random.randint(-3, 3)
            offset_y = random.randint(-3, 3)
        else:
            offset_x, offset_y = 0, 0
        
        self.draw_grid(game, offset_x, offset_y)
        self.draw_piece(game.current_piece, offset_x, offset_y)
        self.draw_ghost_piece(game, offset_x, offset_y)
        self.draw_next_pieces(game)
        self.draw_hold_piece(game)
        self.draw_ui(game)
        self.draw_particles(game)
    
    def draw_grid(self, game, offset_x, offset_y):
        for y in range(game.grid.height):
            for x in range(game.grid.width):
                color = self.colors[game.grid.cells[y][x]]
                pygame.draw.rect(
                    game.screen,
                    color,
                    (100 + x * game.grid.cell_size + offset_x, 50 + y * game.grid.cell_size + offset_y, game.grid.cell_size - 1, game.grid.cell_size - 1)
                )
    
    def draw_piece(self, piece, offset_x, offset_y):
        color = self.colors[piece.color]
        for y, row in enumerate(piece.shape):
            for x, cell in enumerate(row):
                if cell:
                    pygame.draw.rect(
                        game.screen,
                        color,
                        (100 + (piece.x + x) * game.grid.cell_size + offset_x, 50 + (piece.y + y) * game.grid.cell_size + offset_y, game.grid.cell_size - 1, game.grid.cell_size - 1)
                    )
    
    def draw_ghost_piece(self, game, offset_x, offset_y):
        ghost = Piece(game.current_piece.shape, game.current_piece.color)
        ghost.x, ghost.y = game.current_piece.x, game.current_piece.y
        while game.grid.is_valid_position(ghost):
            ghost.y += 1
        ghost.y -= 1
        
        color = self.colors[ghost.color]
        for y, row in enumerate(ghost.shape):
            for x, cell in enumerate(row):
                if cell:
                    pygame.draw.rect(
                        game.screen,
                        (color[0] // 2, color[1] // 2, color[2] // 2),
                        (100 + (ghost.x + x) * game.grid.cell_size + offset_x, 50 + (ghost.y + y) * game.grid.cell_size + offset_y, game.grid.cell_size - 1, game.grid.cell_size - 1)
                    )
    
    def draw_next_pieces(self, game):
        next_text = self.font.render("Next", True, (200, 200, 200))
        game.screen.blit(next_text, (400, 50))
        
        for i, piece in enumerate(game.next_pieces[:3]):
            for y, row in enumerate(piece.shape):
                for x, cell in enumerate(row):
                    if cell:
                        color = self.colors[piece.color]
                        pygame.draw.rect(
                            game.screen,
                            color,
                            (400 + x * 20, 100 + i * 100 + y * 20, 19, 19)
                        )
    
    def draw_hold_piece(self, game):
        hold_text = self.font.render("Hold", True, (200, 200, 200))
        game.screen.blit(hold_text, (400, 400))
        
        if game.hold_piece:
            for y, row in enumerate(game.hold_piece.shape):
                for x, cell in enumerate(row):
                    if cell:
                        color = self.colors[game.hold_piece.color]
                        pygame.draw.rect(
                            game.screen,
                            color,
                            (400 + x * 20, 450 + y * 20, 19, 19)
                        )
    
    def draw_ui(self, game):
        score_text = self.font.render(f"Score: {game.score}", True, (200, 200, 200))
        level_text = self.font.render(f"Level: {game.level}", True, (200, 200, 200))
        lines_text = self.font.render(f"Lines: {game.lines}", True, (200, 200, 200))
        combo_text = self.font.render(f"Combo: {game.combo}", True, (200, 200, 200))
        
        game.screen.blit(score_text, (400, 200))
        game.screen.blit(level_text, (400, 230))
        game.screen.blit(lines_text, (400, 260))
        game.screen.blit(combo_text, (400, 290))
    
    def draw_particles(self, game):
        for particle in game.particles:
            pygame.draw.circle(game.screen, (255, 255, 255), (int(particle.x), int(particle.y)), particle.size)
    
    def draw_game_over(self, game):
        self.draw_game(game)
        overlay = pygame.Surface((game.width, game.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        game.screen.blit(overlay, (0, 0))
        
        game_over_text = self.font.render("Game Over", True, (255, 255, 255))
        score_text = self.font.render(f"Score: {game.score}", True, (200, 200, 200))
        high_score_text = self.font.render(f"High Score: {game.high_score}", True, (200, 200, 200))
        restart_text = self.font.render("Press SPACE to restart", True, (200, 200, 200))
        menu_text = self.font.render("Press ESC to menu", True, (200, 200, 200))
        
        game.screen.blit(game_over_text, (game.width // 2 - game_over_text.get_width() // 2, 200))
        game.screen.blit(score_text, (game.width // 2 - score_text.get_width() // 2, 250))
        game.screen.blit(high_score_text, (game.width // 2 - high_score_text.get_width() // 2, 280))
        game.screen.blit(restart_text, (game.width // 2 - restart_text.get_width() // 2, 330))
        game.screen.blit(menu_text, (game.width // 2 - menu_text.get_width() // 2, 360))

class SoundManager:
    def __init__(self):
        pass

class ScoreManager:
    def __init__(self):
        self.base_scores = {
            1: 100,
            2: 300,
            3: 500,
            4: 800
        }
    
    def calculate_score(self, lines_cleared, combo):
        score = self.base_scores[lines_cleared] * game.level
        if combo > 1:
            score *= combo
        game.score += score

class SaveManager:
    def __init__(self):
        self.save_file = "tetris_save.json"
    
    def load_high_score(self):
        if os.path.exists(self.save_file):
            try:
                with open(self.save_file, "r") as f:
                    data = json.load(f)
                    return data.get("high_score", 0)
            except:
                return 0
        return 0
    
    def save_high_score(self, high_score):
        data = {"high_score": high_score}
        with open(self.save_file, "w") as f:
            json.dump(data, f)
    
    def load_key_config(self):
        return {
            "left": pygame.K_LEFT,
            "right": pygame.K_RIGHT,
            "down": pygame.K_DOWN,
            "rotate": pygame.K_UP,
            "hard_drop": pygame.K_SPACE,
            "hold": pygame.K_c
        }

class Particle:
    def __init__(self, x, y, vx, vy, size):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.size = size
        self.life = 60
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.2
        self.size -= 0.2
        self.life -= 1
        return self.life > 0 and self.size > 0

if __name__ == "__main__":
    game = Game()
    game.run()