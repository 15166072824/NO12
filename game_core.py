import random

class GameCore:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(GameCore, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance
    
    def _initialize(self):
        self.board_width = 10
        self.board_height = 20
        self.board = [[0 for _ in range(self.board_width)] for _ in range(self.board_height)]
        self.current_piece = None
        self.current_position = (0, 0)
        self.score = 0
        self.game_over = False
        self.shapes = [
            [[1, 1, 1, 1]],  # I形
            [[1, 1], [1, 1]],  # O形
            [[0, 1, 0], [1, 1, 1]],  # T形
            [[1, 1, 0], [0, 1, 1]],  # S形
            [[0, 1, 1], [1, 1, 0]],  # Z形
            [[1, 1, 1], [1, 0, 0]],  # L形
            [[1, 1, 1], [0, 0, 1]]   # J形
        ]
        self.colors = [
            (255, 0, 0),    # 红色
            (0, 255, 0),    # 绿色
            (0, 0, 255),    # 蓝色
            (255, 255, 0),  # 黄色
            (255, 0, 255),  # 洋红色
            (0, 255, 255),  # 青色
            (128, 0, 128)   # 紫色
        ]
        self.next_piece = self._generate_piece()
        self._spawn_piece()
    
    def _generate_piece(self):
        shape_index = random.randint(0, len(self.shapes) - 1)
        shape = self.shapes[shape_index]
        color = self.colors[shape_index]
        return (shape, color)
    
    def _spawn_piece(self):
        self.current_piece = self.next_piece
        self.next_piece = self._generate_piece()
        self.current_position = (0, self.board_width // 2 - len(self.current_piece[0][0]) // 2)
        
        if self._check_collision(self.current_piece[0], self.current_position):
            self.game_over = True
    
    def _check_collision(self, shape, position):
        x, y = position
        for i, row in enumerate(shape):
            for j, cell in enumerate(row):
                if cell:
                    if (x + i >= self.board_height or 
                        y + j < 0 or 
                        y + j >= self.board_width or 
                        self.board[x + i][y + j] != 0):
                        return True
        return False
    
    def move_left(self):
        if not self.game_over:
            new_position = (self.current_position[0], self.current_position[1] - 1)
            if not self._check_collision(self.current_piece[0], new_position):
                self.current_position = new_position
    
    def move_right(self):
        if not self.game_over:
            new_position = (self.current_position[0], self.current_position[1] + 1)
            if not self._check_collision(self.current_piece[0], new_position):
                self.current_position = new_position
    
    def move_down(self):
        if not self.game_over:
            new_position = (self.current_position[0] + 1, self.current_position[1])
            if not self._check_collision(self.current_piece[0], new_position):
                self.current_position = new_position
                return False
            else:
                self._lock_piece()
                self._check_lines()
                self._spawn_piece()
                return True
        return False
    
    def hard_drop(self):
        if not self.game_over:
            while not self.move_down():
                pass
    
    def rotate(self):
        if not self.game_over:
            shape, color = self.current_piece
            rotated_shape = list(zip(*reversed(shape)))
            rotated_shape = [list(row) for row in rotated_shape]
            
            if not self._check_collision(rotated_shape, self.current_position):
                self.current_piece = (rotated_shape, color)
    
    def _lock_piece(self):
        shape, color = self.current_piece
        x, y = self.current_position
        for i, row in enumerate(shape):
            for j, cell in enumerate(row):
                if cell:
                    self.board[x + i][y + j] = color
    
    def _check_lines(self):
        lines_cleared = 0
        new_board = []
        
        for row in self.board:
            if 0 in row:
                new_board.append(row)
            else:
                lines_cleared += 1
        
        while len(new_board) < self.board_height:
            new_board.insert(0, [0 for _ in range(self.board_width)])
        
        self.board = new_board
        
        if lines_cleared > 0:
            self.score += lines_cleared * 100
    
    def get_board(self):
        return self.board
    
    def get_current_piece(self):
        return self.current_piece
    
    def get_current_position(self):
        return self.current_position
    
    def get_next_piece(self):
        return self.next_piece
    
    def get_score(self):
        return self.score
    
    def is_game_over(self):
        return self.game_over
    
    def reset(self):
        self.board = [[0 for _ in range(self.board_width)] for _ in range(self.board_height)]
        self.current_piece = None
        self.current_position = (0, 0)
        self.score = 0
        self.game_over = False
        self.next_piece = self._generate_piece()
        self._spawn_piece()