# -*- coding: utf-8 -*-
"""v32：从真实航拍图生成「精致园林沙盘底图」。

问题背景：
  把俯视航拍照片直接平铺到 3D 地面、再用低角度看，会「出戏」——
  因为照片里已经拍到了建筑的俯视屋顶、树冠圆点、建筑投影暗斑，
  而 3D 场景里又立着同样的立体建筑与立体树。同一个东西出现两次，
  加上纹理被透视拉伸、假阴影躺在地上，就是失真的根源。

解决思路：
  1) mean-shift 边缘保持平滑：把「有明确物体形状的细碎纹理」（屋顶条纹、
     树冠圆点、投影暗斑）抹成均匀色块，只保留「大地块结构」（道路网、
     湖、操场、草坪分区）。3D 建筑盖在均匀色块上就不会有重影。
  2) 提亮暗部、压缩过曝，消除照片的强对比与假阴影。
  3) 统一成柔和的园林色板：草坪柔绿、道路暖灰、水面青绿；降饱和但
     保留色相区分，避免变成灰蒙蒙或塑料色块。
  4) 极轻的锐化保住道路/湖泊边界，整体像一张精致的园林沙盘底盘。

用法: python scripts/make_ground_garden.py
输出: web/ground_garden.jpg（配准参数与 sat_ground/ground_aerial_true 完全一致）
"""
import os
import cv2
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

ROOT = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.abspath(os.path.join(ROOT, '..', 'web'))
SRC = os.path.join(WEB, 'ground_aerial_true.jpg')
if not os.path.exists(SRC):
    SRC = os.path.join(WEB, 'ground_aerial_hd.jpg')
OUT = os.path.join(WEB, 'ground_garden.jpg')

bgr = cv2.imread(SRC, cv2.IMREAD_COLOR)
print('source', SRC, bgr.shape)

# 0) 先缩到处理尺度：mean-shift 在大图上很慢。输出仍回到原尺寸。
H, W = bgr.shape[:2]
SCALE = 0.5
sw, sh = int(W * SCALE), int(H * SCALE)
small = cv2.resize(bgr, (sw, sh), interpolation=cv2.INTER_AREA)

# 1) mean-shift 边缘保持平滑（做两遍）：抹平屋顶条纹/树冠/投影，
#    保留道路、湖、操场等大地块边界。sp=空间窗，sr=颜色窗。
ms = cv2.pyrMeanShiftFiltering(small, sp=14, sr=34)
ms = cv2.pyrMeanShiftFiltering(ms, sp=10, sr=26)

# 2) 回到原尺寸，做轻度双边，进一步干净色块但保边
full = cv2.resize(ms, (W, H), interpolation=cv2.INTER_CUBIC)
full = cv2.bilateralFilter(full, d=9, sigmaColor=38, sigmaSpace=38)

# 3) 色彩处理：在 LAB 上提亮暗部、压缩对比（去假阴影）；
#    在 HSV 上温和统一园林色板。
lab = cv2.cvtColor(full, cv2.COLOR_BGR2LAB).astype(np.float32)
L = lab[..., 0] / 255.0
# gamma<1 提亮暗部，再把整体对比压到 [0.18,0.92] 区间，避免死黑/死白
L = np.power(L, 0.80)
L = 0.18 + L * 0.74
lab[..., 0] = np.clip(L * 255.0, 0, 255)
full = cv2.cvtColor(lab.astype(np.uint8), cv2.COLOR_LAB2BGR)

hsv = cv2.cvtColor(full, cv2.COLOR_BGR2HSV).astype(np.float32)
Hch, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
# OpenCV H 0-179：绿 ~35-85；青/蓝 ~85-130；红/橙(跑道/屋顶) ~0-15/165-179
green = ((Hch >= 30) & (Hch <= 90))
water = ((Hch > 90) & (Hch <= 130))
warm = ((Hch < 28) | (Hch > 162))
greenf = green.astype(np.float32)
waterf = water.astype(np.float32)
warmf = warm.astype(np.float32)

# 色相：把偏青的绿往暖绿拉一点（H 小一点），水保持青绿
H2 = Hch.copy()
H2[green] = Hch[green] * 0.86        # 35-90 -> 30-77，偏暖绿
H2 = np.clip(H2, 0, 179)

# 降饱和到柔和区间，但给绿/水保留一点色相辨识度
S2 = S * 0.68 + 20
S2 = S2 + greenf * 16 + waterf * 10
S2 = np.clip(S2, 0, 255)
# 明度整体抬升、压缩：草坪与铺装都明亮通透，水面略深
V2 = V * 0.88 + 40
V2 = V2 - waterf * 16 + warmf * 8
V2 = np.clip(V2, 0, 255)

hsv2 = np.stack([H2, S2, V2], axis=2).astype(np.uint8)
out = cv2.cvtColor(hsv2, cv2.COLOR_HSV2BGR)

# 4) 极轻锐化保住道路/湖边界：只加一点点高频，避免回到照片质感
pil = Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB))
pil = pil.filter(ImageFilter.UnsharpMask(radius=1.5, percent=38, threshold=6))

pil.save(OUT, quality=92, optimize=True, subsampling=0)
a = np.asarray(pil).astype(np.float32) / 255.0
print('saved', OUT, pil.size, round(os.path.getsize(OUT) / 1024), 'KB')
print('mean RGB', a.reshape(-1, 3).mean(0).round(3),
      '| mean sat', (a.max(2) - a.min(2)).mean().round(3))
