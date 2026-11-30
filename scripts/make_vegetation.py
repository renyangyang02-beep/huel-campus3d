# -*- coding: utf-8 -*-
"""从真实卫星影像自动检测树冠位置，生成 3D 植被数据。

原理：
  - 卫星图 sat_ground.jpg 与建筑世界坐标已配准（LIB=(531,861), RES17）
  - 树冠 = 局部绿色像素团块；用颜色阈值(绿>红、绿>蓝且饱和)筛出
  - 排除建筑轮廓内、排除操场/篮球场/道路等灰色大面积铺装
  - 在非极大值抑制(NMS)后按密度采样，控制总棵数，兼顾性能

输出: output/vegetation.json  [{x,y,h,r,seed}, ...]  世界坐标(m)
用法: python scripts/make_vegetation.py [目标棵数, 默认700]
"""
import json, math, os, sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(ROOT, '..', 'output'))
WEB = os.path.abspath(os.path.join(ROOT, '..', 'web'))
IMG = os.path.join(WEB, 'sat_ground.jpg')

LAT0 = 34.7837
RES17 = 156543.03392 * math.cos(math.radians(LAT0)) / (2 ** 17)
LIB_PX, LIB_PY = 531, 861          # 图书馆中心在 sat_ground.jpg 的像素位置
IMG_W, IMG_H = 1223, 1356

TARGET = int(sys.argv[1]) if len(sys.argv) > 1 else 700

def px_to_xy(px, py):
    return ((px - LIB_PX) * RES17, (LIB_PY - py) * RES17)

arr = np.asarray(Image.open(IMG).convert('RGB')).astype(np.int16)
R, G, B = arr[..., 0], arr[..., 1], arr[..., 2]

# 树冠/绿地掩膜：绿占优且不是灰铺装；卫图树冠偏深绿，草地偏亮绿都算
green = (G > R + 3) & (G > B + 3) & (G > 45) & (R < 150)

# 排除接近灰/蓝的铺装与水面（道路、操场、湖）
grayish = (np.abs(R - G) < 8) & (np.abs(G - B) < 12)
green &= ~grayish

# 排除建筑轮廓内的像素
bs = json.load(open(os.path.join(WEB, 'buildings.json'), encoding='utf-8'))['buildings']
from PIL import ImageDraw
mask_img = Image.new('1', (IMG_W, IMG_H), 0)
dr = ImageDraw.Draw(mask_img)
def xy_to_px(x, y):
    return (LIB_PX + x / RES17, LIB_PY - y / RES17)
for b in bs:
    poly = [xy_to_px(x, y) for x, y in b.get('pts', [])]
    if len(poly) >= 3:
        # 建筑外扩几像素，避免树种在墙边
        cx = sum(p[0] for p in poly) / len(poly); cy = sum(p[1] for p in poly) / len(poly)
        poly = [(cx + (px - cx) * 1.12, cy + (py - cy) * 1.12) for px, py in poly]
        dr.polygon(poly, fill=1)
building_mask = np.asarray(mask_img).astype(bool)
green &= ~building_mask

# 排除运动场/大草坪：树冠有斑驳纹理(局部方差高)，操场草坪颜色均一(方差低)
# 用 PIL BoxBlur 近似 11x11 窗口方差（无 scipy 依赖）
from PIL import ImageFilter
g_img = Image.fromarray(G.astype(np.uint8))
mean_g = np.asarray(g_img.filter(ImageFilter.BoxBlur(5))).astype(np.float32)
mean_g2 = np.asarray(Image.fromarray((G.astype(np.float32) ** 2 / 255).clip(0, 255).astype(np.uint8))
                     .filter(ImageFilter.BoxBlur(5))).astype(np.float32) * 255.0
std_g = np.sqrt(np.maximum(mean_g2 - mean_g * mean_g, 0))
textured = std_g > 8.0     # 有纹理(树冠/灌木)才保留
green &= textured

# 候选点：绿色像素上按规则网格采样（每 9px 一个候选），取局部绿色最强点
step = 9
cands = []
for py in range(step, IMG_H - step, step):
    for px in range(step, IMG_W - step, step):
        if not green[py, px]:
            continue
        # 3x3 邻域绿占比（团块度），过滤零星噪点
        nb = green[py-2:py+3, px-2:px+3]
        density = nb.mean()
        if density < 0.72:
            continue
        gscore = int(G[py, px]) + density * 20
        cands.append((gscore, px, py))

cands.sort(reverse=True)

# 非极大值抑制：树冠间距约 8-14px（真实 8-14m），避免过密重叠
min_dist = 7
chosen = []
for score, px, py in cands:
    x, y = px_to_xy(px, py)
    if any((x - cx) ** 2 + (y - cy) ** 2 < min_dist ** 2 for cx, cy, _, _ in chosen):
        continue
    chosen.append((x, y, px, py))
    if len(chosen) >= TARGET:
        break

# 颜色/尺寸：从卫星像素明度推断树高（深绿=成熟大树，亮绿=小树/草）
rng = np.random.default_rng(42)
trees = []
for i, (x, y, px, py) in enumerate(chosen):
    lum = float(arr[py, px].mean())
    h = 8.5 + (110 - min(lum, 140)) / 70 * 6.0 + rng.uniform(-1.2, 1.2)
    h = round(max(7.0, min(16.0, h)), 1)
    # 树冠半径加大（原来太尖像圣诞树），贴近真实阔叶树冠幅
    r = round(h * rng.uniform(0.38, 0.50), 1)
    trees.append(dict(x=round(x, 1), y=round(y, 1), h=h, r=r,
                      seed=int(rng.integers(0, 10000))))
    # px,py 仅用于调试不输出

path = os.path.join(OUT, 'vegetation.json')
json.dump(dict(meta=dict(image=os.path.basename(IMG), lib_px=LIB_PX, lib_py=LIB_PY,
                         res17=round(RES17, 5), count=len(trees),
                         note='树冠位置由真实卫星影像绿区自动检测并排除建筑轮廓，树高按像素明度估，非测绘数据'),
               trees=trees), open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('candidates', len(cands), 'chosen', len(trees), '->', path)
hs = [t['h'] for t in trees]
if hs:
    print('height min/mean/max', min(hs), round(sum(hs)/len(hs), 1), max(hs))
