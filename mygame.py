import pygame
import sys
import random
from typing import List

class pipe_pair:
    def __init__(self, top_rect, bot_rect):
        self.top_rect = top_rect
        self.bot_rect = bot_rect
        self.passed = False
    
    def flew_past(self):
        self.passed = True


# --- Initialize pygame ---
pygame.init()

# --- Game constants ---
WIDTH, HEIGHT = 500,700
FPS = 60
GRAVITY = 0.5
JUMP_STRENGTH = -8
PIPE_SPEED = 3
PIPE_GAP = 150
PIPE_WIDTH = 60
PIPE_FREQ = 1500  # milliseconds between pipes

# --- Colors ---
BLUE = (135, 206, 250)
GREEN = (0, 200, 0)
YELLOW = (255, 255, 0)
WHITE = (255, 255, 255)

# -- Setup ---
screen = pygame.display.set_mode((WIDTH,HEIGHT))
clock = pygame.time.Clock()
pygame.display.set_caption("Flappy Birds or something")

font = pygame.font.SysFont(None, 48)

# --- Bird setup ---
bird_x = 50
bird_y = HEIGHT // 2
bird_radius = 15
bird_velocity = 0

# --- Pipe setup ---
pipe_list: List[pipe_pair] = []
SPAWNPIPE = pygame.USEREVENT
pygame.time.set_timer(SPAWNPIPE, PIPE_FREQ)

# --- Game variables ---
score = 0
game_over = False

def create_pipe_pair():    
    gap_y = random.randint(100, HEIGHT - 100 - PIPE_GAP)
    top_rect = pygame.Rect(WIDTH, 0, PIPE_WIDTH, gap_y)
    bot_rect = pygame.Rect(WIDTH, gap_y + PIPE_GAP, PIPE_WIDTH, HEIGHT - gap_y - PIPE_GAP)
    pipe = pipe_pair(top_rect=top_rect, bot_rect=bot_rect)
    return pipe

def reset_game():
    global bird_y, bird_velocity, pipe_list, score, game_over
    bird_y = HEIGHT // 2
    bird_velocity = 0
    pipe_list = []
    score = 0
    game_over = False

# --- Game loop ---
while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                if game_over:
                    reset_game()
                else:
                    bird_velocity = JUMP_STRENGTH
        if event.type == SPAWNPIPE and not game_over:
            pipe_list.append(create_pipe_pair())

    if not game_over:
        # --- Physics ---
        bird_velocity += GRAVITY
        bird_y += bird_velocity

        # --- Move pipes ---
        for pipes in pipe_list:
            pipes.top_rect.x -= PIPE_SPEED
            pipes.bot_rect.x -= PIPE_SPEED

        # --- Remove off-screen pipes ---
        pipe_list: list[pipe_pair] = [
            pipes for pipes in pipe_list if pipes.top_rect.x + PIPE_WIDTH > 0
        ]

        # --- Collision detection ---
        bird_rect = pygame.Rect(bird_x - bird_radius, bird_y - bird_radius, bird_radius * 2, bird_radius * 2)
        for pipe in pipe_list:
            if bird_rect.colliderect(pipe.top_rect) or bird_rect.colliderect(pipe.bot_rect):
                game_over = True
                break
        
        if bird_y > HEIGHT - bird_radius or bird_y < bird_radius:
            game_over = True
            break

        # --- Score logic ---
        for pipe in pipe_list:
            if pipe.passed == True:
                continue
            if pipe.top_rect.x + PIPE_WIDTH <= bird_x:  # passes a pipe
                score += 1  # two pipes (top & bottom)
                pipe.flew_past()
                
        score = int(score)

    # --- Drawing ---
    screen.fill(BLUE)
    for i, pipe in enumerate(pipe_list):
        pygame.draw.rect(screen, GREEN, pipe.top_rect)
        pygame.draw.rect(screen, GREEN, pipe.bot_rect)

    pygame.draw.circle(screen, YELLOW, (bird_x, int(bird_y)), bird_radius)

    score_text = font.render(str(score), True, WHITE)
    screen.blit(score_text, (WIDTH // 2 - score_text.get_width() // 2, 20))

    if game_over:
        msg = font.render("Game Over", True, WHITE)
        screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, HEIGHT // 2 - 20))
        sub = pygame.font.SysFont(None, 30).render("Press SPACE to restart", True, WHITE)
        screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, HEIGHT // 2 + 25))

    pygame.display.flip()
    clock.tick(FPS)
