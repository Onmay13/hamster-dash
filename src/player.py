"""仓鼠玩家：移动、重力跳跃、加速、趴下钻洞与撞墙晕眩。"""

import pygame

from config import (
    GROUND_Y, GRAVITY, JUMP_SPEED, RUN_SPEED,
    BOOST_MULTIPLIER, BOOST_DURATION,
    CROUCH_H, CROUCH_SPEED_RATIO, STUN_DURATION,
)
from sprites import load_image


class Hamster(pygame.sprite.Sprite):
    """主角小仓鼠。按住 F 前进，按 J 跳跃，按住 L 趴下钻墙洞。"""

    def __init__(self, x=120, y=GROUND_Y):
        super().__init__()
        self.stand_image = load_image("hamster.png", (64, 46))
        if self.stand_image is None:
            self.stand_image = pygame.Surface((64, 46), pygame.SRCALPHA)
            self._draw_placeholder()
        # 趴下：同一张图压扁成 64×26，正好低于洞口高度 34
        self.crouch_image = pygame.transform.smoothscale(
            self.stand_image, (64, int(CROUCH_H))
        )
        self.image = self.stand_image
        self.rect = self.image.get_rect(midbottom=(x, y))
        self.vy = 0.0              # 竖直速度
        self.on_ground = True
        self.boost_timer = 0.0     # 加速剩余秒数
        self.collected = 0         # 收集到的道具数
        self.crouching = False     # 是否正按住 L 趴下
        self.stun_timer = 0.0      # 撞墙晕眩剩余秒数

    def _draw_placeholder(self):
        """先用 pygame 画一个萌系占位图，之后替换为 AI 生成的图片。"""
        s = self.stand_image
        pygame.draw.ellipse(s, (235, 190, 130), (5, 22, 36, 34))   # 身体
        pygame.draw.circle(s, (245, 205, 150), (13, 20), 11)       # 头
        pygame.draw.circle(s, (235, 170, 170), (7, 10), 5)         # 左耳
        pygame.draw.circle(s, (235, 170, 170), (20, 10), 5)        # 右耳
        pygame.draw.circle(s, (45, 35, 30), (10, 19), 2)           # 眼睛
        pygame.draw.circle(s, (255, 150, 165), (17, 24), 3)        # 鼻子
        pygame.draw.ellipse(s, (220, 165, 110), (39, 30, 7, 7))    # 小尾巴

    def set_crouch(self, crouching):
        """切换站立/趴下，保持脚底位置不变（只改变碰撞盒高度）。"""
        if self.crouching == crouching:
            return
        self.crouching = crouching
        bottom = self.rect.bottom
        centerx = self.rect.centerx
        self.image = self.crouch_image if crouching else self.stand_image
        self.rect = self.image.get_rect(midbottom=(centerx, bottom))

    @property
    def speed(self):
        """当前水平速度：加速时更快，趴下钻洞时稍慢。"""
        speed = RUN_SPEED
        if self.boost_timer > 0:
            speed *= BOOST_MULTIPLIER
        if self.crouching:
            speed *= CROUCH_SPEED_RATIO
        return speed

    def jump(self):
        """请求跳跃；地面、站立且未晕眩时才成功。"""
        if not self.on_ground or self.crouching or self.stun_timer > 0:
            return False
        self.vy = JUMP_SPEED
        self.on_ground = False
        return True

    def stun(self):
        """撞墙：晕眩 1 秒，期间不能移动/跳跃。"""
        self.stun_timer = STUN_DURATION
        self.vy = 0.0

    def activate_boost(self):
        """拾取加速道具：重置倒计时。"""
        self.boost_timer = BOOST_DURATION

    def update(self, dt, running, world):
        """每帧更新。running=True 表示正按住 F 键。"""
        # 道具倒计时
        if self.boost_timer > 0:
            self.boost_timer = max(0.0, self.boost_timer - dt)

        # 晕眩期间无法移动
        if self.stun_timer > 0:
            self.stun_timer = max(0.0, self.stun_timer - dt)
            running = False

        # 水平移动
        if running:
            self.rect.x += self.speed * dt
        self.rect.x = max(0, min(self.rect.x, world.width - self.rect.width))

        # 竖直移动：重力 + 落地判定
        self.vy += GRAVITY * dt
        self.rect.y += self.vy * dt
        if self.rect.bottom >= world.ground_y:
            self.rect.bottom = world.ground_y
            self.vy = 0.0
            self.on_ground = True
        else:
            self.on_ground = False
