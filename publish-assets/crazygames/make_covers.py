#!/usr/bin/env python3
"""OTHERWORLD RIDE 封面三件套:从 itch 截图帧出 CrazyGames 三件套(管线同构 die-daily/make_covers.py)。

素材源:../itch/screenshots/01-sky-whale.png(Sea of Isles 鲸岛穿环帧,3200x1800)
裁切纪律:CG 封面禁标题以外文字——裁掉帧内顶部 FREE RIDE pill/左上场景名(顶 140px)与
底部按键提示行(底 120px);仪表盘表盘数字属游戏 UI 截图内容(die-daily 章先例)保留。

产出:
  cover-1920x1080.png  横版:场景 + 左上标题白字黑描边
  cover-800x1200.png   竖版:上黑底标题 / 下场景(裁窗主体=金环中心)
  cover-800x800.png    方版:上黑底标题 / 下场景
"""
from PIL import Image, ImageDraw, ImageFont
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FRAME = os.path.join(HERE, "frames", "cover-titan-works-3200x1800.png")   # 2026-11-29 用户裁决:金拱隧道(带金币+道具)替代鲸岛帧

INK = (10, 12, 18)          # 夜色路面深蓝黑(贴游戏暗部)
WHITE = (255, 255, 255)
FONT_PATH = "/System/Library/Fonts/Menlo.ttc"
BOLD_INDEX = 1              # Menlo.ttc: 0=Regular 1=Bold

SRC = Image.open(FRAME).convert("RGB")
W, H = SRC.size             # 3200x1800
T, B = 140, 120             # 顶部文字带(FREE RIDE/场景名) / 底部按键提示行+左下天气 pill
SUBJECT_X = 1600            # 金拱隧道中心(构图对称主体),原图坐标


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


def strip_bands(subject_x):
    """裁掉顶/底文字带 → 返回(图, 新坐标系主体 x)。"""
    img = SRC.crop((0, T, W, H - B))
    return img, subject_x


def crop_center(img, target_ratio, subject_x):
    """按目标宽高比裁满高度,窗口中心对准主体。"""
    w, h = img.size
    cw = int(h * target_ratio)
    left = max(0, min(w - cw, subject_x - cw // 2))
    return img.crop((left, 0, left + cw, h))


BANDS, SX = strip_bands(SUBJECT_X)   # 3200x1540,主体 x=1440

# ---- 1920x1080 横版:16:9 裁窗对准主体 + 左上标题白字黑描边 ----
land = crop_center(BANDS, 16 / 9, SX).resize((1920, 1080), Image.LANCZOS)
d = ImageDraw.Draw(land)
spaced_text(d, (44, 46), "OTHERWORLD RIDE", font(72), WHITE, tracking=6, stroke_width=9, stroke_fill=INK)
land.save(os.path.join(HERE, "cover-1920x1080.png"))
print("cover-1920x1080.png", land.size)

# ---- 800x1200 竖版:上黑底标题 / 下场景(800:720 窗) ----
v = Image.new("RGB", (800, 1200), INK)
dv = ImageDraw.Draw(v)
spaced_text(dv, (400, 190), "OTHERWORLD", font(76), WHITE, tracking=6, anchor_center=True)
spaced_text(dv, (400, 300), "RIDE", font(76), WHITE, tracking=10, anchor_center=True)
scene_v = crop_center(BANDS, 800 / 720, SX).resize((800, 720), Image.LANCZOS)
v.paste(scene_v, (0, 480))
v.save(os.path.join(HERE, "cover-800x1200.png"))
print("cover-800x1200.png", v.size)

# ---- 800x800 方版:上黑底标题 / 下场景(800:580 窗) ----
s = Image.new("RGB", (800, 800), INK)
ds = ImageDraw.Draw(s)
spaced_text(ds, (400, 78), "OTHERWORLD", font(58), WHITE, tracking=5, anchor_center=True)
spaced_text(ds, (400, 152), "RIDE", font(58), WHITE, tracking=8, anchor_center=True)
scene_s = crop_center(BANDS, 800 / 580, SX).resize((800, 580), Image.LANCZOS)
s.paste(scene_s, (0, 220))
s.save(os.path.join(HERE, "cover-800x800.png"))
print("cover-800x800.png", s.size)
