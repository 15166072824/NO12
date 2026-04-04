import pygame
from game_core import GameCore

class GameUI:
    def __init__(self):
        pygame.init()
        self.cell_size = 30
        self.board_width = 10
        self.board_height = 20
        self.screen_width = self.board_width * self.cell_size + 200
        self.screen_height = self.board_height * self.cell_size
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height))
        pygame.display.set_caption("俄罗斯方块")
        self.font = pygame.font.Font(None, 36)
        self.game_core = GameCore()
        self.clock = pygame.time.Clock()
        self.drop_speed = 500  # 毫秒
        self.last_drop_time = 0
    
    def draw_board(self):
        board = self.game_core.get_board()
        for i in range(self.board_height):
            for j in range(self.board_width):
                color = board[i][j]
                if color != 0:
                    pygame.draw.rect(
                        self.screen,
                        color,
                        (j * self.cell_size, i * self.cell_size, self.cell_size - 1, self.cell_size - 1)
                    )
        
        # 绘制网格
        for i in range(self.board_height + 1):
            pygame.draw.line(
                self.screen,
                (100, 100, 100),
                (0, i * self.cell_size),
                (self.board_width * self.cell_size, i * self.cell_size)
            )
        for j in range(self.board_width + 1):
            pygame.draw.line(
                self.screen,
                (100, 100, 100),
                (j * self.cell_size, 0),
                (j * self.cell_size, self.board_height * self.cell_size)
            )
    
    def draw_current_piece(self):
        piece, color = self.game_core.get_current_piece()
        x, y = self.game_core.get_current_position()
        for i, row in enumerate(piece):
            for j, cell in enumerate(row):
                if cell:
                    pygame.draw.rect(
                        self.screen,
                        color,
                        ((y + j) * self.cell_size, (x + i) * self.cell_size, self.cell_size - 1, self.cell_size - 1)
                    )
    
    def draw_next_piece(self):
        next_piece, color = self.game_core.get_next_piece()
        x_offset = self.board_width * self.cell_size + 20
        y_offset = 50
        
        text = self.font.render("下一个", True, (255, 255, 255))
        self.screen.blit(text, (x_offset, y_offset - 30))
        
        for i, row in enumerate(next_piece):
            for j, cell in enumerate(row):
                if cell:
                    pygame.draw.rect(
                        self.screen,
                        color,
                        (x_offset + j * self.cell_size, y_offset + i * self.cell_size, self.cell_size - 1, self.cell_size - 1)
                    )
    
    def draw_score(self):
        score = self.game_core.get_score()
        x_offset = self.board_width * self.cell_size + 20
        y_offset = 150
        
        text = self.font.render(f"分数: {score}", True, (255, 255, 255))
        self.screen.blit(text, (x_offset, y_offset))
    
    def draw_game_over(self):
        if self.game_core.is_game_over():
            text = self.font.render("游戏结束", True, (255, 0, 0))
            text_rect = text.get_rect(center=(self.screen_width // 2, self.screen_height // 2))
            self.screen.blit(text, text_rect)
            
            restart_text = self.font.render("按R重新开始", True, (255, 255, 255))
            restart_rect = restart_text.get_rect(center=(self.screen_width // 2, self.screen_height // 2 + 40))
            self.screen.blit(restart_text, restart_rect)
    
    def update(self):
        current_time = pygame.time.get_ticks()
        if current_time - self.last_drop_time > self.drop_speed:
            self.game_core.move_down()
            self.last_drop_time = current_time
    
    def render(self):
        self.screen.fill((0, 0, 0))
        self.draw_board()
        self.draw_current_piece()
        self.draw_next_piece()
        self.draw_score()
        self.draw_game_over()
        pygame.display.flip()
    
    def handle_events(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_LEFT:
                self.game_core.move_left()
            elif event.key == pygame.K_RIGHT:
                self.game_core.move_right()
            elif event.key == pygame.K_DOWN:
                self.game_core.move_down()
            elif event.key == pygame.K_UP:
                self.game_core.rotate()
            elif event.key == pygame.K_SPACE:
                self.game_core.hard_drop()
            elif event.key == pygame.K_r:
                if self.game_core.is_game_over():
                    self.game_core.reset()
    
    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                self.handle_events(event)
            
            if not self.game_core.is_game_over():
                self.update()
            
            self.render()
            self.clock.tick(60)
        
        pygame.quit()