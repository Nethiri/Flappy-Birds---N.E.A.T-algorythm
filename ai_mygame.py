import pygame
import sys
import random
import neat
import os
from typing import List

# DEBUG STATUS
DEBUG = True

config_path = os.path.join(os.path.dirname(__file__), "neat-config.txt")
config = neat.Config(
    neat.DefaultGenome,
    neat.DefaultReproduction,
    neat.DefaultSpeciesSet,
    neat.DefaultStagnation,
    config_path
)

class pipe_pair:
    def __init__(self, top_rect:pygame.Rect, bot_rect:pygame.Rect):
        self.top_rect = top_rect
        self.bot_rect = bot_rect
        self.passed = False
    
    def flew_past(self):
        self.passed = True

# --- info ---
# instead of one player with one bird, I need the game to play even without a bird...
# so I can spawn birds as needed and if they ALL die... I could end the game...
# lets do that
class Bird:
    def __init__(self, x, y, color=(255, 255, 0), genome=None, net=None, genome_id=None):
        self.x = x
        self.y = y
        self.radius = 15
        self.velocity = 0
        self.alive = True
        self.score = 0
        self.color = color      # standart color yellow... :)
        self.genome = genome    # NEAT Gnome
        self.net = net          # NEAT neural network
        self.genome_id = genome_id # NEAT genome id (no clue why I save this... why the heck not)

    def jump(self):
        self.velocity = JUMP_STRENGTH

    def update(self):
        self.velocity += GRAVITY
        self.y += self.velocity

    def get_rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                           self.radius * 2, self.radius * 2)
    
    def get_next_pipe(self):
        #returns the first pipe ahead of the bird
        for pipe in pipe_list:
            if pipe.top_rect.right > self.x:
                return pipe
        return None
    
    def get_inputs(self, pipe):
        if pipe is None:
            return [self.y / HEIGHT, 0, 0, 0]
        
        distance_x = pipe.top_rect.x - self.x
        gap_top = pipe.top_rect.bottom
        gap_bottom = pipe.bot_rect.top

        return [
            self.y / HEIGHT,
            distance_x / WIDTH,
            gap_top / HEIGHT,
            gap_bottom / HEIGHT
        ]


# --- Initialize pygame ---
pygame.init()

# --- Game variables ---
score = 0
game_over = False

# --- Game constants ---
WIDTH, HEIGHT = 500,700
FPS = 60 #gamespeed 240
GRAVITY = 0.5
JUMP_STRENGTH = -8
PIPE_SPEED = 3
PIPE_GAP = 150
PIPE_WIDTH = 60
PIPE_FREQ = 1500  # milliseconds between pipes - 375
SPAWN_BIRDS = 50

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
bird_list: List[Bird] = []

def spawn_birds(count):
    global bird_list
    for _ in range(count):
        newBird = Bird(50, (HEIGHT // 2), (random.randint(0,255), random.randint(0,255), random.randint(0,255)))
        bird_list.append(newBird)
#spawn_birds(SPAWN_BIRDS)

def  spawn_birds_from_genomes(genomes, config):
    global bird_list
    bird_list = []
    for genome_id, genome in genomes:
        net = neat.nn.FeedForwardNetwork.create(genome, config)
        genome.fitness = 0  # initialize fitness
        bird = Bird(
            x=50,
            y=HEIGHT // 2,
            color=(random.randint(0,255), random.randint(0,255), random.randint(0,255)),
            genome=genome,
            net=net,
            genome_id=genome_id
        )
        bird_list.append(bird)


# --- Pipe setup ---
pipe_list: List[pipe_pair] = []
SPAWNPIPE = pygame.USEREVENT
pygame.time.set_timer(SPAWNPIPE, PIPE_FREQ)

def create_pipe_pair():    
    gap_y = random.randint(100, HEIGHT - 100 - PIPE_GAP)
    top_rect = pygame.Rect(WIDTH, 0, PIPE_WIDTH, gap_y)
    bot_rect = pygame.Rect(WIDTH, gap_y + PIPE_GAP, PIPE_WIDTH, HEIGHT - gap_y - PIPE_GAP)
    pipe = pipe_pair(top_rect=top_rect, bot_rect=bot_rect)
    return pipe

def reset_game():
    global bird_list, pipe_list, score, game_over
    #bird_y = HEIGHT // 2
    #bird_velocity = 0
    pipe_list = []
    bird_list = []
    spawn_birds(SPAWN_BIRDS)
    score = 0
    game_over = False

def handle_events():
    global game_over
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                reset_game()
            if event.key == pygame.K_SPACE and DEBUG:
                for bird in bird_list:
                    bird.jump()
        if event.type == SPAWNPIPE and not game_over:
            pipe_list.append(create_pipe_pair())

def update_birds():
    for bird in bird_list:
            bird.update()

def update_birds_neat():
    for bird in bird_list:
        if bird.alive:
            if bird.net is not None:
                pipe = bird.get_next_pipe()
                inputs = bird.get_inputs(pipe=pipe)
                output = bird.net.activate(inputs)[0]
                if output > 0.5:
                    bird.jump()
            bird.update()

def update_pipes():
    global pipe_list
    # --- Move pipes ---
    for pipes in pipe_list:
        pipes.top_rect.x -= PIPE_SPEED
        pipes.bot_rect.x -= PIPE_SPEED

    # --- Remove off-screen pipes ---
    pipe_list = [pipes for pipes in pipe_list if pipes.top_rect.x + PIPE_WIDTH > 0]

def check_collisions():
    for bird in bird_list[:]:
        bird_rect = bird.get_rect()
        for pipe in pipe_list:
            if bird_rect.colliderect(pipe.top_rect) or bird_rect.colliderect(pipe.bot_rect):
                bird_list.remove(bird)
                bird.alive = False
                break
    # Boundary check
    for bird in bird_list[:]:
        if bird.y > HEIGHT - bird.radius or bird.y < bird.radius:
            bird_list.remove(bird)
            bird.alive = False


def update_score():
    global score, game_over
    # --- Score logic ---
    if len(bird_list) == 0:
        game_over = True
        #break

    for pipe in pipe_list:
        if game_over == False:
            if pipe.passed:
                continue
            if pipe.top_rect.x + PIPE_WIDTH <= bird_list[0].x:
                score += 1
                pipe.flew_past()
            
    score = int(score)

def update_score_neat():
    for pipe in pipe_list:
        set_passed = False
        for bird in bird_list:
            if bird.alive and not pipe.passed:
                if pipe.top_rect.x + PIPE_WIDTH <= bird.x:
                    bird.score += 1
                    set_passed = True
        if set_passed:
            pipe.flew_past()
    
    for bird in bird_list:
        if bird.genome is not None:
            bird.genome.fitness = bird.score

def draw_game():
    # draw pipes
    screen.fill(BLUE)
    for pipe in pipe_list:
        pygame.draw.rect(screen, GREEN, pipe.top_rect)
        pygame.draw.rect(screen, GREEN, pipe.bot_rect)

    # draw birds
    for bird in bird_list:
        pygame.draw.circle(screen, bird.color, (bird.x, int(bird.y)), bird.radius)

    # draw score text
    highScore = 0
    for bird in bird_list:
        if bird.score > highScore:
            highScore = bird.score
    score_text = font.render("Highscore: " + str(highScore), True, WHITE)
    screen.blit(score_text, (WIDTH // 2 - score_text.get_width() // 2, 10))

    # draw birds alive text
    birds_alive_text = font.render("Birds alive: " + str(len(bird_list)), True, WHITE)
    screen.blit(birds_alive_text, (WIDTH // 2 -  birds_alive_text.get_width() // 2, 50))

    # draw game over text
    if game_over:
        msg = font.render("Game Over", True, WHITE)
        screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, HEIGHT // 2 - 20))
        sub = pygame.font.SysFont(None, 30).render("Press R to restart", True, WHITE)
        screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, HEIGHT // 2 + 25))

    pygame.display.flip()

def eval_genomes(genomes, config):
    global pipe_list, score, game_over
    pipe_list = []
    score = 0
    game_over = False

    # Spawn birds from genomes
    spawn_birds_from_genomes(genomes, config)

    run = True
    while run and len([b for b in bird_list if b.alive]) > 0:
        # Handle quit events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == SPAWNPIPE:
                pipe_list.append(create_pipe_pair())

        # NEAT bird updates
        update_birds_neat()
        update_pipes()
        check_collisions()
        update_score_neat()

        # Optional drawing
        if DEBUG:
            draw_game()
            clock.tick(FPS)

        # End generation if all birds dead
        if len([b for b in bird_list if b.alive]) == 0:
            run = False


# --- Game loop ---
def classic_game():
    while True:
        handle_events()

        if not game_over:
            # --- Physics ---
            update_birds()
            update_pipes()
            check_collisions()
            # --- Score ----
            update_score()      
        # --- graphics ---
        draw_game()    
        clock.tick(FPS)

if __name__ == "__main__":
    config_path = "neat-config.txt"
    config = neat.Config(
        neat.DefaultGenome,
        neat.DefaultReproduction,
        neat.DefaultSpeciesSet,
        neat.DefaultStagnation,
        config_path
    )


    p = neat.Population(config)
    p.add_reporter(neat.StdOutReporter(True))
    stats = neat.StatisticsReporter()
    p.add_reporter(stats)

    winner = p.run(eval_genomes, 500)