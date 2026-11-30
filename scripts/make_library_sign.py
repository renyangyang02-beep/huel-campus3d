"""生成建筑题字招牌透明贴图（郑东校区）。

依据官方图库与本地实景照片：
- 图书馆 g_library_cm56cead3d39.jpg：深色行楷「图书馆」落在门廊浅色石材额枋上
- 第二食堂 gate_close.jpg：竖排白字「第二食堂」+ 正中绿底「知味轩餐厅」
- 第三食堂 canteen2.jpg：竖排白字「第三食堂」+ 楼顶红字「河南财经政法大学第三餐厅」
- 南门 south_gate.jpg：校名石上「河南财经政法大学」书法字

全部输出带 alpha 的 PNG，供 three.js 贴在模型对应立面。字体用系统楷体/黑体近似。
"""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(BASE, 'output', 'tex')
os.makedirs(OUTDIR, exist_ok=True)

S = 4  # 超采样倍率
KAI = 'C:/Windows/Fonts/simkai.ttf'
HEI = 'C:/Windows/Fonts/simhei.ttf'
FANG = 'C:/Windows/Fonts/simfang.ttf'
CAND = [p for p in (KAI, FANG, HEI) if os.path.exists(p)]
KAI_FONT = CAND[0] if CAND else None
HEI_FONT = HEI if os.path.exists(HEI) else CAND[-1]


def font(path, size):
    return ImageFont.truetype(path, int(size * S))


def save_horizontal(name, text, w, h, size, color, font_path, board=None):
    """横排文字；board=(rgb, radius) 时先画底板，用于绿底餐厅招牌。"""
    img = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if board:
        rgb, pad = board
        d.rounded_rectangle([pad * S, pad * S, w * S - pad * S, h * S - pad * S],
                            radius=int(14 * S), fill=rgb + (255,))
    f = font(font_path, size)
    bbox = d.textbbox((0, 0), text, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (w * S - tw) / 2 - bbox[0]
    y = (h * S - th) / 2 - bbox[1]
    d.text((x, y), text, font=f, fill=color)
    img = img.resize((w, h), Image.LANCZOS)
    p = os.path.join(OUTDIR, name)
    img.save(p)
    print('saved', name, img.size)


def save_vertical(name, text, w, h, size, color, font_path):
    """竖排文字：逐字垂直排列，整体居中。"""
    img = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(font_path, size)
    chars = list(text)
    # 单字最大尺寸
    widths = [d.textbbox((0, 0), c, font=f)[2] for c in chars]
    total = sum(widths)
    y = (h * S - total) / 2
    for c, cw in zip(chars, widths):
        bbox = d.textbbox((0, 0), c, font=f)
        x = (w * S - cw) / 2 - bbox[0]
        d.text((x, y - bbox[1]), c, font=f, fill=color)
        y += cw
    img = img.resize((w, h), Image.LANCZOS)
    p = os.path.join(OUTDIR, name)
    img.save(p)
    print('saved', name, img.size)


# 图书馆门廊额枋：深墨灰绿行楷
save_horizontal('sign_library.png', '图书馆', 1200, 200, 150, (46, 58, 54, 255), KAI_FONT)

# 第二食堂：竖排白字 + 绿底招牌（绿底白字，照片里是绿底牌）
save_vertical('sign_canteen2_vertical.png', '第二食堂', 260, 900, 190, (250, 250, 248, 255), KAI_FONT)
save_horizontal('sign_canteen2_board.png', '知味轩餐厅', 900, 220, 120, (255, 255, 255, 255), HEI_FONT,
                board=((16, 124, 74), 10 * S // S))

# 第三食堂：竖排白字 + 楼顶红字校名
save_vertical('sign_canteen3_vertical.png', '第三食堂', 260, 900, 190, (250, 250, 248, 255), KAI_FONT)
save_horizontal('sign_canteen3_top.png', '河南财经政法大学第三餐厅', 1600, 200, 120, (176, 42, 38, 255), KAI_FONT)

# 南门校名石：深色书法字（贴白色门楼墙，需更深以保对比）
save_horizontal('sign_gate_s.png', '河南财经政法大学', 1600, 260, 165, (24, 28, 26, 255), KAI_FONT)
