import pygame
import sys
from game_logic import GameState

# 初始化pygame
pygame.init()

# 游戏常量
SCREEN_WIDTH = 600
SCREEN_HEIGHT = 500
FPS = 60

# 颜色定义
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (150, 150, 150)

class GameUI:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("打砖块游戏")
        self.clock = pygame.time.Clock()
        self.game = GameState(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.font = pygame.font.Font(None, 36)
        self.running = True

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    self.game.reset()

        # 键盘控制
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.game.paddle.move_left()
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.game.paddle.move_right()

    def draw_elements(self):
        # 填充背景
        self.screen.fill(BLACK)

        # 绘制挡板
        paddle_rect = self.game.paddle.get_rect()
        pygame.draw.rect(self.screen, WHITE, paddle_rect)

        # 绘制球
        pygame.draw.circle(self.screen, WHITE, 
                          (int(self.game.ball.x), int(self.game.ball.y)),
                          self.game.ball.radius)

        # 绘制砖块
        for brick in self.game.bricks:
            if brick.alive:
                brick_rect = brick.get_rect()
                pygame.draw.rect(self.screen, brick.color, brick_rect)
                # 砖块边框
                pygame.draw.rect(self.screen, GRAY, brick_rect, 2)

        # 绘制分数
        score_text = self.font.render(f"分数: {self.game.score}", True, WHITE)
        self.screen.blit(score_text, (10, 10))

        # 游戏结束/胜利画面
        if self.game.game_over:
            self.draw_end_screen("游戏结束!", "按 R 键重新开始")
        elif self.game.win:
            self.draw_end_screen("恭喜获胜!", "按 R 键重新开始")

    def draw_end_screen(self, message1, message2):
        # 创建半透明遮罩
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(150)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))

        # 绘制文本
        text1 = self.font.render(message1, True, WHITE)
        text2 = self.font.render(message2, True, WHITE)
        
        text1_rect = text1.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 30))
        text2_rect = text2.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 30))
        
        self.screen.blit(text1, text1_rect)
        self.screen.blit(text2, text2_rect)

    def run(self):
        while self.running:
            self.handle_events()
            self.game.update()
            self.draw_elements()
            
            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = GameUI()
    game.run()
