# v40.8: 用新配准参数重新定位所有建筑
# 根本问题：旧配准参数 LIB_PX=562, LIB_PY=1214, MPP=1.09 偏差 100m+
# 新参数（卫星图最小二乘）：LIB_PX=526.5, LIB_PY=1187.9, MPP=0.787
import json

# 旧参数 -> 新参数 的偏移量
# 旧: world_x = (px - 562) * 1.09, world_y = (1214 - py) * 1.09
# 新: world_x = (px - 526.5) * 0.787, world_y = (1187.9 - py) * 0.787
# 偏移: dx = (px-526.5)*0.787 - (px-562)*1.09 = px*0.787 - 414.4 - px*1.09 + 612.6
#                = px*(-0.303) + 198.2
# 这不是简单平移，因为 MPP 也变了。需要逐建筑重新计算。

# 但更简单的方法：直接用新参数从平面图像素重新计算世界坐标
# 旧世界坐标 -> 平面图像素 -> 新世界坐标
# px = wx_old / 1.09 + 562
# py = 1214 - wy_old / 1.09
# wx_new = (px - 526.5) * 0.787
# wy_new = (1187.9 - py) * 0.787

LIB_PX_OLD, LIB_PY_OLD, MPP_OLD = 562, 1214, 1.09
LIB_PX_NEW, LIB_PY_NEW, MPP_NEW = 526.5, 1187.9, 0.787

def remap(wx, wy):
    px = wx / MPP_OLD + LIB_PX_OLD
    py = LIB_PY_OLD - wy / MPP_OLD
    nx = (px - LIB_PX_NEW) * MPP_NEW
    ny = (LIB_PY_NEW - py) * MPP_NEW
    return round(nx, 1), round(ny, 1)

for path in ('web/buildings.json', 'publish/web/buildings.json', 'output/buildings_v21.json'):
    raw = open(path, 'rb').read()
    crlf = b'\r\n' in raw
    d = json.loads(raw.decode('utf-8'))
    blds = d['buildings'] if isinstance(d, dict) and 'buildings' in d else d
    for b in blds:
        if 'x' in b and 'y' in b:
            nx, ny = remap(b['x'], b['y'])
            dx, dy = nx - b['x'], ny - b['y']
            b['x'] = nx; b['y'] = ny
            b['pts'] = [[round(p[0]+dx, 1), round(p[1]+dy, 1)] for p in b['pts']]
    out = json.dumps(d, ensure_ascii=False, indent=1)
    if crlf: out = out.replace('\n', '\r\n')
    open(path, 'wb').write(out.encode('utf-8'))
    print('%s: remapped %d buildings' % (path, len(blds)))

# 验证
d = json.load(open('web/buildings.json', encoding='utf-8'))
blds = d['buildings'] if isinstance(d, dict) else d
print('\n=== 关键建筑新坐标 ===')
for b in blds:
    if b['id'] in ('p07','p12','p13','p19','p17','pDX_A','pDX_B','pZX'):
        print('  %s %-18s (%6.1f, %6.1f)' % (b['id'], b['name'][:18], b['x'], b['y']))
