"""关卡：地面、熔岩、墙与洞、检查点、终点与碰撞判定。"""

import math
import random

import pygame

from config import (
    LEVEL_WIDTH, GROUND_Y, VILLAGE_X, CHECKPOINTS, LAVAS,
    SPEED_ITEMS, BANANA_ITEMS, SCREEN_W, SCREEN_H,
    WALL_SEED, WALL_COUNT, WALL_SLOTS, WALL_W, WALL_H, HOLE_H,
)
from sprites import load_image


class World:
    """固定关卡的数据与绘制。找不到素材时会回退到代码绘制。"""

    def __init__(self):
        self.width = LEVEL_WIDTH
        self.ground_y = GROUND_Y
        self.village_x = VILLAGE_X
        self.checkpoints = CHECKPOINTS
        self.lavas = [pygame.Rect(x, GROUND_Y - 16, w, 16) for x, w in LAVAS]
        self.speed_items = list(SPEED_ITEMS)
        self.banana_items = list(BANANA_ITEMS)
        self.walls = self._make_walls()

        self.ground_img = load_image("ground.png", (160, 96))
        self.village_img = load_image("village.png", (300, 165))
        lava_src = load_image("lava.png")
        self.lava_images = (
            [pygame.transform.smoothscale(lava_src, (l.width, 28)) for l in self.lavas]
            if lava_src else []
        )

    def _make_walls(self):
        """用固定种子在安全区间随机放墙：避开熔岩、道具和检查点。

        固定种子保证"看起来随机"但每次运行布局一致，符合作业的可复现要求。
        返回每堵墙的实体矩形（不含底部洞口）。
        """
        rng = random.Random(WALL_SEED)
        # 候选墙位在 config 中统一管理；它们与熔岩之间都留了 ≥150px 的反应距离
        picks = sorted(rng.sample(WALL_SLOTS, min(WALL_COUNT, len(WALL_SLOTS))))
        # 实体部分：墙顶到洞口顶部（洞口留在地面上方 HOLE_H 的高度）
        return [pygame.Rect(x, GROUND_Y - WALL_H, WALL_W, WALL_H - HOLE_H) for x in picks]

    def lava_hit(self, rect):
        """矩形是否与任意熔岩相交（AABB 碰撞检测）。"""
        return any(rect.colliderect(lava) for lava in self.lavas)

    def wall_hit(self, rect):
        """矩形是否撞到任意墙的实体部分；趴下后变矮即可从底部洞口通过。"""
        return any(rect.colliderect(wall) for wall in self.walls)

    def reached_village(self, rect):
        """是否到达仓鼠村终点。"""
        return rect.right >= self.village_x

    def checkpoint_for(self, x):
        """玩家当前位置之前的最近检查点。"""
        passed = [c for c in self.checkpoints if x >= c]
        return max(passed) if passed else 0

    def _draw_wall(self, screen, wall, cam, font):
        """画一堵带洞的砖墙：上半实体 + 底部留空 + '按 L'提示。"""
        x = int(wall.x - cam)
        top = int(wall.y)
        bottom = int(wall.bottom)
        # 砖墙主体
        pygame.draw.rect(screen, (150, 132, 112), (x, top, WALL_W, bottom - top))
        pygame.draw.rect(screen, (105, 88, 72), (x, top, WALL_W, bottom - top), 3)
        # 砖缝
        for row in range(top + 20, bottom, 22):
            pygame.draw.line(screen, (110, 92, 76), (x, row), (x + WALL_W, row), 2)
        for row in range(top, bottom, 22):
            offset = 0 if (row // 22) % 2 == 0 else WALL_W // 2
            pygame.draw.line(screen, (110, 92, 76),
                             (x + offset, row), (x + offset, min(row + 22, bottom)), 2)
        # 洞口两侧的门柱（视觉上标明"这里能钻过去"）
        pygame.draw.rect(screen, (120, 100, 82), (x - 4, bottom, 8, HOLE_H))
        pygame.draw.rect(screen, (120, 100, 82), (x + WALL_W - 4, bottom, 8, HOLE_H))
        # 提示文字
        hint = font.render("按 L 钻洞", True, (70, 50, 35))
        screen.blit(hint, (x + WALL_W // 2 - hint.get_width() // 2, top - 26))

    def draw(self, screen, camera_x, tick, font):
        """绘制天空、地面、熔岩、墙、仓鼠村。camera_x 为镜头左边缘的世界坐标。"""
        cam = int(camera_x)
        screen.fill((135, 206, 235))

        # 简单的云（视差滚动）
        for i in range(12):
            cx = (i * 420 - cam * 0.3) % (SCREEN_W + 300) - 150
            pygame.draw.ellipse(screen, (250, 250, 250), (cx, 60, 90, 28))
            pygame.draw.ellipse(screen, (250, 250, 250), (cx + 30, 48, 65, 32))

        # 地面：横向平铺素材图
        if self.ground_img:
            x = -(cam % 160) - 160
            while x < SCREEN_W + 160:
                screen.blit(self.ground_img, (x, GROUND_Y - 12))
                x += 160
        else:
            pygame.draw.rect(screen, (105, 185, 85), (0, GROUND_Y, SCREEN_W, SCREEN_H - GROUND_Y))
            pygame.draw.rect(screen, (125, 90, 60), (0, GROUND_Y + 18, SCREEN_W, SCREEN_H - GROUND_Y - 18))

        # 熔岩
        for index, lava in enumerate(self.lavas):
            x = lava.x - cam
            if x > SCREEN_W or x + lava.width < 0:
                continue
            if self.lava_images:
                screen.blit(self.lava_images[index], (x, GROUND_Y - 28))
            else:
                pygame.draw.rect(screen, (215, 55, 35), (x, lava.y, lava.width, lava.height))
                for i in range(0, lava.width, 20):
                    wave = math.sin((tick + i + lava.x) * 0.12) * 6
                    pygame.draw.polygon(screen, (255, 145, 40), [
                        (x + i, lava.y + 4),
                        (x + i + 10, lava.y - 8 + wave),
                        (x + i + 20, lava.y + 4),
                    ])

        # 带洞的墙
        for wall in self.walls:
            if -80 < wall.x - cam < SCREEN_W + 80:
                self._draw_wall(screen, wall, cam, font)

        # 终点：仓鼠村
        village_screen_x = self.village_x - cam
        if -320 < village_screen_x < SCREEN_W + 100:
            if self.village_img:
                screen.blit(self.village_img, (village_screen_x - 15, GROUND_Y - 165))
            else:
                for i, offset in enumerate((0, 90, 180)):
                    hx = village_screen_x + offset
                    hy = GROUND_Y - 120 - (i % 2) * 20
                    pygame.draw.rect(screen, (255, 225, 180), (hx, hy, 78, 120))
                    pygame.draw.polygon(screen, (220, 100, 90), [
                        (hx - 8, hy), (hx + 39, hy - 42), (hx + 86, hy),
                    ])
                    pygame.draw.rect(screen, (120, 190, 220), (hx + 28, hy + 55, 22, 65))
            label = font.render("仓鼠村", True, (40, 80, 40))
            screen.blit(label, (village_screen_x + 100, GROUND_Y - 190))
