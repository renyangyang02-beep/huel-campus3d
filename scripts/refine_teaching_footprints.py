# -*- coding: utf-8 -*-
"""从官方平面图逐点重绘第一/第二教学楼轮廓，替代旧版自交锐角多边形。

旧版 p01/p02 只有 5 个顶点，在凹口处交叉，渲染出约 18° 的假锐角。
这里从官方《郑东校区平面图》配准图中，以建筑内部种子做受控 flood fill，
提取白色建筑外轮廓，再按校园坐标系换算为米制顶点。
"""
import cv2
import json
import math
import os
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(ROOT, '..', 'output'))
WEB = os.path.abspath(os.path.join(ROOT, '..', 'web'))
PUBLISH_WEB = os.path.abspath(os.path.join(ROOT, '..', 'publish', 'web'))
PLAN = os.path.join(OUT, 'key_refs', 'campus_plan_p0.png')

# 与 build_campus_v21.py 保持一致的地理原点
LAT0, LON0 = 34.7837, 113.8206
MX = 111320.0 * math.cos(math.radians(LAT0))
MY = 110570.0

# 种子点选在建筑白色填充内部（官方平面图 p0 像素坐标）
SEEDS = {
    'p02': (470, 1335),  # 第一教学楼（文韬楼，西侧）
    'p01': (640, 1335),  # 第二教学楼（文锦楼，东侧）
}


def extract_px(gray, seed):
    free = (gray > 140).astype('uint8')
    filled = free.copy()
    mask = np.zeros((filled.shape[0] + 2, filled.shape[1] + 2), dtype='uint8')
    cv2.floodFill(filled, mask, seed, 2)
    component = (filled == 2).astype('uint8') * 255
    contours, _ = cv2.findContours(component, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contour = max(contours, key=cv2.contourArea)
    approx = cv2.approxPolyDP(contour, 0.012 * cv2.arcLength(contour, True), True)
    return [tuple(int(v) for v in p) for p in approx[:, 0, :]]


def to_world(pts_px, scale, origin):
    ox, oy = origin
    return [[round((x - ox) * scale, 2), round((oy - y) * scale, 2)] for x, y in pts_px]


def to_latlon(x, y):
    return round(LAT0 + y / MY, 6), round(LON0 + x / MX, 6)


def update_dataset(path, footprints, geo, note):
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    buildings = data['buildings'] if isinstance(data, dict) else data
    changed = 0
    for b in buildings:
        bid = b.get('id')
        if bid not in footprints:
            continue
        pts = footprints[bid]
        x, y = geo[bid]
        lat, lon = to_latlon(x, y)
        b['pts'] = pts
        b['x'] = x
        b['y'] = y
        b['lat'] = lat
        b['lon'] = lon
        b['desc'] = ('位于郑东校区，依据学校官方平面图逐点重绘 %d 点折线轮廓；'
                     '取消旧版凹口处的自交锐角，层高与高度为常见楼层示意。' % len(pts))
        b['footprint_source'] = note
        if isinstance(b.get('verify'), dict):
            b['verify']['plan'] = '官方平面图配准（逐点重绘 %d 点轮廓）' % len(pts)
            b['verify']['planLevel'] = 'high'
        changed += 1
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return changed


def main():
    base_path = os.path.join(OUT, 'buildings_v21.json')
    with open(base_path, encoding='utf-8') as f:
        base = json.load(f)
    scale = base['campus']['scale_m_per_px']
    origin = base['campus']['origin_plan_px']
    gray = cv2.cvtColor(cv2.imread(PLAN), cv2.COLOR_BGR2GRAY)

    footprints, geo = {}, {}
    for bid, seed in SEEDS.items():
        pts_px = extract_px(gray, seed)
        pts = to_world(pts_px, scale, origin)
        x = round(sum(p[0] for p in pts) / len(pts), 2)
        y = round(sum(p[1] for p in pts) / len(pts), 2)
        footprints[bid] = pts
        geo[bid] = (x, y)
        print('%s: %d 点, 中心 (%.2f, %.2f)' % (bid, len(pts), x, y))

    note = '官方《郑东校区平面图》配准图内部 flood fill 提取，epsilon=0.012'
    for path in (base_path,
                 os.path.join(WEB, 'buildings.json'),
                 os.path.join(PUBLISH_WEB, 'buildings.json')):
        if os.path.exists(path):
            n = update_dataset(path, footprints, geo, note)
            print('%s: 更新 %d 栋' % (path, n))


if __name__ == '__main__':
    main()
