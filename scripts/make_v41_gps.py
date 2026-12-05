# v41: 用GPS坐标重新定位所有建筑（替代错误的平面图配准）
# 图书馆GPS: lon=113.820600, lat=34.783702 作为原点
import json, math

# 图书馆GPS（原点）
LIB_LON, LIB_LAT = 113.820600, 34.783702
COS_LAT = math.cos(LIB_LAT * math.pi / 180)
M_PER_DEG_LON = 111320 * COS_LAT  # 1度经度≈多少米
M_PER_DEG_LAT = 111320

def gps_to_world(lon, lat):
    """GPS经纬度 -> 世界坐标(米)，图书馆为原点"""
    dx = (lon - LIB_LON) * M_PER_DEG_LON   # 东向偏移(米)
    dy = (lat - LIB_LAT) * M_PER_DEG_LAT   # 北向偏移(米)
    return round(dx, 1), round(dy, 1)

for path in ('web/buildings.json', 'publish/web/buildings.json', 'output/buildings_v21.json'):
    raw = open(path, 'rb').read()
    crlf = b'\r\n' in raw
    d = json.loads(raw.decode('utf-8'))
    blds = d['buildings'] if isinstance(d, dict) and 'buildings' in d else d
    for b in blds:
        if b.get('lon') and b.get('lat'):
            wx, wy = gps_to_world(b['lon'], b['lat'])
            old_x, old_y = b.get('x', 0), b.get('y', 0)
            dx, dy = wx - old_x, wy - old_y
            b['x'] = wx
            b['y'] = wy
            # 同步移动轮廓点
            if 'pts' in b:
                b['pts'] = [[round(p[0]+dx, 1), round(p[1]+dy, 1)] for p in b['pts']]
    out = json.dumps(d, ensure_ascii=False, indent=1)
    if crlf: out = out.replace('\n', '\r\n')
    open(path, 'wb').write(out.encode('utf-8'))
    print('%s: %d buildings remapped to GPS' % (path, len(blds)))

# 验证
d = json.load(open('web/buildings.json', encoding='utf-8'))
blds = d['buildings'] if isinstance(d, dict) else d
print('\n=== 关键建筑GPS定位验证 ===')
for b in blds:
    if b['id'] in ('p07','pDX_A','p19','p13','p12','p01','p02'):
        print('  %s %-18s (%6.1f, %6.1f)' % (b['id'], b['name'][:18], b['x'], b['y']))
