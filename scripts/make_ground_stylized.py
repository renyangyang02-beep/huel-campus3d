# -*- coding: utf-8 -*-
"""从真实卫星影像生成"明亮彩色导览图"风格地面（v25）。

设计目标（用户反馈驱动）：
  - v14 真实卫星图      → 太暗太旧，被否
  - v17 彩色平面示意图   → 像沙盘，被否
  - v22/v24 提亮卫星图   → 清晰但"跟卫星地图差不多"，缺彩色表现力
  - v25 本版            → 保留真实道路/湖泊/建筑落位与配准，但做成明亮鲜艳的
                          彩色导览图：植被翠绿、水面透蓝、屋顶暖色、整体通透

做法：HSV 通道分区处理，按色相识别植被/水面/建筑三类，分别调饱和与明度；
      轻度双边平滑让色块更干净（卡通感），再叠加锐化保住道路边缘。
      输出尺寸/配准与 sat_ground.jpg 完全一致，build 脚本可直接替换。

用法: python scripts/make_ground_stylized.py
输出: web/ground_stylized.jpg
"""
import os
import numpy as np
import cv2
from PIL import Image, ImageFilter, ImageEnhance

ROOT = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.abspath(os.path.join(ROOT, '..', 'web'))
_HD = os.path.join(WEB, 'ground_aerial_hd.jpg')  # v24 的 2x 高清底图
SRC = _HD if os.path.exists(_HD) else os.path.join(WEB, 'ground_aerial.jpg')
OUT = os.path.join(WEB, 'ground_stylized.jpg')

bgr = cv2.imread(SRC)
rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]

# OpenCV H: 0-179. 绿色约 35-85；蓝/青约 85-125；红/橙(屋顶)约 0-15 / 165-179
green = ((H >= 30) & (H <= 90)).astype(np.float32)
blue = ((H > 90) & (H <= 130)).astype(np.float32)
warm = (((H < 30) | (H > 160))).astype(np.float32)

# 1) 全局提亮暗部，压缩过曝：gamma 提亮 + 轻度对比
V = np.power(V / 255.0, 0.86) * 255.0

# 2) 全局增饱和（保留各色相本色，不误染道路/广场），只对中低饱和区温和提升
#    避免 HSV 分区染色把灰色道路误判成绿色
S2 = S.copy()
low_sat = (S2 < 60).astype(np.float32)
S2 = S2 + low_sat * (S2 * 0.35)          # 低饱和区提 35%，高饱和区保持
S2 = S2 + green * (S2 * 0.10)            # 植被再补一点点
S2 = np.clip(S2, 0, 255)

# 3) 全局提明度；水体（蓝）与屋顶（暖）轻微提亮，避免整体发灰
V2 = V.copy()
V2 = V2 + blue * (V2 * 0.06) + warm * (V2 * 0.05)
V2 = np.clip(V2, 0, 255)

hsv2 = np.stack([H, S2, V2], axis=2).astype(np.uint8)
out = cv2.cvtColor(hsv2, cv2.COLOR_HSV2RGB)

# 4) 轻度双边平滑：同质区变干净（卡通色块感），同时保住道路/建筑边缘
out = cv2.bilateralFilter(out, d=9, sigmaColor=50, sigmaSpace=50)

# 5) 锐化保边缘（斜视角道路仍清楚）
pil = Image.fromarray(out)
pil = pil.filter(ImageFilter.UnsharpMask(radius=1.4, percent=85, threshold=4))
pil = ImageEnhance.Color(pil).enhance(1.12)

pil.save(OUT, quality=92, optimize=True, subsampling=0)
arr = np.asarray(pil).astype(np.float32) / 255
hsvf = np.asarray(pil.convert('HSV')).astype(np.float32)
print('saved', OUT, pil.size, round(os.path.getsize(OUT) / 1024), 'KB')
print('mean RGB', arr.reshape(-1, 3).mean(0).round(3),
      '| mean sat(max-min)', (arr.max(2) - arr.min(2)).mean().round(3),
      '| V mean', round(float(hsvf[..., 2].mean()), 1))
