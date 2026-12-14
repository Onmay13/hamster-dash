# 鼠鼠归村 · Hamster Go Home

一只萌萌的小仓鼠被恶猫追赶，长按 **F** 向前跑、按 **J** 跳跃、**按住 L 趴下钻过墙底洞口**（站着撞墙会晕 1 秒），躲开熔岩陷阱、捡加速道具、把香蕉皮砸向猫，直到跑到仓鼠村就获胜！

## 主要功能

- `src/main.py`：游戏主循环、开场标题画面、结算面板、状态机、输入映射、计分、生命与胜负状态
- `src/player.py`：仓鼠移动、重力跳跃、加速状态、趴下（L 键）、撞墙晕眩
- `src/world.py`：固定关卡数据、熔岩（宽 50~70px，长短交替，彼此至少隔 300px，离所有候选墙位至少 200px）、3 堵带洞的墙（固定种子伪随机摆放）、地面、仓鼠村终点、碰撞判定
- `src/cat.py`：猫以"弹性跟随"持续追击，始终保持在镜头可见范围内；踩香蕉皮后惨叫打滑 1 秒，随后暴走贴身追 4 秒
- `src/items.py`：加速道具；捡到香蕉后把它扔向猫，命中后猫惨叫滑倒并触发镜头抖动
- `src/particles.py`：粒子特效（捡道具、砸中猫、受伤、胜利时的星星与火花）
- `src/audio.py`：用 Python 代码合成音效，不依赖音频文件
- `src/sprites.py`：从 `assets/images/` 加载图片素材，找不到时回退到代码绘制的占位图

## 使用方法


1. 安装 Python 3.9 ~ 3.13（**不要装 3.14**，pygame 暂不支持）
2. 在项目文件夹空白处按住 Shift + 右键 → "在此处打开 PowerShell 窗口"，运行：
   ```bash
   git clone https://github.com/Onmay13/hamster-dash.git
   cd hamster-dash
   ```
   （没有 git 的话，也可以直接点 GitHub 页面绿色 `Code` → `Download ZIP` 下载解压）
3. Windows 用户双击 `run_game.bat` 即可开始玩（F 跑 / J 跳 / L 趴下 / R 重开）
4. 想验证测试：在 `hamster-dash` 文件夹里打开 PowerShell，运行
   ```bash
   pip install -r requirements.txt
   python -m unittest discover -s tests -v
   ```
   看到 `Ran 20 tests ... OK` 就说明复现成功

测试覆盖（20 项）：熔岩碰撞、重力跳跃、加速计时、香蕉皮打滑与惨叫音效、投掷香蕉后暴走追击与镜头抖动、抖动衰减、暴走追得更紧、猫落后后追回画面内、猫保持跟随距离不越过仓鼠、粒子爆发与消亡、道具事件触发、终点判定、输入映射、检查点查找、**丢一次命即失败（一命制）**、墙位置可复现且不与熔岩重叠、熔岩宽度与墙间距约束、站立撞墙/趴下通过、趴下碰撞盒与速度变化、晕眩停止移动并恢复。
