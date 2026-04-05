import pygame
from game_logic import COLORS

CELL = 25
COLS, ROWS = 10, 20

class GameUI:
    def __init__(self, screen):
        self.screen = screen
        self.fonts = {
            'large': pygame.font.Font(None, 50),
            'medium': pygame.font.Font(None, 25),
            'small': pygame.font.Font(None, 20),
            'tiny': pygame.font.Font(None, 15)
        }
    def draw_text(self, text, size, color, x, y):
        font = self.fonts.get(size, self.fonts['small'])
        render = font.render(text, True, color)
        self.screen.blit(render, (x - render.get_width()//2, y - render.get_height()//2))
    def draw_shadow(self, shadow, offset_x, offset_y):
        if not shadow: return
        for r, c in shadow.cells():
            x = offset_x + c * CELL
            y = offset_y + r * CELL
            color = COLORS[shadow.typ]
            s = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
            pygame.draw.rect(s, (*color[:3], 35), (0, 0, CELL, CELL))
            pygame.draw.rect(s, (*color[:3], 70), (3, 3, CELL-6, CELL-6), 3)
            pygame.draw.rect(s, (*color[:3], 50), (5, 5, CELL-10, CELL-10))
            self.screen.blit(s, (x, y))
    def draw_piece(self, piece, offset_x, offset_y):
        if not piece: return
        for r, c in piece.cells():
            x = offset_x + c * CELL
            y = offset_y + r * CELL
            pygame.draw.rect(self.screen, piece.color, (x+1, y+1, CELL-2, CELL-2))
            pygame.draw.rect(self.screen, (255, 255, 255), (x+1, y+1, CELL-2, 2))
            pygame.draw.rect(self.screen, (0, 0, 0), (x+CELL-3, y+1, 2, CELL-2))
    def draw_grid(self, grid, offset_x, offset_y):
        for r in range(ROWS):
            for c in range(COLS):
                x = offset_x + c * CELL
                y = offset_y + r * CELL
                pygame.draw.rect(self.screen, COLORS['grid'], (x, y, CELL, CELL), 1)
                if grid[r][c]:
                    pygame.draw.rect(self.screen, grid[r][c], (x+1, y+1, CELL-2, CELL-2))
    def draw_preview(self, piece, x, y, label):
        if not piece: return
        w = len(piece.shape[0]) * CELL
        h = len(piece.shape) * CELL
        for r, c in piece.cells():
            px = x + c * CELL + (50 - w) // 2
            py = y + r * CELL + (60 - h) // 2
            pygame.draw.rect(self.screen, piece.color, (px+1, py+1, CELL-2, CELL-2))
        self.draw_text(label, 'tiny', (200, 200, 200), x + 25, y - 20)
    def draw_particles(self, particles):
        for p in particles:
            pygame.draw.rect(self.screen, p['c'], (p['x']-p['s']//2, p['y']-p['s']//2, p['s'], p['s']))
    def draw_menu(self):
        self.draw_text('TETRIS', 'large', (255, 255, 0), 200, 200)
        self.draw_text('Enter - Start', 'small', COLORS['text'], 200, 300)
        self.draw_text('Q - Quit', 'small', COLORS['text'], 200, 330)
    def draw_gameover(self, score, high):
        self.draw_text('GAME OVER', 'large', (255, 0, 0), 200, 250)
        self.draw_text(f'Score: {score}', 'medium', COLORS['text'], 200, 320)
        self.draw_text(f'High: {high}', 'medium', (255, 215, 0), 200, 360)
        self.draw_text('Enter - Menu', 'small', COLORS['text'], 200, 450)
    def draw_paused(self):
        self.draw_text('PAUSED', 'large', (0, 255, 0), 200, 250)
        self.draw_text('P - Resume', 'small', COLORS['text'], 200, 320)
    def draw_playing(self, data):
        offset_x, offset_y = 100, 50
        self.draw_shadow(data['shadow'], offset_x, offset_y)
        self.draw_piece(data['cur'], offset_x, offset_y)
        self.draw_grid(data['grid'], offset_x, offset_y)
        self.draw_preview(data['next_p'], 280, 50, 'NEXT')
        if data['hold_p']:
            from game_logic import Piece
            self.draw_preview(Piece(data['hold_p']), 280, 150, 'HOLD')
        self.draw_text(f'Score: {data["scorer"].score}', 'small', COLORS['text'], 280, 250)
        self.draw_text(f'Level: {data["scorer"].level}', 'small', COLORS['text'], 280, 280)
        self.draw_text(f'Lines: {data["scorer"].lines}', 'small', COLORS['text'], 280, 310)
        if data['scorer'].combo > 0:
            self.draw_text(f'Combo x{data["scorer"].combo}', 'small', (255, 100, 100), 280, 340)
        if data['powerup']:
            self.draw_text(f'Power: {data["powerup"]}', 'tiny', (0, 255, 0), 280, 370)
    def render(self, data):
        self.screen.fill(COLORS['bg'])
        if data['state'] == 'menu':
            self.draw_menu()
        elif data['state'] == 'gameover':
            self.draw_gameover(data['scorer'].score, data['scorer'].high)
        elif data['state'] == 'paused':
            self.draw_paused()
        elif data['state'] == 'playing':
            self.draw_playing(data)
        self.draw_particles(data['particles'])
        pygame.display.flip()
