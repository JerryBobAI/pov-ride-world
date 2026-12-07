#!/usr/bin/env python3
"""OTHERWORLD RIDE 封面三件套:从游戏实机高清帧出 CrazyGames 三件套(管线同构 die-daily/make_covers.py)。

素材源(2026-12-01 用户裁决:猩红庭园双宠帧替代金拱隧道帧;probes/shots/cover-scan/hd3/):
  横版 ← s35-1.png(粉猪+橙鹦鹉双宠同框+橙拱+Trick toast,3200x1800)
  竖/方 ← s35-3.png(粉猪+大拱完整+Waterfall toast,3200x1800)
英文 UI 帧(locale 默认 en-US,dsf2.5);宠物经 _dbg.ci.pet 锚点枚举+setS 对齐自然上车。

裁窗几何(2026-12-01 用户反馈「左右的宠物都要完整」后实测原图坐标):
  双宠 bbox = 粉猪 x 835-1065 / 橙鹦鹉 x 2090-2330(跨 1490,坐在后视镜杆上);
  顶部 UI = 左上标题 x≤620 / 中央 FREE RIDE pill y≤62 / 右上计数器 x≥2790;
  底部键位提示 y≥1685。
  横版:16:9 全高窗(194-2807),天然含双宠,T=210(窗口含左上标题)。
  竖/方:2:3 与 1:1 全幅窗物理装不下 1490 宠物跨度 → 共用 1576 方窗 x 797-2373
  (横向跨双宠各留 ~40px,且避开左上标题与右上计数器 → 顶带收窄 T=104 只清中央 pill,pill 实测底缘 y≈95);
  方版直出;竖版方窗置底,顶部 400px = 窗口顶带(纯天空区)垂直镜像+强模糊延展,标题落延展区。

产出:
  cover-1920x1080.png  横版:场景 + 左上标题白字黑描边
  cover-800x1200.png   竖版:天空延展(标题)/ 方窗场景(双宠完整)
  cover-800x800.png    方版:方窗场景(双宠完整)+ 标题叠印顶部
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os

HERE = os.path.dirname(os.path.abspath(__file__))
HD = "/Users/baoxiehao/Workspace/Creation/pov-ride-world/probes/shots/cover-scan/hd3"
LAND_FRAME = os.path.join(HD, "s35-1.png")   # 横版源:双宠+拱门+Trick toast
PORT_FRAME = os.path.join(HD, "s35-3.png")   # 竖/方源:大拱完整+粉猪
LAND_SX = 1500                                # s35-1 拱门中心(原图 x)
PET_MID = 1585                                # 双宠跨 835-2330 的中点(s35-3)

INK = (26, 14, 10)          # 猩红庭园暖暗色(贴游戏暗部,替换旧夜色蓝黑)
WHITE = (255, 255, 255)
FONT_PATH = "/System/Library/Fonts/Menlo.ttc"
BOLD_INDEX = 1              # Menlo.ttc: 0=Regular 1=Bold

T, B = 210, 120             # 横版文字带(左上标题+FREE RIDE pill / 底部键位提示行)


def font(size):
    return ImageFont.truetype(FONT_PATH, size, index=BOLD_INDEX)


def spaced_text(draw, xy, text, f, fill, tracking=0, anchor_center=False, stroke_width=0, stroke_fill=None):
    """逐字符绘制模拟 letterSpacing(游戏 UI 宽字距)。"""
    widths = [draw.textbbox((0, 0), ch, font=f)[2] - draw.textbbox((0, 0), ch, font=f)[0] or f.size * 0.6 for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x, y = xy
    if anchor_center:
        x -= total / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=f, fill=fill, stroke_width=stroke_width, stroke_fill=stroke_fill)
        x += w + tracking
    return total


LAND = Image.open(LAND_FRAME).convert("RGB")
PORT = Image.open(PORT_FRAME).convert("RGB")

# ---- 1920x1080 横版:16:9 裁窗对准主体 + 左上标题白字黑描边 ----
land_src = LAND.crop((0, T, LAND.size[0], LAND.size[1] - B))       # 3200x1470
cw = int(land_src.size[1] * 16 / 9)
left = max(0, min(LAND.size[0] - cw, LAND_SX - cw // 2))
land = land_src.crop((left, 0, left + cw, land_src.size[1])).resize((1920, 1080), Image.LANCZOS)
d = ImageDraw.Draw(land)
spaced_text(d, (44, 46), "OTHERWORLD RIDE", font(72), WHITE, tracking=6, stroke_width=9, stroke_fill=INK)
land.save(os.path.join(HERE, "cover-1920x1080.png"))
print("cover-1920x1080.png", land.size)

# ---- 竖/方共用方窗:1576x1576(横向跨双宠,顶带只清中央 pill) ----
# pill 实测 y 25-140 且压在拱顶(y≈158)上方,顶带不能加深到 150(会切拱顶)→
# 窗顶留 y=104,残留的 pill 底缘(y 104-140)逐列用下方干净天空带(y 144-148)拉伸覆盖
PT, PB = 104, 120
pw = PORT.size[1] - PT - PB                     # 1576
pleft = PET_MID - pw // 2                       # 797
win = PORT.crop((pleft, PT, pleft + pw, PORT.size[1] - PB))        # 1576x1576
PX0, PX1, PROW = 560, 1056, 42                  # pill x 1370-1830 → win 坐标 573-1033(留边)
patch = win.crop((PX0, PROW, PX1, PROW + 4)).resize((PX1 - PX0, PROW), Image.LANCZOS)
win.paste(patch, (PX0, 0))

# ---- 800x800 方版:方窗直出 + 标题叠印顶部 ----
s = win.resize((800, 800), Image.LANCZOS)
ds = ImageDraw.Draw(s)
spaced_text(ds, (400, 86), "OTHERWORLD", font(64), WHITE, tracking=5, anchor_center=True, stroke_width=7, stroke_fill=INK)
spaced_text(ds, (400, 176), "RIDE", font(64), WHITE, tracking=8, anchor_center=True, stroke_width=7, stroke_fill=INK)
s.save(os.path.join(HERE, "cover-800x800.png"))
print("cover-800x800.png", s.size)

# ---- 800x1200 竖版:方窗置底;顶部 400px = 窗顶纯天空带镜像+强模糊延展 + 标题 ----
v = Image.new("RGB", (800, 1200))
ext = (win.crop((0, 0, pw, 420))
       .resize((800, 400), Image.LANCZOS)
       .transpose(Image.FLIP_TOP_BOTTOM)
       .filter(ImageFilter.GaussianBlur(14)))
v.paste(ext, (0, 0))
v.paste(win.resize((800, 800), Image.LANCZOS), (0, 400))
dv = ImageDraw.Draw(v)
spaced_text(dv, (400, 150), "OTHERWORLD", font(76), WHITE, tracking=6, anchor_center=True, stroke_width=8, stroke_fill=INK)
spaced_text(dv, (400, 262), "RIDE", font(76), WHITE, tracking=10, anchor_center=True, stroke_width=8, stroke_fill=INK)
v.save(os.path.join(HERE, "cover-800x1200.png"))
print("cover-800x1200.png", v.size)
