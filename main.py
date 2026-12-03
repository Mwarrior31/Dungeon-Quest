import math
import random
import sys
import pygame

# Dungeon Quest — a small, complete Pygame adventure.
# Install: python -m pip install pygame
# Run:     python main.py

pygame.init()
pygame.display.set_caption("Dungeon Quest")
WIDTH, HEIGHT = 800, 600
TILE = 40
FPS = 60

screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 24, bold=True)
small_font = pygame.font.SysFont("arial", 17)
big_font = pygame.font.SysFont("arial", 54, bold=True)

# Palette
BG = (17, 20, 34)
FLOOR = (30, 36, 55)
WALL = (70, 78, 105)
WALL_EDGE = (104, 114, 145)
WHITE = (242, 245, 255)
MUTED = (165, 175, 202)
GOLD = (255, 204, 70)
CYAN = (75, 220, 220)
GREEN = (77, 210, 130)
RED = (235, 86, 105)
PURPLE = (160, 115, 245)

# The map is 20 columns x 15 rows. # = wall.
MAP = [
    "####################",
    "#..................#",
    "#..##..............#",
    "#..##.....###......#",
    "#.........#........#",
    "#....###..#..##.....#",
    "#....#....#..##.....#",
    "#....#.............#",
    "#....####..........#",
    "#...........###....#",
    "#...........#......#",
    "#..###......#......#",
    "#.................##",
    "#..................#",
    "####################",
]

COIN_STARTS = [(3, 1), (8, 2), (14, 4), (6, 7), (16, 8), (9, 11), (3, 12)]
ENEMY_STARTS = [(15, 2), (5, 10), (14, 12)]
EXIT_TILE = (18, 13)
PLAYER_START = (1, 1)

def tile_rect(tx, ty):
    return pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)

walls = []
for y, row in enumerate(MAP):
    for x, char in enumerate(row):
        if char == "#":
            walls.append(tile_rect(x, y))

def draw_text(surface, text, fnt, color, center):
    image = fnt.render(text, True, color)
    surface.blit(image, image.get_rect(center=center))

def circle_rect(center, radius):
    return pygame.Rect(center[0] - radius, center[1] - radius,
                       radius * 2, radius * 2)

class Particle:
    def __init__(self, pos, color):
        self.x, self.y = pos
        angle = random.random() * math.tau
        speed = random.uniform(1.0, 3.2)
        self.vx, self.vy = math.cos(angle) * speed, math.sin(angle) * speed
        self.life = random.randint(18, 32)
        self.color = color

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1

    def draw(self, surface):
        if self.life > 0:
            pygame.draw.circle(surface, self.color,
                               (int(self.x), int(self.y)), max(1, self.life // 9))

class Enemy:
    def __init__(self, tile):
        self.rect = pygame.Rect(tile[0] * TILE + 9, tile[1] * TILE + 9, 22, 22)
        self.speed = random.choice([1.15, 1.3, 1.45])
        self.phase = random.random() * math.tau

    def update(self, player_rect):
        # Gentle pursuit with wall collision; enemies never move through walls.
        dx = player_rect.centerx - self.rect.centerx
        dy = player_rect.centery - self.rect.centery
        distance = math.hypot(dx, dy)
        if distance < 250 and distance > 0:
            vx = dx / distance * self.speed
            vy = dy / distance * self.speed
        else:
            self.phase += 0.035
            vx = math.cos(self.phase) * 0.65
            vy = math.sin(self.phase) * 0.65

        self.rect.x += round(vx)
        if any(self.rect.colliderect(w) for w in walls):
            self.rect.x -= round(vx)
        self.rect.y += round(vy)
        if any(self.rect.colliderect(w) for w in walls):
            self.rect.y -= round(vy)

    def draw(self, surface):
        pygame.draw.circle(surface, (115, 61, 115), self.rect.center, 15)
        pygame.draw.circle(surface, PURPLE, self.rect.center, 12)
        pygame.draw.circle(surface, WHITE, (self.rect.centerx - 4, self.rect.centery - 2), 3)
        pygame.draw.circle(surface, WHITE, (self.rect.centerx + 4, self.rect.centery - 2), 3)
        pygame.draw.circle(surface, BG, (self.rect.centerx - 4, self.rect.centery - 2), 1)
        pygame.draw.circle(surface, BG, (self.rect.centerx + 4, self.rect.centery - 2), 1)

def reset_game():
    player = pygame.Rect(PLAYER_START[0] * TILE + 8, PLAYER_START[1] * TILE + 8, 24, 24)
    coins = [pygame.Rect(x * TILE + 13, y * TILE + 13, 14, 14) for x, y in COIN_STARTS]
    enemies = [Enemy(p) for p in ENEMY_STARTS]
    return player, coins, enemies, 3, 0, [], 0

player, coins, enemies, health, score, particles, invulnerable = reset_game()
state = "menu"  # menu, playing, won, lost
move_speed = 3.2
exit_rect = pygame.Rect(EXIT_TILE[0] * TILE + 5, EXIT_TILE[1] * TILE + 5, 30, 30)
elapsed = 0

def move_player(rect, dx, dy):
    rect.x += round(dx)
    for wall in walls:
        if rect.colliderect(wall):
            if dx > 0:
                rect.right = wall.left
            elif dx < 0:
                rect.left = wall.right
    rect.y += round(dy)
    for wall in walls:
        if rect.colliderect(wall):
            if dy > 0:
                rect.bottom = wall.top
            elif dy < 0:
                rect.top = wall.bottom

def draw_world():
    screen.fill(BG)
    # Subtle floor tiles
    for y in range(1, 14):
        for x in range(1, 19):
            pygame.draw.rect(screen, FLOOR, (x*TILE, y*TILE, TILE-1, TILE-1), border_radius=4)
    for wall in walls:
        pygame.draw.rect(screen, WALL, wall, border_radius=5)
        pygame.draw.rect(screen, WALL_EDGE, wall, 2, border_radius=5)
        pygame.draw.line(screen, (91, 100, 130), (wall.x+7, wall.y+7), (wall.right-7, wall.y+7), 2)

def draw_hud():
    pygame.draw.rect(screen, (23, 27, 44), (0, 0, WIDTH, 42))
    pygame.draw.line(screen, (68, 76, 105), (0, 42), (WIDTH, 42), 2)
    screen.blit(font.render(f"COINS  {score}/{len(COIN_STARTS)}", True, GOLD), (18, 8))
    screen.blit(font.render("HEALTH", True, WHITE), (280, 8))
    for i in range(health):
        pygame.draw.circle(screen, RED, (390 + i*24, 21), 8)
    screen.blit(small_font.render("Move: WASD / arrows     Restart: R     Quit: ESC", True, MUTED), (485, 13))

def draw_player():
    # Little adventurer with a bright scarf.
    pygame.draw.circle(screen, (35, 75, 130), player.center, 16)
    pygame.draw.circle(screen, CYAN, player.center, 12)
    pygame.draw.circle(screen, WHITE, (player.centerx - 4, player.centery - 3), 3)
    pygame.draw.circle(screen, WHITE, (player.centerx + 4, player.centery - 3), 3)
    pygame.draw.rect(screen, (255, 150, 95), (player.centerx - 8, player.centery + 5, 16, 4), border_radius=2)

def draw_overlay(title, subtitle, accent):
    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((8, 10, 20, 190))
    screen.blit(shade, (0, 0))
    draw_text(screen, title, big_font, accent, (WIDTH//2, 235))
    draw_text(screen, subtitle, font, WHITE, (WIDTH//2, 300))
    draw_text(screen, "Press ENTER to play again" if state in ("won", "lost") else "Press ENTER to begin",
              small_font, MUTED, (WIDTH//2, 355))

running = True
while running:
    dt = clock.tick(FPS)
    elapsed += dt
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            if event.key == pygame.K_RETURN:
                if state in ("menu", "won", "lost"):
                    player, coins, enemies, health, score, particles, invulnerable = reset_game()
                    state = "playing"
            if event.key == pygame.K_r and state == "playing":
                player, coins, enemies, health, score, particles, invulnerable = reset_game()

    if state == "playing":
        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        dy = (keys[pygame.K_DOWN] or keys[pygame.K_s]) - (keys[pygame.K_UP] or keys[pygame.K_w])
        if dx and dy:
            dx *= 0.7071
            dy *= 0.7071
        move_player(player, dx * move_speed, dy * move_speed)

        for coin in coins[:]:
            if player.colliderect(coin):
                coins.remove(coin)
                score += 1
                particles.extend(Particle(coin.center, GOLD) for _ in range(12))

        for enemy in enemies:
            enemy.update(player)
            if player.colliderect(enemy.rect) and invulnerable <= 0:
                health -= 1
                invulnerable = 1000
                particles.extend(Particle(player.center, RED) for _ in range(16))
                # Nudge the player away from the enemy.
                vx = player.centerx - enemy.rect.centerx
                vy = player.centery - enemy.rect.centery
                length = max(1, math.hypot(vx, vy))
                move_player(player, vx / length * 28, vy / length * 28)
                if health <= 0:
                    state = "lost"

        if invulnerable > 0:
            invulnerable -= dt

        for p in particles[:]:
            p.update()
            if p.life <= 0:
                particles.remove(p)

        if not coins and player.colliderect(exit_rect):
            state = "won"

    draw_world()

    # Exit is locked until all treasure is collected.
    door_color = GREEN if not coins else (105, 112, 130)
    pygame.draw.rect(screen, door_color, exit_rect, border_radius=5)
    pygame.draw.rect(screen, (205, 225, 210), exit_rect, 2, border_radius=5)
    pygame.draw.circle(screen, (30, 50, 45), (exit_rect.right - 7, exit_rect.centery), 2)

    for coin in coins:
        pygame.draw.circle(screen, (145, 99, 22), coin.center, 10)
        pygame.draw.circle(screen, GOLD, coin.center, 7)
        pygame.draw.circle(screen, (255, 238, 150), (coin.centerx-2, coin.centery-2), 2)

    for enemy in enemies:
        enemy.draw(screen)

    # Brief flicker after taking damage.
    if invulnerable <= 0 or (invulnerable // 100) % 2 == 0:
        draw_player()

    for p in particles:
        p.draw(screen)

    draw_hud()

    if state == "menu":
        draw_overlay("DUNGEON QUEST", "Collect every coin, dodge the monsters, then find the green exit.", CYAN)
    elif state == "won":
        draw_overlay("YOU WIN!", f"All treasure collected! Final score: {score}", GOLD)
    elif state == "lost":
        draw_overlay("GAME OVER", f"You collected {score} of {len(COIN_STARTS)} coins. Try again!", RED)

    pygame.display.flip()

pygame.quit()
sys.exit()
