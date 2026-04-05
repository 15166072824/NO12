import pygame
import sys
from game_logic import GameLogic
from game_ui import GameUI

SCREEN_W, SCREEN_H = 400, 650
FPS = 60

class InputHandler:
    def __init__(self):
        self.keys = {
            'left': pygame.K_LEFT, 'right': pygame.K_RIGHT, 'down': pygame.K_DOWN,
            'rotate': pygame.K_UP, 'rotate_ccw': pygame.K_x, 'hard_drop': pygame.K_SPACE,
            'hold': pygame.K_c, 'pause': pygame.K_p, 'start': pygame.K_RETURN, 'quit': pygame.K_q
        }
        self.repeat = {'left': 100, 'right': 100, 'down': 50}
        self.last = {k: 0 for k in self.repeat}
    def get_input(self):
        now = pygame.time.get_ticks()
        kd = pygame.key.get_pressed()
        out = {k: kd[v] for k, v in self.keys.items()}
        for k in self.repeat:
            if out[k]:
                if now - self.last[k] >= self.repeat[k]:
                    out[k] = True
                    self.last[k] = now
                else:
                    out[k] = False
            else:
                self.last[k] = now
        return out

def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption('Tetris')
    clock = pygame.time.Clock()
    game = GameLogic()
    ui = GameUI(screen)
    input_handler = InputHandler()
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        keys = input_handler.get_input()
        now = pygame.time.get_ticks()
        running = game.update(keys, now)
        game.particles.update()
        data = game.get_render_data()
        ui.render(data)
        clock.tick(FPS)
    pygame.quit()
    sys.exit()

if __name__ == '__main__':
    main()
