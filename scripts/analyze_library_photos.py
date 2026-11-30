# -*- coding: utf-8 -*-
"""从图书馆实景照片反推建模参数（不靠口头描述）。

输入：
  web/realphotos/lib_front2.jpg     正面近景：楼层带、竖向石肋、入口台阶
  web/realphotos/library_aerial.jpg 航拍：挑檐外扩比例
输出：
  output/library_metrics.json      build_campus_v21.py 读取该文件生成几何

说明：局部极大/极小来自图像灰度剖面；航拍的半宽为人眼在图上标注后由本脚本计算比值，
标注坐标写在代码里，方便复核。照片透视会让楼层带越往下间距越大，因此这里只输出
"可见带数量"和"带间距范围"，不直接当成精确层高。
"""
import cv2
import json
import os
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(ROOT)
PHOTO_DIR = os.path.join(ROOT, 'web', 'realphotos')
OUT = os.path.join(ROOT, 'output', 'library_metrics.json')


def extrema(profile, lo, hi, mode='min', percentile=40, gap=12, offset=0):
    """在一维灰度剖面里找局部极小/极大，并合并靠得太近的点。"""
    p = np.asarray(profile, dtype=float)
    sm = cv2.GaussianBlur(p.reshape(-1, 1), (1, 1), 3).ravel()
    thr = np.percentile(sm, percentile)
    found = []
    for i in range(4, len(sm) - 4):
        window = sm[i - 4:i + 5]
        if (mode == 'min' and sm[i] == window.min() and sm[i] < thr) or \
           (mode == 'max' and sm[i] == window.max() and sm[i] > thr):
            found.append(i + offset)
    merged = []
    for v in found:
        if not merged or v - merged[-1] > gap:
            merged.append(v)
    return merged


def measure_front():
    img = cv2.imread(os.path.join(PHOTO_DIR, 'lib_front2.jpg'))
    if img is None:
        raise RuntimeError('缺少 lib_front2.jpg')
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 中央立面（避开屋檐和门前台阶）
    facade = g[190:610, 300:600]
    bands = extrema(facade.mean(axis=1), 190, 610, 'min', 35, 12, 190)
    band_gaps = np.diff(bands).tolist() if len(bands) > 1 else []

    # 正面竖向石材肋：亮列峰值
    fins = extrema(g[230:560, 240:660].mean(axis=0), 240, 660, 'max', 70, 12, 240)
    fin_gaps = np.diff(fins).tolist() if len(fins) > 1 else []

    # 入口台阶：下半部横向明暗边，按像素跨度估台阶数
    stairs = g[690:800, 240:660]
    stair_edges = extrema(stairs.mean(axis=1), 690, 800, 'min', 60, 4, 690)
    stair_span = (stair_edges[-1] - stair_edges[0]) if len(stair_edges) > 1 else 90
    stair_steps = max(6, min(14, round(stair_span / 8.0)))

    # 门廊石框宽度 / 建筑正面宽度：取照片中部亮色石框两侧
    # （在 lib_front2.jpg 上石框约 x=300..600，建筑约 x=10..810）
    entrance_ratio = round((600 - 300) / (810 - 10), 3)

    return {
        'source': 'lib_front2.jpg',
        'visible_floor_bands': len(bands),
        'floor_band_rows_px': bands,
        'floor_band_gaps_px': band_gaps,
        'vertical_fin_count': len(fins),
        'vertical_fin_cols_px': fins,
        'vertical_fin_gap_px': round(float(np.median(fin_gaps)), 1) if fin_gaps else None,
        'entrance_width_ratio': entrance_ratio,
        'stair_steps': stair_steps,
        'stair_span_px': int(stair_span),
    }


def measure_aerial():
    img = cv2.imread(os.path.join(PHOTO_DIR, 'library_aerial.jpg'))
    if img is None:
        raise RuntimeError('缺少 library_aerial.jpg')
    h, w = img.shape[:2]
    # 在 1090x590 航拍图上按屋盖/楼体边缘标注的水平半宽（像素）。
    # 屋盖四角约 x=465/795，楼体四角约 x=492/768。
    body_half_px = (768 - 492) / 2.0
    canopy_half_px = (795 - 465) / 2.0
    return {
        'source': 'library_aerial.jpg',
        'image_size': [w, h],
        'body_half_width_px': body_half_px,
        'canopy_half_width_px': canopy_half_px,
        'overhang_ratio': round(canopy_half_px / body_half_px, 3),
    }


def main():
    metrics = {
        'note': '由 web/realphotos 下的真实照片反推；楼层带数量用于确认立面层次，不用于改测绘高度。',
        'front': measure_front(),
        'aerial': measure_aerial(),
        'derived': {
            # 纹理图 facade_library_photo_v8.jpg 本身含约 3 层，按实际楼层重复
            'facade_tile_floors': 3,
            'canopy_style': 'open_coffer_grid',
            'has_monumental_stair': True,
        },
    }
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    print('wrote', OUT)
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
