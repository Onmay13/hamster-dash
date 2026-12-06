"""道具系统：加速道具、香蕉与扔向猫的香蕉皮。"""

import pygame

from config import (
    GROUND_Y, GRAVITY, SLIP_DURATION, CAT_ENRAGE_DURATION, SHAKE_DURATION,
)
from sprites import load_image


class SpeedPickup(pygame.sprite.Sprite):
    """黄色闪电：拾取后仓鼠加速 3 秒。"""

    def __init__(self, x, y=GROUND_Y - 34):
        super().__init__()
        self.image = load_image("speed_item.png", (30, 34))
        if self.image is None:
            self.image = pygame.Surface((26, 30), pygame.SRCALPHA)
            pygame.draw.polygon(self.image, (255, 215, 60), [
                (14, 0), (4, 16), (12, 16), (8, 30), (23, 12), (14, 12), (20, 0),
            ])
        self.rect = self.image.get_rect(center=(x, y))
        self.active = True


class BananaPickup(pygame.sprite.Sprite):
    """香蕉：拾取后仓鼠会把它扔向身后的猫。"""

    def __init__(self, x, y=GROUND_Y - 22):
        super().__init__()
        self.image = load_image("banana.png", (34, 20))
        if self.image is None:
            self.image = pygame.Surface((28, 22), pygame.SRCALPHA)
            pygame.draw.arc(self.image, (255, 235, 90), (2, 0, 24, 22), 0.4, 2.7, 6)
            pygame.draw.rect(self.image, (120, 85, 40), (22, 4, 4, 5))
        self.rect = self.image.get_rect(center=(x, y))
        self.active = True


class BananaPeel(pygame.sprite.Sprite):
    """香蕉皮：被扔出时带初速度，落地后停住，8 秒后消失。"""

    GROUND = GROUND_Y - 8

    def __init__(self, x, y=GROUND_Y - 8, throw=False):
        super().__init__()
        self.image = load_image("banana.png", (30, 14))
        if self.image is None:
            self.image = pygame.Surface((24, 10), pygame.SRCALPHA)
            pygame.draw.ellipse(self.image, (255, 235, 90), (0, 0, 24, 10))
            pygame.draw.ellipse(self.image, (220, 190, 60), (8, 2, 8, 6))
        self.rect = self.image.get_rect(midbottom=(x, y))
        self.active = True
        self.lifetime = 8.0
        self.vx = -460.0 if throw else 0.0
        self.vy = -260.0 if throw else 0.0

    def update(self, dt):
        """抛物线飞行，落地后停住等待猫踩到。"""
        if self.vx or self.vy:
            self.rect.x += self.vx * dt
            self.rect.y += self.vy * dt
            self.vy += GRAVITY * dt
            if self.rect.bottom >= self.GROUND:
                self.rect.bottom = self.GROUND
                self.vx = 0.0
                self.vy = 0.0
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.active = False


class ItemManager:
    """管理所有道具的生成、拾取、碰撞与绘制。"""

    def __init__(self, world):
        self.world = world
        self.speeds = [SpeedPickup(x) for x in world.speed_items]
        self.bananas = [BananaPickup(x) for x in world.banana_items]
        self.peels = []
        self.shake_timer = 0.0   # 镜头抖动剩余时间，命中小猫时触发
        self.events = []         # 本帧发生的事件，供主循环触发粒子/音效

    def update(self, dt, player, cat, sounds=None):
        self.events = []  # 每帧清空，只保留本帧新发生的事件
        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)

        # 加速道具
        for item in self.speeds:
            if item.active and item.rect.colliderect(player.rect):
                item.active = False
                player.activate_boost()
                player.collected += 1
                self.events.append(("speed", item.rect.centerx, item.rect.centery))
                if sounds:
                    sounds.play("pickup")

        # 香蕉：仓鼠把它扔向身后追来的猫
        for item in self.bananas:
            if item.active and item.rect.colliderect(player.rect):
                item.active = False
                self.peels.append(BananaPeel(player.rect.left - 4, throw=True))
                player.collected += 1
                self.events.append(("pickup", item.rect.centerx, item.rect.centery))
                if sounds:
                    sounds.play("banana")

        # 猫踩到香蕉皮：先惨叫打滑，之后暴走紧紧追击
        for peel in self.peels:
            peel.update(dt)
            if peel.active and peel.rect.colliderect(cat.rect):
                peel.active = False
                cat.slip(SLIP_DURATION)
                cat.enrage(CAT_ENRAGE_DURATION)
                self.shake_timer = SHAKE_DURATION  # 触发镜头抖动
                self.events.append(("banana", peel.rect.centerx, peel.rect.centery))
                if sounds:
                    sounds.play("scream")  # 惨叫一声
                    sounds.play("slip")    # 打滑滑音
        self.peels = [p for p in self.peels if p.active]

    def draw(self, screen, camera_x):
        cam = int(camera_x)
        for item in self.speeds + self.bananas + self.peels:
            if item.active and -40 < item.rect.x - cam < 1000:
                screen.blit(item.image, (item.rect.x - cam, item.rect.y))
