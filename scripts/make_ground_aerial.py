# -*- coding: utf-8 -*-
"""从真实卫星影像生成明亮航拍风地面纹理。

背景：v14 曾用 sat_ground.jpg（真实卫星图）做 3D 地面，v17 因"太暗太旧"换回
plan_ground.jpg（彩色平面示意图）。本脚本取两者之长：
  - 保留卫星图的真实道路/湖泊/树冠/草坪纹理（位置与建筑轮廓精确配准）
  - 用 library_aerial.jpg（官网航拍）的色调作目标，提亮+增强绿意+水面偏蓝
  - 输出 1223x1356，配准参数与 sat_ground.jpg 完全一致，build 脚本可直接替换

用法: python scripts/make_ground_aerial.py
输出: web/ground_aerial.jpg（同时供 3D 地面与可选的小地图切换）
"""
import os
import numpy as np
from PIL import Image, ImageEnhance

ROOT = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.abspath(os.path.join(ROOT, '..', 'web'))
SAT = os.path.join(WEB, 'sat_ground.jpg')
OUT = os.path.join(WEB, 'ground_aerial.jpg')

im = Image.open(SAT).convert('RGB')
a = np.asarray(im).astype(np.float32) / 255.0

# 1) 提亮暗部（gamma<1），保留亮部不过曝
gamma = 0.72
a = np.power(a, gamma)

# 2) 沿通道做轻度白平衡：卫星图整体偏黄绿，航拍参考更清透（蓝绿略提）
a[..., 0] *= 0.97   # R 微降
a[..., 1] *= 1.02   # G 提
a[..., 2] *= 1.06   # B 提（天空/水面更清透）

# 3) 自适应提升对比与饱和（用 PIL 做，避免 numpy 手工实现色彩空间）
out = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
out = ImageEnhance.Color(out).enhance(1.18)
out = ImageEnhance.Contrast(out).enhance(1.06)
out = ImageEnhance.Brightness(out).enhance(1.04)

# 4) 轻度锐化，让道路/屋顶边界在斜视角下仍清楚
from PIL import ImageFilter
out = out.filter(ImageFilter.UnsharpMask(radius=1.2, percent=65, threshold=3))

out.save(OUT, quality=90, optimize=True)
arr = np.asarray(out)
print('saved', OUT, out.size, 'mean brightness', round(float(arr.mean()), 1))
