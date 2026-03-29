import pygame
import random

# 定义颜色
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)

# 7种俄罗斯方块形状
SHAPES = [
    [[1, 1, 1, 1]],  # I
    [[1, 1], [1, 1]],  # O
    [[0, 1, 0], [1, 1, 1]],  # T
    [[0, 1, 1], [1, 1, 0]],  # S
    [[1, 1, 0], [0, 1, 1]],  # Z
    [[1, 0, 0], [1, 1, 1]],  # L
    [[0, 0, 1], [1, 1, 1]]   # J
]

# 对应形状的颜色
COLORS = [
    (0, 255, 255),   # 青色
    (255, 255, 0),   # 黄色
    (128, 0, 128),   # 紫色
    (0, 255, 0),     # 绿色
    (255, 0, 0),     # 红色
    (255, 165, 0),   # 橙色
    (0, 0, 255)      # 蓝色
]

class TetrisGame:
    """俄罗斯方块游戏主类 - 使用单例模式"""
    _instance = None
    _initialized = False

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, width=10, height=20, block_size=30):
        if self._initialized:
            return
        
        # 游戏配置
        self.grid_width = width
        self.grid_height = height
        self.block_size = block_size
        
        # 初始化pygame
        pygame.init()
        self.screen_width = width * block_size + 150
        self.screen_height = height * block_size
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height))
        pygame.display.set_caption("俄罗斯方块")
        
        # 游戏状态
        self.grid = [[0 for _ in range(width)] for _ in range(height)]
        self.score = 0
        self.game_over = False
        self.paused = False
        
        # 当前方块
        self.current_shape = None
        self.current_color = None
        self.current_x = 0
        self.current_y = 0
        
        # 游戏时钟
        self.clock = pygame.time.Clock()
        self.fall_time = 0
        self.fall_speed = 1000  # 毫秒
        
        self._initialized = True

    def _spawn_new_block(self):
        """生成新方块"""
        index = random.randint(0, len(SHAPES) - 1)
        self.current_shape = [row[:] for row in SHAPES[index]]
        self.current_color = COLORS[index]
        self.current_x = self.grid_width // 2 - len(self.current_shape[0]) // 2
        self.current_y = 0
        
        # 检查是否游戏结束
        if self._check_collision(self.current_x, self.current_y):
            self.game_over = True

    def _check_collision(self, x, y):
        """检查方块是否与边界或已有方块碰撞"""
        for row_idx, row in enumerate(self.current_shape):
            for col_idx, cell in enumerate(row):
                if cell:
                    new_x = x + col_idx
                    new_y = y + row_idx
                    if (new_x < 0 or new_x >= self.grid_width or
                        new_y >= self.grid_height or
                        (new_y >= 0 and self.grid[new_y][new_x])):
                        return True
        return False

    def _lock_block(self):
        """将方块锁定到游戏网格中"""
        for row_idx, row in enumerate(self.current_shape):
            for col_idx, cell in enumerate(row):
                if cell:
                    self.grid[row_idx + self.current_y][col_idx + self.current_x] = self.current_color
        
        # 清除完整的行
        self._clear_lines()
        
        # 生成新方块
        self._spawn_new_block()

    def _clear_lines(self):
        """清除完整的行并更新分数"""
        new_grid = []
        lines_cleared = 0
        
        for row in self.grid:
            if all(cell for cell in row):
                lines_cleared += 1
            else:
                new_grid.append(row)
        
        # 在顶部添加空行
        while len(new_grid) < self.grid_height:
            new_grid.insert(0, [0 for _ in range(self.grid_width)])
        
        self.grid = new_grid
        
        # 根据消除的行数更新分数
        if lines_cleared == 1:
            self.score += 100
        elif lines_cleared == 2:
            self.score += 300
        elif lines_cleared == 3:
            self.score += 500
        elif lines_cleared == 4:
            self.score += 800

    def move_left(self):
        """左移方块"""
        if not self._check_collision(self.current_x - 1, self.current_y):
            self.current_x -= 1

    def move_right(self):
        """右移方块"""
        if not self._check_collision(self.current_x + 1, self.current_y):
            self.current_x += 1

    def move_down(self):
        """加速下落"""
        if not self._check_collision(self.current_x, self.current_y + 1):
            self.current_y += 1
            self.score += 10

    def rotate(self):
        """旋转方块"""
        # 顺时针旋转
        rotated = list(zip(*self.current_shape[::-1]))
        rotated = [list(row) for row in rotated]
        
        old_shape = self.current_shape
        self.current_shape = rotated
        if self._check_collision(self.current_x, self.current_y):
            self.current_shape = old_shape

    def _draw_block(self, x, y, color):
        """绘制单个方块"""
        pygame.draw.rect(self.screen, color,
                        (x * self.block_size, y * self.block_size,
                         self.block_size - 1, self.block_size - 1))

    def _draw_grid(self):
        """绘制游戏网格"""
        for y in range(self.grid_height):
            for x in range(self.grid_width):
                color = self.grid[y][x]
                if color:
                    self._draw_block(x, y, color)
                # 绘制网格线
                pygame.draw.rect(self.screen, GRAY,
                                (x * self.block_size, y * self.block_size,
                                 self.block_size, self.block_size), 1)

    def _draw_current_block(self):
        """绘制当前下落的方块"""
        if self.current_shape:
            for row_idx, row in enumerate(self.current_shape):
                for col_idx, cell in enumerate(row):
                    if cell:
                        self._draw_block(col_idx + self.current_x,
                                        row_idx + self.current_y,
                                        self.current_color)

    def _draw_score_panel(self):
        """绘制分数面板"""
        font = pygame.font.Font(None, 36)
        score_text = font.render(f"分数: {self.score}", True, WHITE)
        self.screen.blit(score_text, (self.grid_width * self.block_size + 20, 20))
        
        # 绘制控制说明
        font = pygame.font.Font(None, 24)
        controls = [
            "← →: 左右移动",
            "↑: 旋转",
            "↓: 加速下落",
            "P: 暂停",
            "R: 重新开始"
        ]
        
        for i, text in enumerate(controls):
            text_surface = font.render(text, True, WHITE)
            self.screen.blit(text_surface, (self.grid_width * self.block_size + 20, 80 + i * 30))

    def handle_input(self, events):
        """处理键盘输入"""
        for event in events:
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_LEFT:
                    self.move_left()
                elif event.key == pygame.K_RIGHT:
                    self.move_right()
                elif event.key == pygame.K_DOWN:
                    self.move_down()
                elif event.key == pygame.K_UP:
                    self.rotate()
                elif event.key == pygame.K_p:
                    self.paused = not self.paused
                elif event.key == pygame.K_r:
                    self.restart()
        return True

    def update(self):
        """更新游戏状态"""
        if self.game_over or self.paused:
            return
        
        # 自动下落
        current_time = pygame.time.get_ticks()
        if current_time - self.fall_time > self.fall_speed:
            if not self._check_collision(self.current_x, self.current_y + 1):
                self.current_y += 1
            else:
                self._lock_block()
            self.fall_time = current_time

    def render(self):
        """渲染游戏画面"""
        self.screen.fill(BLACK)
        
        self._draw_grid()
        self._draw_current_block()
        self._draw_score_panel()
        
        if self.game_over:
            font = pygame.font.Font(None, 72)
            text = font.render("游戏结束!", True, WHITE)
            self.screen.blit(text, (self.screen_width // 2 - text.get_width() // 2,
                                  self.screen_height // 2 - text.get_height() // 2))
        elif self.paused:
            font = pygame.font.Font(None, 72)
            text = font.render("暂停", True, WHITE)
            self.screen.blit(text, (self.screen_width // 2 - text.get_width() // 2,
                                  self.screen_height // 2 - text.get_height() // 2))
        
        pygame.display.flip()

    def restart(self):
        """重新开始游戏"""
        self.grid = [[0 for _ in range(self.grid_width)] for _ in range(self.grid_height)]
        self.score = 0
        self.game_over = False
        self.paused = False
        self._spawn_new_block()

    def run(self):
        """运行游戏主循环"""
        self._spawn_new_block()
        running = True
        
        while running:
            events = pygame.event.get()
            running = self.handle_input(events)
            
            self.update()
            self.render()
            
            self.clock.tick(60)
        
        pygame.quit()

def main():
    """游戏入口函数"""
    try:
        game = TetrisGame()
        game.run()
    except Exception as e:
        print(f"游戏运行出错: {e}")
        pygame.quit()

if __name__ == "__main__":
    main()