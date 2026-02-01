import pygame
import sys
import hashlib
import random
import array
import math

# ---------------------------
# CONFIG
# ---------------------------
BASE_WIDTH = 480
BASE_HEIGHT = 360  # 4:3 aspect ratio
FPS = 60
BRICK_ROWS = 5
BRICK_COLUMNS = 10
BRICK_WIDTH = BASE_WIDTH // BRICK_COLUMNS
BRICK_HEIGHT = 20
PADDLE_WIDTH = 80
PADDLE_HEIGHT = 12
BALL_RADIUS = 8
SELF_TEST_FLASHES = 60  # flashes for power-on self-test
FALLING_BRICK_CHANCE = 0.02  # chance per frame a brick will fall
BEEP_FREQUENCY = 440  # Hz
BEEP_DURATION = 0.05  # seconds

# ---------------------------
# INIT
# ---------------------------
pygame.init()
pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.mixer.init()

info = pygame.display.Info()
SCREEN_WIDTH, SCREEN_HEIGHT = info.current_w, info.current_h
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN)
pygame.display.set_caption("8-Bit Brickout")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 32)
small_font = pygame.font.SysFont("Arial", 24)

scale_x = SCREEN_WIDTH / BASE_WIDTH
scale_y = SCREEN_HEIGHT / BASE_HEIGHT

# ---------------------------
# COLORS
# ---------------------------
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BRICK_COLORS = [
    (255, 0, 0), (0, 255, 0), (0, 0, 255),
    (255, 255, 0), (255, 0, 255)
]

# ---------------------------
# SOUND GENERATOR
# ---------------------------
def generate_beep(frequency=BEEP_FREQUENCY, duration=BEEP_DURATION, volume=0.2):
    sample_rate = 44100
    n_samples = int(sample_rate * duration)
    buf = array.array('h')
    amplitude = int(32767 * volume)
    for s in range(n_samples):
        t = float(s)/sample_rate
        val = int(amplitude * math.sin(2*math.pi*frequency*t))
        buf.append(val)
    sound = pygame.mixer.Sound(buffer=buf)
    return sound

beep_sound = generate_beep()

# ---------------------------
# GAME OBJECTS
# ---------------------------
class Paddle:
    def __init__(self):
        self.rect = pygame.Rect((BASE_WIDTH-PADDLE_WIDTH)//2, BASE_HEIGHT-40, PADDLE_WIDTH, PADDLE_HEIGHT)
        self.speed = 6
    def move(self, keys):
        if keys[pygame.K_LEFT] and self.rect.left > 0:
            self.rect.x -= self.speed
        if keys[pygame.K_RIGHT] and self.rect.right < BASE_WIDTH:
            self.rect.x += self.speed
    def draw(self, surface):
        pygame.draw.rect(surface, WHITE, self.scaled_rect())
    def scaled_rect(self):
        return pygame.Rect(self.rect.x * scale_x, self.rect.y * scale_y,
                           self.rect.width * scale_x, self.rect.height * scale_y)

class Ball:
    def __init__(self):
        self.x = BASE_WIDTH // 2
        self.y = BASE_HEIGHT // 2
        self.radius = BALL_RADIUS
        self.dx = 4 * random.choice([-1, 1])
        self.dy = -4
    def move(self):
        self.x += self.dx
        self.y += self.dy
        if self.x - self.radius < 0 or self.x + self.radius > BASE_WIDTH:
            self.dx *= -1
        if self.y - self.radius < 0:
            self.dy *= -1
    def draw(self, surface):
        pygame.draw.circle(surface, WHITE, (int(self.x*scale_x), int(self.y*scale_y)), int(self.radius*scale_x))
    def rect(self):
        return pygame.Rect(self.x-self.radius, self.y-self.radius, self.radius*2, self.radius*2)

class Brick:
    def __init__(self, x, y, color, dy=0):
        self.rect = pygame.Rect(x, y, BRICK_WIDTH-2, BRICK_HEIGHT-2)
        self.color = color
        self.dy = dy
    def draw(self, surface):
        pygame.draw.rect(surface, self.color, pygame.Rect(
            self.rect.x*scale_x, self.rect.y*scale_y,
            self.rect.width*scale_x, self.rect.height*scale_y))
    def update(self):
        self.rect.y += self.dy

# ---------------------------
# CREATE BRICKS
# ---------------------------
def create_bricks():
    bricks = []
    for row in range(BRICK_ROWS):
        for col in range(BRICK_COLUMNS):
            bricks.append(Brick(col*BRICK_WIDTH, row*BRICK_HEIGHT, BRICK_COLORS[row % len(BRICK_COLORS)]))
    return bricks

# ---------------------------
# DRAW TEXT CENTERED
# ---------------------------
def draw_text_center(text, y, font_obj, color=WHITE):
    render = font_obj.render(text, True, color)
    screen.blit(render, ((SCREEN_WIDTH - render.get_width()) // 2, y))

# ---------------------------
# SELF TEST
# ---------------------------
def self_test():
    # SHA-256 only in Python mode; in EXE use placeholder
    try:
        if getattr(sys, 'frozen', False):
            checksum = "EXE_MODE"
        else:
            with open(__file__, 'rb') as f:
                code = f.read()
            checksum = hashlib.sha256(code).hexdigest()
        print(f"[SELF TEST] ROM SHA-256: {checksum}")
    except Exception as e:
        print(f"[SELF TEST] Could not read file: {e}")

    for _ in range(SELF_TEST_FLASHES):
        color = (random.randint(50,255), random.randint(50,255), random.randint(50,255))
        screen.fill(color)
        draw_text_center("Running Self-Test...", SCREEN_HEIGHT//2, font)
        pygame.display.flip()
        beep_sound.play()
        pygame.time.wait(50)

# ---------------------------
# START SCREEN
# ---------------------------
def start_screen():
    falling_bricks = []
    screen.fill(BLACK)
    pygame.display.flip()
    waiting = True
    while waiting:
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                waiting = False
        if random.random() < FALLING_BRICK_CHANCE:
            x = random.randint(0, BRICK_COLUMNS-1) * BRICK_WIDTH
            color = random.choice(BRICK_COLORS)
            falling_bricks.append(Brick(x, -BRICK_HEIGHT, color, dy=random.randint(2,4)))
        for brick in falling_bricks[:]:
            brick.update()
            if brick.rect.y > BASE_HEIGHT:
                falling_bricks.remove(brick)
        screen.fill(BLACK)
        draw_text_center("8-Bit Brickout", SCREEN_HEIGHT//3, font)
        draw_text_center("Press SPACE to Start", SCREEN_HEIGHT//2, small_font)
        for brick in falling_bricks:
            brick.draw(screen)
        pygame.display.flip()

# ---------------------------
# GAME OVER SOUND
# ---------------------------
def game_over_sound():
    freqs = [330, 260, 220, 180]
    duration = 0.08
    for f in freqs:
        sound = generate_beep(frequency=f, duration=duration)
        sound.play()
        pygame.time.wait(int(duration*1000))

# ---------------------------
# WIN SOUND
# ---------------------------
def win_sound():
    freqs = [220, 260, 300, 360, 440]
    duration = 0.08
    for f in freqs:
        sound = generate_beep(frequency=f, duration=duration)
        sound.play()
        pygame.time.wait(int(duration*1000))

# ---------------------------
# GAME OVER SCREEN
# ---------------------------
def game_over_screen():
    game_over_sound()
    screen.fill(BLACK)
    draw_text_center("GAME OVER!", SCREEN_HEIGHT//3, font)
    draw_text_center("Press SPACE to Return to Start", SCREEN_HEIGHT//2, small_font)
    pygame.display.flip()
    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                waiting = False

# ---------------------------
# GAME LOOP
# ---------------------------
def game_loop():
    paddle = Paddle()
    ball = Ball()
    bricks = create_bricks()
    running = True
    while running:
        clock.tick(FPS)
        keys = pygame.key.get_pressed()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
        paddle.move(keys)
        ball.move()
        if ball.rect().colliderect(paddle.rect):
            ball.dy *= -1
        for brick in bricks[:]:
            if ball.rect().colliderect(brick.rect):
                ball.dy *= -1
                bricks.remove(brick)
                beep_sound.play()
        # WIN CONDITION
        if len(bricks) == 0:
            win_sound()
            return
        # GAME OVER
        if ball.y - ball.radius > BASE_HEIGHT:
            return
        screen.fill(BLACK)
        paddle.draw(screen)
        ball.draw(screen)
        for brick in bricks:
            brick.draw(screen)
        pygame.display.flip()

# ---------------------------
# MAIN
# ---------------------------
def main():
    self_test()
    while True:
        start_screen()
        game_loop()
        game_over_screen()

if __name__ == "__main__":
    main()
