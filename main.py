import pygame
import sys
from game_logic import GameLogic, Grid, Piece, Score
from game_ui import Renderer, InputHandler, COLORS, SCREEN_WIDTH, SCREEN_HEIGHT

def main():
    pygame.init()
    pygame.mixer.init()
    
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption('Tetris')
    
    game = GameLogic()
    renderer = Renderer(screen)
    input_handler = InputHandler()
    clock = pygame.time.Clock()
    
    game.spawn_piece(COLORS)
    
    last_drop_time = pygame.time.get_ticks()
    
    while True:
        current_time = pygame.time.get_ticks()
        
        input_handler.get_events()
        input_handler.handle_movement(game, current_time)
        
        if game.state == 'playing':
            drop_speed = max(50, 800 - game.score.level * 50)
            
            if current_time - last_drop_time > drop_speed:
                if not game.move_down():
                    if not game.locked:
                        game.lock_time = current_time
                        game.locked = True
                    elif current_time - game.lock_time > game.lock_limit:
                        game.lock_piece()
                last_drop_time = current_time
        
        screen.fill(COLORS['bg'])
        renderer.draw_grid(game.grid)
        
        shadow_y = game.piece.get_shadow_y(game.grid)
        renderer.draw_piece(game.piece, shadow_y)
        renderer.draw_ui(game.score, game.state)
        
        pygame.display.flip()
        clock.tick(60)

if __name__ == '__main__':
    main()
