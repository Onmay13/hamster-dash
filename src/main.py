"""鼠鼠归村：游戏入口与主循环。"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame

from audio import SoundKit
from cat import Cat
from config import (
    SCREEN_W, SCREEN_H, FPS, GROUND_Y, START_LIVES, VILLAGE_X,
    SHAKE_DURATION, SHAKE_MAGNITUDE,
)
from items import ItemManager
from particles import ParticleSystem
from player import Hamster
from sprites import load_image
from world import World


def load_font(size):
    """加载中文字体；避开 SysFont 在部分 Windows 环境下的枚举错误。"""
    candidates = (
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                return pygame.font.Font(path, size)
            except Exception:
                pass
    return pygame.font.Font(None, size)


def lose_life(lives):
    """被熔岩或猫伤到：生命减一，本局立即结束。按 R 后从起点整局重开。"""
    return max(0, lives - 1), "lose"


def draw_stun(screen, font, player, camera_x):
    """晕眩时头顶转圈的星星，给玩家明确的反馈。"""
    if player.stun_timer <= 0:
        return
    cx = int(player.rect.centerx - camera_x)
    top = player.rect.y
    for i in range(3):
        angle = (pygame.time.get_ticks() / 120 + i * 2.1)
        sx = cx + int(math.cos(angle) * 20)
        sy = top - 12 + int(math.sin(angle) * 6)
        pygame.draw.circle(screen, (255, 230, 90), (sx, sy), 4)
    label = font.render("晕!", True, (255, 90, 60))
    screen.blit(label, (cx + 16, top - 30))


def blit_entity(screen, entity, camera_x):
    """按镜头位置绘制精灵；猫的画比碰撞盒大，需要偏移对齐脚底。"""
    dx, dy = getattr(entity, "draw_offset", (0, 0))
    screen.blit(
        entity.image,
        (entity.rect.x - int(camera_x) + dx, entity.rect.y + dy),
    )


def draw_hud(screen, font, player, lives, world, elapsed):
    """绘制左上角状态栏。"""
    distance = min(int(player.rect.centerx), VILLAGE_X)
    lines = [
        f"生命：{lives}",
        f"距离：{distance} / {VILLAGE_X}",
        f"道具：{player.collected}",
        f"用时：{elapsed:.1f}s",
    ]
    if player.boost_timer > 0:
        lines.append(f"加速中：{player.boost_timer:.1f}s")
    for i, text in enumerate(lines):
        screen.blit(font.render(text, True, (30, 50, 40)), (16, 12 + i * 26))
    hint = font.render("按住 F 跑 · J 跳 · 按住 L 趴下钻洞 · 捡香蕉砸猫 · 到仓鼠村", True, (30, 50, 40))
    panel = pygame.Surface((hint.get_width() + 16, hint.get_height() + 8), pygame.SRCALPHA)
    panel.fill((255, 255, 255, 180))
    screen.blit(panel, (8, SCREEN_H - 34))
    screen.blit(hint, (16, SCREEN_H - 30))


def draw_title(screen, big_font, font, portrait_image, tick):
    """开场标题画面：按 F 开始。精致立绘 + 柔光底衬。"""
    overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    overlay.fill((18, 28, 40, 150))
    screen.blit(overlay, (0, 0))

    # 标题带一层深色阴影，读起来更醒目
    title_text = "鼠鼠归村"
    shadow = big_font.render(title_text, True, (70, 45, 30))
    title = big_font.render(title_text, True, (255, 232, 130))
    tx = SCREEN_W // 2 - title.get_width() // 2
    screen.blit(shadow, (tx + 3, 57))
    screen.blit(title, (tx, 54))
    sub = font.render("Hamster Go Home", True, (240, 245, 250))
    screen.blit(sub, (SCREEN_W // 2 - sub.get_width() // 2, 112))

    # 柔光圆底 + 放大立绘，让主角从深色背景里跳出来
    glow = pygame.Surface((330, 330), pygame.SRCALPHA)
    pygame.draw.ellipse(glow, (255, 248, 220, 40), (0, 0, 330, 330))
    pygame.draw.ellipse(glow, (255, 225, 150, 55), (15, 15, 300, 300))
    screen.blit(glow, (SCREEN_W // 2 - 165, 138))
    portrait = pygame.transform.smoothscale(portrait_image, (271, 260))
    screen.blit(portrait, (SCREEN_W // 2 - 135, 148))

    lines = (
        "按住 F 跑 · J 跳 · 按住 L 钻洞 · 捡香蕉砸猫",
        "一命通关！被熔岩烫到或被猫抓到就要按 R 重来",
    )
    for i, text in enumerate(lines):
        surface = font.render(text, True, (235, 240, 245))
        screen.blit(surface, (SCREEN_W // 2 - surface.get_width() // 2, 414 + i * 30))

    if (tick // 35) % 2 == 0:  # 闪烁提示
        start = font.render("[ 按 F 开始 ]", True, (255, 255, 255))
        screen.blit(start, (SCREEN_W // 2 - start.get_width() // 2, 486))


def draw_overlay(screen, big_font, font, state, elapsed, collected, lives, family_image=None):
    """胜利/失败结算面板：胜利附一家三口合照，并保留用时/道具/生命三项数据。"""
    overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    overlay.fill((20, 20, 30, 190))
    screen.blit(overlay, (0, 0))

    if state == "win":
        title = "Victory!和家人团聚啦！"
        color = (255, 230, 120)
    else:
        title = "游戏结束 · 再试一次"
        color = (255, 150, 150)
    title_s = big_font.render(title, True, color)
    screen.blit(title_s, (SCREEN_W // 2 - title_s.get_width() // 2, 18))

    # 胜利时左侧放一家三口合照，右侧保留战绩面板
    if state == "win" and family_image:
        frame = pygame.Rect(48, 82, 410, 360)
        pygame.draw.rect(screen, (255, 250, 232), frame, border_radius=18)
        pygame.draw.rect(screen, (240, 190, 110), frame, width=3, border_radius=18)
        photo = pygame.transform.smoothscale(family_image, (390, 340))
        screen.blit(photo, (frame.x + 10, frame.y + 10))

    panel_x = 500 if (state == "win" and family_image) else SCREEN_W // 2 - 180
    panel = pygame.Surface((360, 170), pygame.SRCALPHA)
    panel.fill((255, 255, 255, 230))
    screen.blit(panel, (panel_x, 205))
    stats = (
        f"本局用时：{elapsed:.1f} 秒",
        f"收集道具：{collected} 个",
        f"剩余生命：{lives} 条",
    )
    for i, text in enumerate(stats):
        screen.blit(font.render(text, True, (35, 55, 45)), (panel_x + 30, 230 + i * 40))
    tip = font.render("按 R 重新开始", True, (240, 240, 240))
    tip_y = 452 if (state == "win" and family_image) else 410
    screen.blit(tip, (SCREEN_W // 2 - tip.get_width() // 2, tip_y))


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("鼠鼠归村 · Hamster Go Home")
    clock = pygame.time.Clock()
    font = load_font(20)
    big_font = load_font(42)
    # 离屏画布：先画完整场景，再带抖动偏移贴到窗口，HUD 不受影响
    scene = pygame.Surface((SCREEN_W, SCREEN_H))

    world = World()
    player = Hamster(220, GROUND_Y)
    cat = Cat(-30, GROUND_Y)
    items = ItemManager(world)
    particles = ParticleSystem()
    sounds = SoundKit()
    portrait = load_image("hamster_portrait.png")  # 标题专用精致立绘
    family_photo = load_image("family_photo.png")  # 胜利结算的一家三口合照
    lives = START_LIVES
    elapsed = 0.0
    state = "title"
    camera_x = 0.0
    tick = 0

    while True:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)   # 防止切后台后一帧跳太远
        tick += 1

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_f and state == "title":
                    state = "playing"
                if event.key == pygame.K_j and state == "playing":
                    if player.jump():
                        sounds.play("jump")
                if event.key == pygame.K_r and state in ("win", "lose"):
                    world = World()
                    player = Hamster(220, GROUND_Y)
                    cat = Cat(-30, GROUND_Y)
                    items = ItemManager(world)
                    particles.clear()
                    lives = START_LIVES
                    elapsed = 0.0
                    state = "playing"
                    camera_x = 0.0

        keys = pygame.key.get_pressed()
        running = bool(keys[pygame.K_f])

        if state == "playing":
            elapsed += dt
            # 按住 L 趴下：碰撞盒变矮，可从墙底洞口钻过
            player.set_crouch(bool(keys[pygame.K_l]))
            player.update(dt, running, world)

            # 撞墙：站着会撞到墙的实体部分，晕 1 秒；趴下则安全通过
            if world.wall_hit(player.rect) and player.stun_timer <= 0:
                player.stun()
                sounds.play("bonk")
                particles.burst("bonk", player.rect.centerx, player.rect.centery)
                # 推回到墙前一点，避免晕眩结束后仍卡在墙里反复触发
                hit_wall = next(w for w in world.walls if player.rect.colliderect(w))
                player.rect.right = hit_wall.left - 2

            items.update(dt, player, cat, sounds)
            for kind, ex, ey in items.events:
                particles.burst(kind, ex, ey)
            cat.update(dt, player.rect, world)

            if world.lava_hit(player.rect) or cat.caught(player.rect):
                sounds.play("hurt")
                particles.burst("lava", player.rect.centerx, player.rect.centery)
                lives, state = lose_life(lives)  # 一命制：丢命即结束，按 R 整局重来

            if state == "playing" and world.reached_village(player.rect):
                state = "win"
                particles.burst("win", player.rect.centerx, player.rect.centery - 60)
                sounds.play("win")

        particles.update(dt)

        camera_x = max(0.0, player.rect.centerx - SCREEN_W // 3)
        camera_x = min(camera_x, world.width - SCREEN_W)

        # 镜头抖动：幅度随剩余时间线性衰减，命中猫的瞬间最晃
        shake_x = shake_y = 0
        if items.shake_timer > 0:
            strength = SHAKE_MAGNITUDE * (items.shake_timer / SHAKE_DURATION)
            shake_x = random.uniform(-strength, strength)
            shake_y = random.uniform(-strength, strength)

        scene.fill((135, 206, 235))  # 抖动时露出的边缘填天空色
        world.draw(scene, camera_x, tick, font)
        items.draw(scene, camera_x)
        particles.draw(scene, camera_x)
        blit_entity(scene, cat, camera_x)
        blit_entity(scene, player, camera_x)
        if state == "playing":
            draw_stun(scene, font, player, camera_x)
        screen.blit(scene, (shake_x, shake_y))  # 整幅场景带偏移贴上

        if state == "title":
            draw_title(screen, big_font, font, portrait or player.image, tick)
        else:
            draw_hud(screen, font, player, lives, world, elapsed)
            if state in ("win", "lose"):
                draw_overlay(screen, big_font, font, state, elapsed, player.collected, lives, family_photo)

        pygame.display.flip()


if __name__ == "__main__":
    main()
