import pygame
import random
import math
import sys
import array
import copy

#INIT
pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 1000, 650

SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Weapon Arena - Lightsaber Edition")

CLOCK = pygame.time.Clock()

# COLORS
BG = (70, 170, 90)
ARENA = (245, 245, 245)

WHITE = (240, 240, 240)
RED = (255, 90, 90)
BLUE = (80, 220, 255)
YELLOW = (255, 220, 100)
BLACK = (20, 20, 20)
PURPLE = (200, 100, 255)

arena_rect = pygame.Rect(250, 120, 500, 400)

# SOUND 
def make_saber_sound(freq=110, duration=0.2, volume=0.25):
    sample_rate = 44100
    n_samples = int(sample_rate * duration)
    buf = array.array("h")

    for s in range(n_samples):
        t = s / sample_rate

        wave = math.sin(2 * math.pi * freq * t)
        wobble = math.sin(2 * math.pi * 3 * t) * 0.3
        noise = random.uniform(-0.05, 0.05)

        value = wave + wobble + noise
        buf.append(int(32767 * volume * value))

    return pygame.mixer.Sound(buffer=buf)

wall_sound = make_saber_sound(80, 0.05, 0.2)
hit_sound = make_saber_sound(220, 0.05, 0.25)
weapon_sound = make_saber_sound(440, 0.06, 0.3)

# PARTICLES
particles = []

class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.vx = random.uniform(-4, 4)
        self.vy = random.uniform(-4, 4)
        self.life = random.randint(10, 25)
        self.color = color

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1

    def draw(self):
        pygame.draw.rect(SCREEN, self.color, (self.x, self.y, 3, 3))

#  WEAPON 
class Weapon:
    def __init__(self, name, damage, length, rotation_speed, color):
        self.name = name
        self.damage = damage
        self.length = length
        self.rotation_speed = rotation_speed
        self.color = color
        self.width = 6
        self.tip_size = 8

WEAPONS = {
    "Spear": Weapon("Spear", 12, 120, 0.08, YELLOW),
    "Rapier": Weapon("Rapier", 6, 70, 0.20, BLACK),
    "Sword": Weapon("Sword", 9, 95, 0.13, BLUE),
    "Dagger": Weapon("Dagger", 4, 50, 0.30, PURPLE)
}

# FIGHTER 
class Fighter:
    def __init__(self, x, y, color, weapon):
        self.x = x
        self.y = y
        self.radius = 25
        self.color = color

        self.weapon = copy.deepcopy(weapon)

        self.hp = 100
        self.speed = random.uniform(4, 6)

        self.angle = random.uniform(0, math.pi * 2)
        self.move_angle = random.uniform(0, math.pi * 2)

        self.vx = math.cos(self.move_angle) * self.speed
        self.vy = math.sin(self.move_angle) * self.speed

        self.hit_flash = 0
        self.trail = []

    def move(self):
        self.x += self.vx
        self.y += self.vy

        self.vx += random.uniform(-0.15, 0.15)
        self.vy += random.uniform(-0.15, 0.15)

        speed = math.hypot(self.vx, self.vy)
        max_speed = 7

        if speed > max_speed:
            self.vx = (self.vx / speed) * max_speed
            self.vy = (self.vy / speed) * max_speed

        if self.x < arena_rect.left + 35:
            self.x = arena_rect.left + 35
            self.vx *= -1
            wall_sound.play()

        if self.x > arena_rect.right - 35:
            self.x = arena_rect.right - 35
            self.vx *= -1
            wall_sound.play()

        if self.y < arena_rect.top + 35:
            self.y = arena_rect.top + 35
            self.vy *= -1
            wall_sound.play()

        if self.y > arena_rect.bottom - 35:
            self.y = arena_rect.bottom - 35
            self.vy *= -1
            wall_sound.play()

        self.angle += self.weapon.rotation_speed

        # trail
        wx = self.x + math.cos(self.angle) * self.weapon.length
        wy = self.y + math.sin(self.angle) * self.weapon.length

        self.trail.append((wx, wy))
        if len(self.trail) > 15:
            self.trail.pop(0)

    def draw(self):

        body_color = WHITE if self.hit_flash > 0 else self.color
        if self.hit_flash > 0:
            self.hit_flash -= 1

        pygame.draw.circle(SCREEN, body_color, (int(self.x), int(self.y)), self.radius)

        font = pygame.font.SysFont("Arial", 22, bold=True)
        hp_text = font.render(str(int(self.hp)), True, BLACK)
        SCREEN.blit(hp_text, hp_text.get_rect(center=(self.x, self.y)))

        # trail
        for i in range(1, len(self.trail)):
            alpha = i / len(self.trail)
            x1, y1 = self.trail[i - 1]
            x2, y2 = self.trail[i]

            color = (
                int(self.weapon.color[0] * alpha),
                int(self.weapon.color[1] * alpha),
                int(self.weapon.color[2] * alpha),
            )

            pygame.draw.line(SCREEN, color, (x1, y1), (x2, y2), 3)

        wx = self.x + math.cos(self.angle) * self.weapon.length
        wy = self.y + math.sin(self.angle) * self.weapon.length

        pygame.draw.line(SCREEN, self.weapon.color, (self.x, self.y), (wx, wy), self.weapon.width)
        pygame.draw.circle(SCREEN, self.weapon.color, (int(wx), int(wy)), self.weapon.tip_size)

    def weapon_tip(self):
        wx = self.x + math.cos(self.angle) * self.weapon.length
        wy = self.y + math.sin(self.angle) * self.weapon.length
        return wx, wy

# UI 
font = pygame.font.SysFont("Arial", 40, bold=True)
small = pygame.font.SysFont("Arial", 26, bold=True)
hud = pygame.font.SysFont("Arial", 22, bold=True)

weapon_names = list(WEAPONS.keys())

p1 = 0
p2 = 1

menu = True
fighters = []

#  LOOP 
while True:
    CLOCK.tick(60)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if menu and event.type == pygame.KEYDOWN:

            if event.key == pygame.K_a:
                p1 = (p1 - 1) % len(weapon_names)

            if event.key == pygame.K_d:
                p1 = (p1 + 1) % len(weapon_names)

            if event.key == pygame.K_LEFT:
                p2 = (p2 - 1) % len(weapon_names)

            if event.key == pygame.K_RIGHT:
                p2 = (p2 + 1) % len(weapon_names)

            if event.key == pygame.K_RETURN:
                fighters = [
                    Fighter(350, 320, BLUE, WEAPONS[weapon_names[p1]]),
                    Fighter(650, 320, RED, WEAPONS[weapon_names[p2]])
                ]
                menu = False

    #  MENU
    if menu:
        SCREEN.fill(BG)

        title = font.render("WEAPON ARENA", True, BLACK)
        SCREEN.blit(title, title.get_rect(center=(WIDTH//2, 100)))

        t1 = font.render(f"P1: {weapon_names[p1]}", True, BLUE)
        t2 = font.render(f"P2: {weapon_names[p2]}", True, RED)

        SCREEN.blit(t1, t1.get_rect(center=(WIDTH//2, 250)))
        SCREEN.blit(t2, t2.get_rect(center=(WIDTH//2, 330)))

        #  MENU CONTROLS
        help1 = small.render("A/D - Player1 weapon", True, BLACK)
        help2 = small.render("LEFT/RIGHT - Player2 weapon", True, BLACK)
        help3 = small.render("ENTER - Start battle", True, BLACK)

        SCREEN.blit(help1, help1.get_rect(center=(WIDTH//2, 420)))
        SCREEN.blit(help2, help2.get_rect(center=(WIDTH//2, 450)))
        SCREEN.blit(help3, help3.get_rect(center=(WIDTH//2, 480)))

        pygame.display.update()
        continue

    # GAME 
    SCREEN.fill(BG)

    pygame.draw.rect(SCREEN, ARENA, arena_rect)
    pygame.draw.rect(SCREEN, BLACK, arena_rect, 5)

    # TITLE 
    if len(fighters) >= 2:
        vs_text = font.render(
            f"{fighters[0].weapon.name} VS {fighters[1].weapon.name}",
            True,
            BLACK
        )

        SCREEN.blit(
            vs_text,
            vs_text.get_rect(center=(WIDTH // 2, 50))
        )

    for f in fighters:
        f.move()

    for attacker in fighters:
        for target in fighters:

            if attacker == target:
                continue

            dx = target.x - attacker.x
            dy = target.y - attacker.y
            dist = math.hypot(dx, dy)

            if dist < attacker.radius + target.radius and dist != 0:
                nx, ny = dx / dist, dy / dist

                attacker.vx -= nx * 1.5
                attacker.vy -= ny * 1.5
                target.vx += nx * 1.5
                target.vy += ny * 1.5

                attacker.hp -= 0.08
                target.hp -= 0.08

                hit_sound.play()

            wx, wy = attacker.weapon_tip()
            if math.hypot(wx - target.x, wy - target.y) < target.radius:

                target.hp -= attacker.weapon.damage * 0.2
                target.vx += math.cos(attacker.angle) * 3
                target.vy += math.sin(attacker.angle) * 3

                weapon_sound.play()

                if attacker.weapon.name == "Dagger":
                    attacker.weapon.rotation_speed += 0.01
                    attacker.weapon.damage += 0.6

                for _ in range(10):
                    particles.append(Particle(wx, wy, attacker.weapon.color))

    fighters = [f for f in fighters if f.hp > 0]

    for f in fighters:
        f.draw()

    for p in particles[:]:
        p.update()
        p.draw()
        if p.life <= 0:
            particles.remove(p)

    # HUD 
    if len(fighters) >= 2:
        a, b = fighters

        t1 = f"P1 {a.weapon.name} DMG:{round(a.weapon.damage,2)}"
        t2 = f"P2 {b.weapon.name} DMG:{round(b.weapon.damage,2)}"

        if a.weapon.name == "Dagger":
            t1 += f" | SPD:{round(a.weapon.rotation_speed,3)}"
        if b.weapon.name == "Dagger":
            t2 += f" | SPD:{round(b.weapon.rotation_speed,3)}"

        SCREEN.blit(hud.render(t1, True, BLACK), (40, HEIGHT - 110))
        SCREEN.blit(hud.render(t2, True, BLACK), (40, HEIGHT - 80))

    if len(fighters) == 1:
        win = font.render(fighters[0].weapon.name + " WINS", True, BLACK)
        SCREEN.blit(win, win.get_rect(center=(WIDTH//2, HEIGHT - 40)))

    pygame.display.update()