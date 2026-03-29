import random

class Paddle:
    def __init__(self, screen_width, screen_height):
        self.width = 100
        self.height = 15
        self.x = (screen_width - self.width) // 2
        self.y = screen_height - 50
        self.speed = 8
        self.screen_width = screen_width

    def move_left(self):
        if self.x > 0:
            self.x -= self.speed

    def move_right(self):
        if self.x < self.screen_width - self.width:
            self.x += self.speed

    def get_rect(self):
        return (self.x, self.y, self.width, self.height)


class Ball:
    def __init__(self, screen_width, screen_height):
        self.radius = 8
        self.x = screen_width // 2
        self.y = screen_height // 2
        self.dx = random.choice([-4, 4])
        self.dy = -5
        self.screen_width = screen_width
        self.screen_height = screen_height

    def move(self):
        self.x += self.dx
        self.y += self.dy

        # 墙壁碰撞
        if self.x - self.radius <= 0 or self.x + self.radius >= self.screen_width:
            self.dx = -self.dx
        if self.y - self.radius <= 0:
            self.dy = -self.dy

    def check_paddle_collision(self, paddle):
        paddle_rect = paddle.get_rect()
        ball_rect = (self.x - self.radius, self.y - self.radius, 
                     self.radius * 2, self.radius * 2)
        
        if self.rect_collision(ball_rect, paddle_rect) and self.dy > 0:
            # 根据碰撞位置改变x方向
            relative_pos = (self.x - paddle.x) / paddle.width
            self.dx = (relative_pos - 0.5) * 10
            self.dy = -abs(self.dy)
            return True
        return False

    def check_brick_collision(self, brick):
        ball_rect = (self.x - self.radius, self.y - self.radius,
                     self.radius * 2, self.radius * 2)
        brick_rect = brick.get_rect()
        return self.rect_collision(ball_rect, brick_rect)

    @staticmethod
    def rect_collision(r1, r2):
        x1, y1, w1, h1 = r1
        x2, y2, w2, h2 = r2
        return x1 < x2 + w2 and x1 + w1 > x2 and y1 < y2 + h2 and y1 + h1 > y2

    def check_floor_collision(self):
        return self.y - self.radius > self.screen_height


class Brick:
    def __init__(self, x, y, color):
        self.width = 60
        self.height = 20
        self.x = x
        self.y = y
        self.color = color
        self.alive = True

    def get_rect(self):
        return (self.x, self.y, self.width, self.height)


class GameState:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.paddle = Paddle(screen_width, screen_height)
        self.ball = Ball(screen_width, screen_height)
        self.bricks = self.create_bricks()
        self.score = 0
        self.game_over = False
        self.win = False

    def create_bricks(self):
        bricks = []
        colors = [(255, 0, 0), (255, 165, 0), (255, 255, 0), 
                  (0, 255, 0), (0, 0, 255)]
        
        rows = 5
        cols = 8
        spacing = 5
        start_x = (self.screen_width - cols * (60 + spacing) + spacing) // 2
        start_y = 50

        for row in range(rows):
            for col in range(cols):
                x = start_x + col * (60 + spacing)
                y = start_y + row * (20 + spacing)
                bricks.append(Brick(x, y, colors[row]))
        return bricks

    def update(self):
        if self.game_over or self.win:
            return

        self.ball.move()
        self.ball.check_paddle_collision(self.paddle)

        # 砖块碰撞检测
        for brick in self.bricks:
            if brick.alive and self.ball.check_brick_collision(brick):
                brick.alive = False
                self.ball.dy = -self.ball.dy
                self.score += 10

        # 胜负判定
        if self.ball.check_floor_collision():
            self.game_over = True

        # 检查是否所有砖块都被打碎
        all_bricks_broken = all(not brick.alive for brick in self.bricks)
        if all_bricks_broken:
            self.win = True

    def reset(self):
        self.__init__(self.screen_width, self.screen_height)
