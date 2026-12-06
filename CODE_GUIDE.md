# 核心代码讲解 · 鼠鼠归村

这份文档按「答辩时怎么讲」的顺序整理。代码都在 `src/` 下，注释是给你自己看的——老师问到某一段时，你要能用自己的话复述。

---

## 一、先看全局：一帧里发生了什么

`src/main.py` 的 `main()` 是程序入口。整个游戏就是一个 **while 循环**，每秒跑 60 次：

```python
while True:
    dt = min(clock.tick(FPS) / 1000.0, 0.05)   # ① 距上一帧过了多少秒
    for event in pygame.event.get():           # ② 处理事件（F开始、J跳、R重开）
        ...
    keys = pygame.key.get_pressed()            # ③ 长按 F 跑
    running = bool(keys[pygame.K_f])

    if state == "playing":
        elapsed += dt                          # 计时（结算面板用）
        player.update(dt, running, world)      # ④ 先更新仓鼠
        items.update(dt, player, cat, sounds)  # ⑤ 再更新道具
        for kind, ex, ey in items.events:      # ⑥ 把道具事件转成粒子
            particles.burst(kind, ex, ey)
        cat.update(dt, player.rect, world)     # ⑦ 最后更新猫

        if world.lava_hit(player.rect) or cat.caught(player.rect):  # ⑧ 受伤：一命制，直接 lose
            lives, state = lose_life(lives)
        if state == "playing" and world.reached_village(player.rect):  # ⑨ 判定胜利
            ...
    particles.update(dt)                       # ⑩ 粒子逐帧更新
    scene.fill(...)                            # ⑪ 画到离屏画布
    world.draw(...) / items.draw(...) / particles.draw(...)
    screen.blit(scene, (shake_x, shake_y))     # ⑫ 带抖动贴到窗口
    draw_hud(...)                              # ⑬ HUD 固定不抖
    pygame.display.flip()                      # ⑭ 把画好的一帧显示出来
```

**游戏有四个状态（状态机）：**

| 状态 | 含义 | 按什么键 |
|---|---|---|
| `title` | 开场标题画面 | F 开始 |
| `playing` | 正常游玩 | F 跑 / J 跳 |
| `win` | 到达仓鼠村 | R 重开 |
| `lose` | 丢一次命（一命制，熔岩或猫） | R 从头重开整局 |

**你要能讲清楚的四点：**

1. **为什么用 `dt` 而不是每帧固定移动几像素？** 因为 `dt` 是真实经过的秒数，比如 `x += speed * dt`。这样在 60Hz 和 144Hz 显示器上速度一致；切到后台再回来时 `min(..., 0.05)` 防止一帧跳太远。
2. **为什么更新顺序是仓鼠→道具→猫？** 道具要用仓鼠的最新位置判断拾取，猫要用仓鼠的最新位置决定往哪追；顺序反了会出现"慢一帧"的手感。
3. **为什么碰撞判定集中在主循环？** 逻辑判断只写一处，测试时也好单独测 `world.lava_hit()`，不用跑整个窗口。
4. **为什么先画到 `scene` 再贴到 `screen`？** 镜头抖动时整幅场景一起偏移，但 HUD 直接画在 `screen` 上保持稳定，数字不会跟着糊。

---

## 二、核心代码 1：跳跃物理（`src/player.py`）

这是最值得讲的一段，体现"算法深度"。

```python
def jump(self):
    """只有在地面上才能跳，防止空中二段跳。"""
    if not self.on_ground:
        return False
    self.vy = JUMP_SPEED        # -680 像素/秒，负号表示向上
    self.on_ground = False
    return True

def update(self, dt, running, world):
    if self.boost_timer > 0:
        self.boost_timer = max(0.0, self.boost_timer - dt)   # 加速倒计时

    if running:                                  # 按住 F 才前进
        self.rect.x += self.speed * dt
    self.rect.x = max(0, min(self.rect.x, world.width - self.rect.width))

    self.vy += GRAVITY * dt                      # 每帧给竖直速度加重力（1800*dt）
    self.rect.y += self.vy * dt                  # 用速度更新位置

    if self.rect.bottom >= world.ground_y:       # ⑦ 落地检测
        self.rect.bottom = world.ground_y        #   修正到地面，防止陷进去
        self.vy = 0.0                            #   速度清零
        self.on_ground = True                    #   允许再次跳
    else:
        self.on_ground = False
```

**讲解要点：**
- 这是最基础的**欧拉积分**：`速度 += 加速度 × 时间`，`位置 += 速度 × 时间`。
- 跳跃高度 ≈ `JUMP_SPEED² / (2 × GRAVITY)` ≈ 680² / 3600 ≈ 128 像素；起跳到落地约 0.76 秒。熔岩宽度设为 50 像素（远小于跳跃覆盖的水平距离），保证正常跑速能轻松跳过去。
- `on_ground` 是一个**状态标志**，用它防止空中连续按 J 无限跳。
- `boost_timer` 用倒计时而不是布尔值：拾取时设为 3.0，每帧减 `dt`，到 0 自动失效——老师问"道具怎么计时"就这样答。

---

## 三、核心代码 2：AABB 碰撞与终点判定（`src/world.py`）

```python
def lava_hit(self, rect):
    """矩形是否与任意熔岩相交（AABB 碰撞检测）。"""
    return any(rect.colliderect(lava) for lava in self.lavas)

def reached_village(self, rect):
    """是否到达仓鼠村终点。"""
    return rect.right >= self.village_x

def checkpoint_for(self, x):
    """玩家当前位置之前的最近检查点。"""
    passed = [c for c in self.checkpoints if x >= c]
    return max(passed) if passed else 0
```

**讲解要点：**
- **AABB**（Axis-Aligned Bounding Box）就是两个矩形有没有重叠。`pygame.Rect.colliderect()` 帮你做了判断：只要 x 区间和 y 区间都有交集就返回 True。
- 关卡数据全部放在 `config.py` 的 `LAVAS`、`SPEED_ITEMS`、`BANANA_ITEMS` 里，用列表生成实体——这叫**数据驱动**，改关卡不用改逻辑代码。
- 终点判定用 `rect.right >= village_x`：仓鼠的右边缘碰到村子左边缘就算赢。
- 检查点 `(0, 1600, 3150)` 的数据和查找函数仍在，但当前是**一命通关**：丢命即结束，按 R 从起点重来，所以主循环不再用检查点复活。这是后来按需求改的规则，答辩时如实说明即可。

---

## 四、核心代码 3：香蕉投掷（`src/items.py`）

```python
class BananaPeel(pygame.sprite.Sprite):
    GROUND = GROUND_Y - 8

    def __init__(self, x, y=GROUND_Y - 8, throw=False):
        ...
        self.vx = -460.0 if throw else 0.0   # 向左飞（猫在身后）
        self.vy = -260.0 if throw else 0.0   # 先向上抛

    def update(self, dt):
        if self.vx or self.vy:
            self.rect.x += self.vx * dt
            self.rect.y += self.vy * dt
            self.vy += GRAVITY * dt          # 同样受重力，形成抛物线
            if self.rect.bottom >= self.GROUND:
                self.rect.bottom = self.GROUND
                self.vx = self.vy = 0.0      # 落地停住，等待猫踩
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.active = False
```

拾取与命中的联动在 `ItemManager.update()`：

```python
if item.active and item.rect.colliderect(player.rect):   # 捡到香蕉
    item.active = False
    self.peels.append(BananaPeel(player.rect.left - 4, throw=True))

for peel in self.peels:
    peel.update(dt)
    if peel.active and peel.rect.colliderect(cat.rect):   # 砸中猫
        peel.active = False
        cat.slip(SLIP_DURATION)   # 先惨叫打滑 1 秒
        cat.enrage(CAT_ENRAGE_DURATION)  # 再暴走贴身追 4 秒
        sounds.play("scream")     # 惨叫一声
        sounds.play("slip")       # 打滑滑音
        self.shake_timer = SHAKE_DURATION  # 触发镜头抖动
```

**讲解要点：**
- 香蕉皮和跳跃用了**同一套物理**：水平匀速 + 竖直受重力，所以是一条抛物线。
- `active` 标志比我直接删除对象简单：捡到/命中后设为 False，最后一行统一清理，避免遍历列表时删除元素出错。
- 这是三个系统联动的例子：道具 → 猫的状态 → 音效，对应作业"多个功能相互配合"。

---

## 五、核心代码 4：猫的状态（`src/cat.py`）

```python
def slip(self, duration):
    self.slip_timer = max(self.slip_timer, duration)

def enrage(self, duration=CAT_ENRAGE_DURATION):
    self.enraged_timer = max(self.enraged_timer, duration)

@property
def speed(self):
    if self.slip_timer > 0:
        return 0.0                                   # 打滑：停住惨叫
    return self.current_speed

def update(self, dt, player_rect, world):
    if self.slip_timer > 0:                          # 打滑期间只倒计时
        self.slip_timer = max(0.0, self.slip_timer - dt)
        return
    if self.enraged_timer > 0:
        self.enraged_timer = max(0.0, self.enraged_timer - dt)

    gap = player_rect.centerx - self.rect.centerx    # 落后多远
    # 目标距离：平时 190px，暴走时 110px（贴得更紧）
    target = CAT_ENRAGE_GAP if self.enraged_timer > 0 else CAT_FOLLOW_GAP
    speed = CAT_SPEED + (gap - target) * CAT_FOLLOW_GAIN
    self.current_speed = max(CAT_MIN_SPEED, min(speed, CAT_MAX_SPEED))
    self.rect.x += self.current_speed * dt
    self.rect.x = min(self.rect.x, player_rect.centerx - self.rect.width // 2)
```

**讲解要点：**
- 猫有两个**计时器状态**：`slip_timer`（打滑）和 `enraged_timer`（暴走）。打滑优先，打滑时直接 `return`，停在原地惨叫。
- 猫用**弹性跟随（反馈控制）**：速度 = 基准速度 + (实际距离 − 目标距离) × 系数。落后越多跑得越快，追近后自动放慢，所以猫始终在镜头里能看到，又不会瞬间贴脸抓到仓鼠——这比"固定速度 + 单一阈值"更平滑。
- 暴走时把目标距离从 190px 缩到 110px，于是同样距离下猫跑得更快，体现"紧紧追来"。
- `HITBOX = (60, 46)`、`VISUAL = (100, 72)`：画得比判定盒大，用小判定盒避免"图片看着碰到了却没抓到"的错觉。`draw_offset` 在 `main.py` 的 `blit_entity()` 里用来把大图片对齐到小盒子的脚底。

---

## 六、核心代码 5：代码合成音效（`src/audio.py`）

```python
@staticmethod
def _tone(freq, duration, shape="square", volume=0.25):
    n = int(RATE * duration)             # RATE = 22050，采样率
    data = bytearray()
    for i in range(n):
        phase += 2 * math.pi * freq / RATE
        value = 1.0 if math.sin(phase) >= 0 else -1.0   # 方波
        envelope = min(1.0, i / (RATE * 0.008)) * max(0.0, 1.0 - i / n)
        sample = int(128 + 127 * volume * value * envelope)
        data.append(sample)
    return bytes(data)
```

**讲解要点：**
- 用 Python 标准库 `wave` + `math` 直接生成 WAV 字节，再交给 `pygame.mixer.Sound` 播放，**不需要任何音频文件**。
- `envelope` 是淡入淡出，防止声音突然开始/结束产生"啪"的爆音。
- `_slide()` 生成下滑音（猫打滑），`_noise()` 生成噪声（掉熔岩），`_seq()` 把几个音串成胜利旋律。
- 答辩时可以说：这是为了**可复现性**——同学 clone 仓库后不会因为缺少音频文件而跑不起来。

---

## 七、核心代码 6：粒子特效（`src/particles.py`）

```python
def burst(self, kind, x, y):
    palette = PALETTES.get(kind, PALETTES["speed"])
    count = COUNTS.get(kind, COUNTS["speed"])
    for _ in range(count):
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(60, 260)
        self.particles.append(Particle(
            x, y,
            math.cos(angle) * speed,
            math.sin(angle) * speed - 120,   # 略微向上抛
            random.choice(palette),
            random.randint(3, 6),
            random.uniform(0.35, 0.8),       # 寿命只有零点几秒
        ))

def update(self, dt):
    for particle in self.particles:
        particle.update(dt)                  # 位置 += 速度*dt，速度受重力
    self.particles = [p for p in self.particles if p.life > 0]
```

**讲解要点：**
- 每个粒子就是一个带 `x, y, vx, vy, life` 的小数据对象，用 `速度 × dt` 移动、加重力下落、寿命递减，半径随寿命缩小——这是最简单的**粒子系统**模型。
- `ItemManager` 不直接画粒子，而是把本帧发生的事记进 `events` 列表（如 `("speed", x, y)`）；主循环读事件再调 `particles.burst()`。这种"事件驱动"写法让道具模块和特效模块**解耦**，各改各的互不影响。
- 粒子用世界坐标存，画的时候减 `camera_x` 转成屏幕坐标，所以镜头移动时粒子跟着场景走。
- 清理由列表推导式 `[p for p in ... if p.life > 0]` 完成，比在遍历时删除元素安全。

---

## 八、核心代码 7：墙洞趴下与撞晕（`player.py` + `world.py`）

```python
# world.py：墙的实体部分只到洞口顶部，底部 HOLE_H 高度是空的
wall = pygame.Rect(x, GROUND_Y - WALL_H, WALL_W, WALL_H - HOLE_H)

def wall_hit(self, rect):
    return any(rect.colliderect(wall) for wall in self.walls)
```

```python
# player.py：按住 L 把碰撞盒从 46px 压到 26px（洞口高 34px）
def set_crouch(self, crouching):
    if self.crouching == crouching:
        return
    self.crouching = crouching
    bottom = self.rect.bottom                 # 保持脚底位置不变
    self.image = self.crouch_image if crouching else self.stand_image
    self.rect = self.image.get_rect(midbottom=(self.rect.centerx, bottom))
```

```python
# main.py：每帧先设趴下状态，再判定撞墙
player.set_crouch(bool(keys[pygame.K_l]))
player.update(dt, running, world)
if world.wall_hit(player.rect) and player.stun_timer <= 0:
    player.stun()                             # 晕 1 秒，期间 running 被强制 False
    player.rect.right = wall.left - 2         # 推回墙前，避免反复触发
```

**讲解要点：**
- 这是一个很典型的**"用碰撞盒尺寸表达状态"**设计：墙洞高度 34px，站立身高 46px 过不去，趴下 26px 就能过。不需要写特殊的"趴下通过"分支，AABB 碰撞自然处理。
- 墙位置用 `random.Random(WALL_SEED)` 生成：种子固定 → 每次开局布局完全一致。这就是"伪随机"，既让关卡看起来不呆板，又保证同学 clone 后玩到的是同一关（对应可复现评分）。
- 候选位置刻意避开了熔岩和道具区间——否则趴下钻洞时会正好踩进熔岩，测试里专门有一条断言防止以后改关卡时踩坑。
- 撞晕用 `stun_timer` 计时器，和加速、打滑是同一种模式；晕眩期间强制 `running=False`，所以按住 F 也不会动，头顶还有转圈星星提示。

---

## 九、参数表（`src/config.py`）

| 参数 | 值 | 作用 |
|---|---|---|
| `GRAVITY` | 1800 | 重力加速度，决定跳跃弧线 |
| `JUMP_SPEED` | -680 | 起跳速度，决定跳多高 |
| `RUN_SPEED` | 260 | 仓鼠跑速 |
| `BOOST_MULTIPLIER / DURATION` | 1.7 / 3.0s | 加速道具 |
| `CAT_SPEED` | 260 | 猫的基准速度（与仓鼠普通跑速相当） |
| `CAT_FOLLOW_GAP / ENRAGE_GAP` | 190 / 110 | 平时/暴走时保持的跟随距离 |
| `CAT_FOLLOW_GAIN` | 1.6 | 距离误差转成速度修正的弹性系数 |
| `CAT_MAX_SPEED` | 620 | 落后太多时的追赶上限 |
| `SLIP_DURATION` | 1.0s | 猫惨叫打滑时间 |
| `SHAKE_DURATION / MAGNITUDE` | 0.45s / 14px | 香蕉命中时的镜头抖动时长与幅度 |
| `WALL_SEED / WALL_COUNT` | 20261205 / 3 | 墙位置的固定随机种子与数量（本关 3 堵墙） |
| `MIN_WALL_LAVA_GAP` | 200 | 熔岩离任一候选墙位的最小水平间距，保证反应时间 |
| `MIN_LAVA_GAP` | 300 | 相邻熔岩之间的最小净间距，避免连续陷阱 |
| `WALL_SLOTS` | 1480 / 2250 / 2820 / 3700 / 4300 | 候选墙位，熔岩须离这些位置 ≥200px |
| `LAVAS` | 7 段，宽 50 / 70px | 熔岩位置与宽度（长短交替，第 4、6 段加宽，彼此远离、避开墙） |
| `WALL_W / WALL_H / HOLE_H` | 56 / 150 / 34 | 墙宽、墙高、底部洞口高度 |
| `CROUCH_H / CROUCH_SPEED_RATIO` | 26 / 0.75 | 趴下身高与速度倍率 |
| `STUN_DURATION` | 1.0s | 撞墙晕眩时间 |
| `START_LIVES` | 1 | 一命通关：丢一次命即结束，R 重开时重置为此值 |
| `CHECKPOINTS` | 0 / 1600 / 3150 | 检查点数据保留（一命制下不用于复活） |

---

## 十、答辩时可能被问到的问题

**Q：为什么不用类继承做道具？**
A：三个道具行为差别大，用简单的 `Sprite` + `active` 标志更直观，代码量小，适合本课程规模。

**Q：AI 写代码你怎么保证自己懂？**
A：按模块分次生成，每生成一个模块让 AI 用中文解释，我复述关键逻辑；再写 `tests/test_game.py` 用 14 个单元测试验证碰撞、跳跃、计时、道具联动和粒子特效。README 的"AI 使用情况"一节写明了用了哪些场景、我改了什么、怎么验证的。

**Q：同学怎么运行你的项目？**
A：`pip install -r requirements.txt`，然后 `python src/main.py`。图片在 `assets/images/` 里，音效是代码生成的，不需要联网或 API Key。

**Q：如果 `assets/images/` 里的图丢了怎么办？**
A：`src/sprites.py` 的 `load_image()` 返回 None，每个实体都有代码绘制的几何占位图回退，游戏仍然能跑。

---

## 十一、建议你亲自动手改的 3 个地方

1. 把 `config.py` 的 `CAT_SPEED` 改成 260，看看猫会和仓鼠一样快时会发生什么。
2. 给 `BananaPeel.update()` 加上旋转效果（`pygame.transform.rotate`），让飞行更像"扔出去"。
3. 在 `world.py` 的 `draw()` 里多加一段熔岩动画，用 `tick` 做闪烁。

每改一处，跑一次 `python -m unittest discover -s tests -v` 确认没坏。
