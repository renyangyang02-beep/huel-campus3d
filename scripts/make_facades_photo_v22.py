# -*- coding: utf-8 -*-
"""v22: 按实景照片重新校准教学楼/实验楼立面纹理。

配色不是凭感觉，而是从 web/realphotos 对应照片的墙面区域采样得到的中位 RGB：
  文韬楼 dorm2.jpg   深灰砖  (98,101,96)
  文锦楼 dorm3.jpg   中灰砖  (112,116,121)
  知行楼 zhixing.jpg 橙红砖  (177,128,114) —— 另做橙红格栅纹理 facade_lab_red.jpg
原 facade_teach_axis.jpg 为浅灰蓝 (206,207,203)，与实景差距过大，本脚本按实测色重绘。
每张纹理仍为 2 层高(512x512)，与 build_campus_v21.py 的 v_repeat=floors/2 匹配。
"""
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(ROOT, '..', 'output', 'tex'))
W = H = 512
FLOOR = H // 2


def brick_base(draw, base, line):
    """深灰/灰砖墙肌理"""
    draw.rectangle((0, 0, W, H), fill=base)
    for by in range(0, H, 9):
        draw.line((0, by, W, by), fill=line, width=1)
        off = 13 if (by // 9) % 2 else 0
        for bx in range(off, W, 26):
            draw.line((bx, by, bx, by + 9), fill=line, width=1)


def style_axis(base=(101, 104, 99), line=(82, 85, 81), fin=(214, 216, 212)):
    """第一/第二教学楼：深灰砖墙 + 白色竖肋窗框 + 蓝灰玻璃窗（据 dorm2/dorm3 实景）"""
    im = Image.new('RGB', (W, H), base)
    d = ImageDraw.Draw(im)
    brick_base(d, base, line)
    for fl in range(2):
        y0 = fl * FLOOR
        # 层间浅灰混凝土带
        d.rectangle((0, y0, W, y0 + 12), fill=(150, 152, 149))
        d.line((0, y0 + 12, W, y0 + 12), fill=(120, 122, 119), width=2)
        d.rectangle((0, y0 + 226, W, y0 + 238), fill=(138, 140, 137))
        # 6 开间窗：深蓝灰玻璃 + 白色窗框
        for bay in range(6):
            bx = 8 + bay * 85
            d.rectangle((bx, y0 + 28, bx + 75, y0 + 222), fill=fin)          # 白框
            d.rectangle((bx + 5, y0 + 33, bx + 70, y0 + 217), fill=(58, 84, 104))  # 玻璃
            for yy in range(y0 + 33, y0 + 217, 6):
                t = (yy - (y0 + 33)) / 184.0
                c = (int(84 - 30 * t), int(112 - 32 * t), int(132 - 30 * t))
                d.line((bx + 5, yy, bx + 70, yy), fill=c, width=6)
            # 白色竖窗棂 + 横梃
            d.line((bx + 37, y0 + 33, bx + 37, y0 + 217), fill=fin, width=4)
            d.line((bx + 5, y0 + 125, bx + 70, y0 + 125), fill=fin, width=4)
        # 贯穿立面的密集白色竖肋（财大教学楼标志）
        for gx in range(0, W, 17):
            shade = fin if (gx // 17) % 2 == 0 else (198, 200, 196)
            d.rectangle((gx, y0 + 12, gx + 4, y0 + 226), fill=shade)
        # 空调外机（实景可见）
        for bx in (74, 336):
            d.rectangle((bx, y0 + 210, bx + 18, y0 + 226), fill=(190, 190, 184))
            d.rectangle((bx + 2, y0 + 212, bx + 16, y0 + 224), fill=(160, 160, 154))
    return ImageEnhance.Contrast(im).enhance(1.05).filter(ImageFilter.UnsharpMask(1, 55, 2))


def style_lab_red():
    """知行楼：橙红格栅立面 + 灰砖塔楼（据 zhixing.jpg 实测橙红 177,128,114）"""
    im = Image.new('RGB', (W, H), (177, 128, 114))
    d = ImageDraw.Draw(im)
    for fl in range(2):
        y0 = fl * FLOOR
        d.rectangle((0, y0, W, y0 + 10), fill=(150, 103, 91))
        # 橙红竖向格栅（宽肋）+ 内嵌窄窗
        for bay in range(11):
            bx = 10 + bay * 46
            d.rectangle((bx, y0 + 18, bx + 30, y0 + 220), fill=(188, 139, 124))
            d.rectangle((bx + 34, y0 + 30, bx + 43, y0 + 205), fill=(48, 62, 74))  # 窄窗
            d.rectangle((bx, y0 + 18, bx + 30, y0 + 24), fill=(160, 112, 99))
    return ImageEnhance.Contrast(im).enhance(1.04).filter(ImageFilter.UnsharpMask(1, 50, 2))


# 备份原纹理（仅一次）
orig = os.path.join(OUT, 'facade_teach_axis.jpg')
if os.path.exists(orig) and not os.path.exists(os.path.join(OUT, 'facade_teach_axis_v21_orig.jpg')):
    import shutil
    shutil.copyfile(orig, os.path.join(OUT, 'facade_teach_axis_v21_orig.jpg'))

style_axis().save(os.path.join(OUT, 'facade_teach_axis.jpg'), quality=94)
style_axis(base=(116, 120, 125), line=(96, 100, 105)).save(os.path.join(OUT, 'facade_teach_gray.jpg'), quality=94)
style_lab_red().save(os.path.join(OUT, 'facade_lab_red.jpg'), quality=94)

prev = Image.new('RGB', (1536, 512), 'white')
for i, f in enumerate(['facade_teach_axis.jpg', 'facade_teach_gray.jpg', 'facade_lab_red.jpg']):
    prev.paste(Image.open(os.path.join(OUT, f)), (i * 512, 0))
prev.save(os.path.join(OUT, 'facade_teach_v22_preview.png'))
print('saved facades v22 (photo-calibrated colors)')
