"""核心逻辑单元测试：python -m unittest discover -s tests -v"""

import os
import sys
import unittest

import pygame

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from cat import Cat
from config import (
    BOOST_MULTIPLIER, CAT_SPEED, CAT_FOLLOW_GAP, GROUND_Y, RUN_SPEED,
    CROUCH_H, HOLE_H, STUN_DURATION, WALL_SLOTS, WALL_W, LAVAS,
    MIN_WALL_LAVA_GAP, MIN_LAVA_GAP, WALL_COUNT,
)
from items import BananaPeel, ItemManager
from main import lose_life
from particles import ParticleSystem
from player import Hamster
from world import World


class DummySounds:
    """测试时不需要真实音效，记录播放过的音效名供断言。"""

    def __init__(self):
        self.played = []

    def play(self, name):
        self.played.append(name)


class GameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_lava_collision(self):
        world = World()
        lava = world.lavas[0]
        inside = pygame.Rect(lava.x + 5, lava.y, 10, 10)
        outside = pygame.Rect(lava.x - 100, lava.y, 10, 10)  # 熔岩左侧的空地
        self.assertTrue(world.lava_hit(inside))
        self.assertFalse(world.lava_hit(outside))

    def test_jump_and_gravity(self):
        world = World()
        hamster = Hamster(500, GROUND_Y)
        start_y = hamster.rect.y
        self.assertTrue(hamster.jump())
        self.assertFalse(hamster.jump())          # 空中不能二段跳
        for _ in range(8):
            hamster.update(1 / 60, False, world)
        self.assertLess(hamster.rect.y, start_y)  # 确实跳起来了
        for _ in range(150):
            hamster.update(1 / 60, False, world)
        self.assertEqual(hamster.rect.bottom, GROUND_Y)  # 最终落回地面
        self.assertTrue(hamster.on_ground)

    def test_boost_timer(self):
        world = World()
        hamster = Hamster(500, GROUND_Y)
        hamster.activate_boost()
        self.assertAlmostEqual(hamster.speed, RUN_SPEED * BOOST_MULTIPLIER)
        for _ in range(181):
            hamster.update(1 / 60, False, world)
        self.assertEqual(hamster.boost_timer, 0.0)        # 3 秒后到期
        self.assertAlmostEqual(hamster.speed, RUN_SPEED)  # 速度恢复

    def test_banana_makes_cat_slip(self):
        world = World()
        cat = Cat(20, GROUND_Y)
        hamster = Hamster(2000, GROUND_Y)   # 离香蕉道具很远，避免误触发
        items = ItemManager(world)
        items.peels.append(BananaPeel(cat.rect.centerx))
        items.update(1 / 60, hamster, cat, DummySounds())
        self.assertGreater(cat.slip_timer, 0.0)
        self.assertEqual(cat.speed, 0.0)     # 打滑期间速度为 0
        cat.update(2.1, hamster.rect, world)  # 打滑结束
        cat.update(1 / 60, hamster.rect, world)  # 下一帧重新开始追
        self.assertEqual(cat.slip_timer, 0.0)
        self.assertGreater(cat.current_speed, CAT_SPEED)  # 打滑后恢复追击

    def test_reached_village(self):
        world = World()
        at_goal = pygame.Rect(world.village_x, GROUND_Y - 40, 20, 40)
        not_yet = pygame.Rect(world.village_x - 100, GROUND_Y - 40, 20, 40)
        self.assertTrue(world.reached_village(at_goal))
        self.assertFalse(world.reached_village(not_yet))

    def test_run_input(self):
        world = World()
        hamster = Hamster(500, GROUND_Y)
        x0 = hamster.rect.x
        hamster.update(1 / 60, False, world)
        self.assertEqual(hamster.rect.x, x0)                 # 不按 F 不前进
        hamster.update(1 / 60, True, world)
        self.assertGreater(hamster.rect.x, x0)               # 按住 F 前进

    def test_thrown_banana_slip_then_enrage(self):
        world = World()
        cat = Cat(900, GROUND_Y)
        hamster = Hamster(1000, GROUND_Y)
        items = ItemManager(world)
        sounds = DummySounds()
        items.peels.append(BananaPeel(960, throw=True))
        shook = False
        for _ in range(60):
            items.update(1 / 60, hamster, cat, sounds)
            if items.shake_timer > 0:
                shook = True
        self.assertGreater(cat.slip_timer, 0.0)   # 香蕉砸中猫
        self.assertEqual(cat.speed, 0.0)          # 先打滑
        self.assertIn("scream", sounds.played)    # 惨叫音效被触发
        self.assertIn("slip", sounds.played)      # 打滑音效被触发
        self.assertTrue(shook)                    # 命中瞬间触发过镜头抖动
        cat.update(2.1, hamster.rect, world)  # 打滑结束
        cat.update(1 / 60, hamster.rect, world)  # 下一帧重新开始追
        self.assertGreater(cat.enraged_timer, 0.0)  # 之后进入暴走
        self.assertGreater(cat.speed, 0.0)         # 恢复追击（不再停在原地）

    def test_shake_fades_out(self):
        """镜头抖动会在持续时间后归零。"""
        world = World()
        items = ItemManager(world)
        items.shake_timer = 0.45
        hamster = Hamster(2000, GROUND_Y)
        cat = Cat(20, GROUND_Y)
        for _ in range(30):
            items.update(1 / 60, hamster, cat)
        self.assertEqual(items.shake_timer, 0.0)

    def test_enrage_chases_tighter(self):
        """同样距离下，暴走状态的猫比平时追得更快。"""
        world = World()
        hamster = Hamster(2000, GROUND_Y)
        normal = Cat(1700, GROUND_Y)   # 约 290px，未触及速度上限
        enraged = Cat(1700, GROUND_Y)
        enraged.enrage()
        normal.update(1 / 60, hamster.rect, world)
        enraged.update(1 / 60, hamster.rect, world)
        self.assertGreater(enraged.current_speed, normal.current_speed)

    def test_cat_stays_visible(self):
        """猫落后太多时会加速追回到画面内，而不是永远消失。"""
        world = World()
        hamster = Hamster(2000, GROUND_Y)
        cat = Cat(200, GROUND_Y)          # 落后约 1800 像素
        for _ in range(10):
            cat.update(1 / 60, hamster.rect, world)
        self.assertGreater(cat.current_speed, CAT_SPEED)  # 以高速追赶
        for _ in range(170):              # 共约 3 秒
            cat.update(1 / 60, hamster.rect, world)
        gap = hamster.rect.centerx - cat.rect.centerx
        self.assertLess(gap, 640)         # 追进镜头可见范围

    def test_cat_keeps_follow_distance(self):
        """仓鼠持续跑时，猫保持在其身后一段距离，不越过也不瞬间抓到。"""
        world = World()
        hamster = Hamster(2000, GROUND_Y)
        cat = Cat(1810, GROUND_Y)
        for _ in range(120):              # 仓鼠以普通速度跑 2 秒
            hamster.rect.x += int(RUN_SPEED / 60)
            cat.update(1 / 60, hamster.rect, world)
        gap = hamster.rect.centerx - cat.rect.centerx
        self.assertGreater(gap, 0)                      # 不越过仓鼠
        self.assertLess(gap, CAT_FOLLOW_GAP + 40)       # 跟在身后合适距离内

    def test_particles_burst_and_fade(self):
        """粒子在事件处生成，寿命到期后自动清理。"""
        particles = ParticleSystem()
        particles.burst("speed", 500, 300)
        self.assertGreater(len(particles.particles), 0)
        for _ in range(60):
            particles.update(1 / 60)
        self.assertEqual(len(particles.particles), 0)

    def test_item_events_for_particles(self):
        """捡到加速与香蕉命中会发出粒子事件。"""
        world = World()
        hamster = Hamster(world.speed_items[0], GROUND_Y)
        items = ItemManager(world)
        items.update(1 / 60, hamster, Cat(20, GROUND_Y))
        kinds = [e[0] for e in items.events]
        self.assertIn("speed", kinds)

    def test_checkpoint_lookup(self):
        world = World()
        self.assertEqual(world.checkpoint_for(1700), 1600)
        self.assertEqual(world.checkpoint_for(3200), 3150)

    def test_one_life_loss_ends_game(self):
        """一命制：丢一次命立即进入失败状态，生命不会降到负数。"""
        self.assertEqual(lose_life(1), (0, "lose"))   # 唯一一条命丢掉即结束
        self.assertEqual(lose_life(0), (0, "lose"))  # 不会变成 -1

    def test_wall_layout_is_reproducible(self):
        """墙位置由固定种子生成：看起来随机，但两次开局完全一致。"""
        self.assertEqual([w.x for w in World().walls], [w.x for w in World().walls])
        self.assertEqual(len(World().walls), WALL_COUNT)  # 关卡只有 3 堵墙
        # 墙不能与熔岩重叠，否则趴下钻洞时会踩进熔岩
        world = World()
        for wall in world.walls:
            for lava in world.lavas:
                self.assertFalse(wall.colliderect(lava))

    def test_lavas_are_short_and_clear_of_walls(self):
        """熔岩宽度 50~70、长短交替，且与任何候选墙位都留出足够的反应距离。"""
        widths = [width for _, width in LAVAS]
        self.assertLessEqual(max(widths), 70)     # 最长仍能跳过（跳跃水平覆盖约 198px）
        self.assertEqual(min(widths), 50)         # 保留短熔岩，形成难度节奏
        self.assertIn(70, widths)                 # 有几段加宽的熔岩
        for lava_x, lava_w in LAVAS:
            lava_end = lava_x + lava_w
            for slot in WALL_SLOTS:
                slot_end = slot + WALL_W
                # 两矩形在 x 轴上的间距：熔岩在墙左侧或右侧
                gap = max(slot - lava_end, lava_x - slot_end)
                self.assertGreaterEqual(
                    gap, MIN_WALL_LAVA_GAP, f"熔岩 {lava_x} 离墙位 {slot} 太近"
                )
        # 相邻熔岩之间也要留出足够间隔，避免跳完一个立刻撞上下一个
        for (ax, aw), (bx, _) in zip(LAVAS, LAVAS[1:]):
            gap = bx - (ax + aw)
            self.assertGreaterEqual(gap, MIN_LAVA_GAP, f"熔岩 {ax} 与 {bx} 太近")

    def test_standing_hits_wall_but_crouch_passes(self):
        """站着撞墙实体，趴下变矮后从底部洞口安全通过。"""
        world = World()
        wall = world.walls[0]
        standing = pygame.Rect(wall.x + 10, GROUND_Y - 46, 46, 46)
        crouching = pygame.Rect(wall.x + 10, GROUND_Y - int(CROUCH_H), 64, int(CROUCH_H))
        self.assertLess(CROUCH_H, HOLE_H)        # 趴下身高必须低于洞口
        self.assertTrue(world.wall_hit(standing))
        self.assertFalse(world.wall_hit(crouching))

    def test_crouch_changes_hitbox_and_speed(self):
        """按住 L 后碰撞盒变矮、速度略降，脚底位置不变。"""
        hamster = Hamster(500, GROUND_Y)
        bottom = hamster.rect.bottom
        hamster.set_crouch(True)
        self.assertTrue(hamster.crouching)
        self.assertEqual(hamster.rect.height, int(CROUCH_H))
        self.assertEqual(hamster.rect.bottom, bottom)
        self.assertLess(hamster.speed, RUN_SPEED)
        hamster.set_crouch(False)
        self.assertEqual(hamster.rect.height, 46)

    def test_stun_stops_movement_and_recovers(self):
        """撞墙晕眩 1 秒：期间按 F 不动，之后恢复移动。"""
        world = World()
        hamster = Hamster(500, GROUND_Y)
        hamster.stun()
        self.assertAlmostEqual(hamster.stun_timer, STUN_DURATION)
        self.assertFalse(hamster.jump())         # 晕眩时不能跳
        x0 = hamster.rect.x
        for _ in range(30):
            hamster.update(1 / 60, True, world)
        self.assertAlmostEqual(hamster.rect.x, x0, delta=1)  # 晕眩期间不动
        for _ in range(40):
            hamster.update(1 / 60, True, world)
        self.assertEqual(hamster.stun_timer, 0.0)
        self.assertGreater(hamster.rect.x, x0)   # 清醒后恢复奔跑


if __name__ == "__main__":
    unittest.main()
