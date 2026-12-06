"""反派猫：体型比仓鼠大，用弹性跟随始终追在仓鼠身后画面内；踩香蕉皮后惨叫倒地。"""

import pygame

from config import (
    GROUND_Y, CAT_SPEED, CAT_ENRAGE_DURATION, CAT_ENRAGE_GAP,
    CAT_FOLLOW_GAP, CAT_FOLLOW_GAIN, CAT_MIN_SPEED, CAT_MAX_SPEED,
)
from sprites import load_image


class Cat(pygame.sprite.Sprite):
    """追击仓鼠的猫。

    速度不是固定值，而是按"与仓鼠的距离"弹性调整：
    落后越多追得越快，贴太近就放慢，因此猫始终出现在画面里。
    玩家松开 F 停下时，猫仍会追上来抓住仓鼠。
    """

    HITBOX = (60, 46)
    VISUAL = (100, 72)

    def __init__(self, x=-30, y=GROUND_Y):
        super().__init__()
        self.image = load_image("cat.png", self.VISUAL)
        if self.image is None:
            self.image = pygame.Surface(self.VISUAL, pygame.SRCALPHA)
            self._draw_placeholder()
        # 碰撞盒比画面小，避免大图片让猫"隔空"抓到仓鼠
        self.rect = pygame.Rect(0, 0, *self.HITBOX)
        self.rect.midbottom = (x, y)
        self.draw_offset = (
            (self.HITBOX[0] - self.VISUAL[0]) // 2,
            self.HITBOX[1] - self.VISUAL[1],
        )
        self.slip_timer = 0.0       # 打滑剩余秒数
        self.enraged_timer = 0.0    # 打滑后暴走追击剩余秒数
        self.current_speed = CAT_SPEED  # 本帧实际速度（供 HUD / 测试读取）

    def _draw_placeholder(self):
        s = self.image
        pygame.draw.ellipse(s, (95, 95, 105), (12, 26, 72, 40))
        pygame.draw.circle(s, (110, 110, 120), (28, 24), 18)
        pygame.draw.polygon(s, (110, 110, 120), [(12, 16), (22, 0), (32, 16)])
        pygame.draw.polygon(s, (110, 110, 120), [(36, 16), (48, 0), (56, 16)])
        pygame.draw.circle(s, (255, 230, 90), (22, 22), 4)
        pygame.draw.circle(s, (255, 230, 90), (38, 22), 4)
        pygame.draw.ellipse(s, (70, 70, 80), (82, 36, 16, 12))

    def slip(self, duration):
        """让猫打滑 duration 秒（此时停在原地）。"""
        self.slip_timer = max(self.slip_timer, duration)

    def enrage(self, duration=CAT_ENRAGE_DURATION):
        """打滑后更凶地追击：目标距离更小，贴得更紧。"""
        self.enraged_timer = max(self.enraged_timer, duration)

    @property
    def speed(self):
        """当前速度：打滑时为 0，其余为本帧按距离算出的实际速度。"""
        if self.slip_timer > 0:
            return 0.0
        return self.current_speed

    def caught(self, player_rect):
        """是否抓到仓鼠。"""
        return self.rect.colliderect(player_rect)

    def update(self, dt, player_rect, world):
        """每帧更新猫的位置（弹性跟随）。"""
        if self.slip_timer > 0:
            self.slip_timer = max(0.0, self.slip_timer - dt)
            self.current_speed = 0.0
            return  # 打滑期间停在原地，惨叫一声
        if self.enraged_timer > 0:
            self.enraged_timer = max(0.0, self.enraged_timer - dt)

        gap = player_rect.centerx - self.rect.centerx  # 落后仓鼠多少像素
        # 目标是保持一段"看得见又抓得到"的距离；暴走时贴得更近
        target_gap = CAT_ENRAGE_GAP if self.enraged_timer > 0 else CAT_FOLLOW_GAP
        speed = CAT_SPEED + (gap - target_gap) * CAT_FOLLOW_GAIN
        self.current_speed = max(CAT_MIN_SPEED, min(speed, CAT_MAX_SPEED))
        self.rect.x += self.current_speed * dt
        self.rect.x = min(self.rect.x, world.width - self.rect.width)

        # 兜底：即使暴走也不能越过仓鼠，避免出现"猫在前面等"的怪现象
        self.rect.x = min(self.rect.x, player_rect.centerx - self.rect.width // 2)
