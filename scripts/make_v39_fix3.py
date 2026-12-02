# -*- coding: utf-8 -*-
"""v39: 修正三处建筑
1) 综合实验楼(pZX): 官方平面图轮廓是Z形折线, 原模型画成矩形 -> 按官方图矢量化
2) 第一商业街(pSHOP1): 原在 world(-300,-118) 第一食堂南边(错), 官方图在北部斜带 -> 修正
3) 教职工活动中心(pGX): 原在 world(-430,250) 西门宿舍区(错), 官方图在幼儿园东北 -> 修正
坐标由官方平面图配准换算: world_x=(px-477)*1.09, world_y=(774-py)*1.09
"""
import json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'output')
WEB = os.path.join(ROOT, 'web')
PUB = os.path.join(ROOT, 'publish')

PX, PY, S = 477, 774, 1.09
def w(px, py):
    return [round((px - PX) * S, 1), round((PY - py) * S, 1)]

FIX = {
    'pZX': {
        # 官方图Z形折线轮廓(顺时针)
        'pts': [w(*p) for p in [
            (665,758),(745,778),(728,815),(742,815),(745,858),
            (742,875),(660,875),(658,808),(668,775)]],
        'desc': '综合实验楼（知行楼），上机课与实践课场所，橙红格栅+灰砖立面。轮廓按官方平面图Z形折线矢量化（v39修正：原矩形轮廓不符）。',
    },
    'pSHOP1': {
        'pts': [w(*p) for p in [
            (245,288),(258,295),(335,335),(335,342),(252,300),(242,293)]],
        'desc': '第一商业街，校园北部沿秋实街的斜向生活服务街区（v39修正：原误置于第一食堂南侧）。',
    },
    'pGX': {
        'pts': [w(*p) for p in [(365,292),(385,285),(410,305),(385,320)]],
        'desc': '教职工活动中心（躬行楼），位于幼儿园东北、经世书院柏1西南，设离退休职工工作处等活动空间（v39修正：原误置于西门宿舍区）。',
    },
}

FILES = [
    os.path.join(OUT, 'buildings_v21.json'),
    os.path.join(WEB, 'buildings.json'),
    os.path.join(PUB, 'web', 'buildings.json'),
    os.path.join(PUB, 'output', 'buildings_v21.json'),
]

for f in FILES:
    if not os.path.exists(f):
        print('SKIP', f)
        continue
    raw = open(f, 'rb').read()
    crlf = b'\r\n' in raw[:2000]
    d = json.loads(raw.decode('utf-8'))
    n = 0
    for b in d['buildings']:
        if b['id'] in FIX:
            fx = FIX[b['id']]
            b['pts'] = fx['pts']
            pts = fx['pts']
            b['x'] = round(sum(p[0] for p in pts)/len(pts), 2)
            b['y'] = round(sum(p[1] for p in pts)/len(pts), 2)
            b['desc'] = fx['desc']
            n += 1
    out = json.dumps(d, ensure_ascii=False, indent=2)
    if crlf:
        out = out.replace('\n', '\r\n')
    with open(f, 'wb') as fh:
        fh.write(out.encode('utf-8'))
    print('FIXED %d in %s (CRLF=%s)' % (n, f, crlf))
