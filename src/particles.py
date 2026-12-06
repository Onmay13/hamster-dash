"""粒子特效：道具拾取、香蕉命中、受伤、胜利时的短促视觉反馈。"""

import math
import random

import pygame

PARTICLE_GRAVITY = 900.0

PALETTES = {
    "speed": ((255, 220, 70), (255, 250, 180)),
    "banana": ((255, 235, 90), (220, 190, 60)),
    "lava": ((255, 120, 40), (255, 200, 80)),
    "bonk": ((200, 205, 215), (255, 235, 120)),  # 撞墙：冒金星
    "win": ((120, 220, 255), (255, 180, 220), (255, 230, 120)),
}

COUNTS = {
    "speed": 16,
    "banana": 20,
    "lava": 22,
    "bonk": 14,
    "win": 40,
}


class Particle:
    """单个粒子：带速度、重力和寿命，越接近消失越小。"""

    def __init__(self, x, y, vx, vy, color, size, life):
        self.x = x          # 世界坐标
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.size = size
        self.life = life
        self.max_life = life

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += PARTICLE_GRAVITY * dt
        self.life -= dt

    def draw(self, screen, camera_x):
        if self.life <= 0:
            return
        radius = max(1, int(self.size * self.life / self.max_life))
        pygame.draw.circle(
            screen, self.color,
            (int(self.x - camera_x), int(self.y)), radius,
        )


class ParticleSystem:
    """管理所有粒子；按事件类型在指定世界坐标爆发一团。"""

    def __init__(self):
        self.particles = []

    def burst(self, kind, x, y):
        """在 (x, y) 处生成一团粒子，颜色与数量由 kind 决定。"""
        palette = PALETTES.get(kind, PALETTES["speed"])
        count = COUNTS.get(kind, COUNTS["speed"])
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(60, 260)
            self.particles.append(Particle(
                x, y,
                math.cos(angle) * speed,
                math.sin(angle) * speed - 120,  # 略微向上抛
                random.choice(palette),
                random.randint(3, 6),
                random.uniform(0.35, 0.8),
            ))

    def update(self, dt):
        for particle in self.particles:
            particle.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]

    def draw(self, screen, camera_x):
        for particle in self.particles:
            particle.draw(screen, camera_x)

    def clear(self):
        self.particles.clear()
