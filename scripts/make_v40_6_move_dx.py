# v40.6: 鼎新楼移到图书馆北侧空白区（平面图"大学生科创中心"文字标注处）
# 用户指正：鼎新楼在图书馆北边、目前的空白位置，不是第三餐厅斜对面。
import json, io

NEW = {'pDX_A': (75, 260), 'pDX_B': (165, 260)}   # A/B 中心（pair 中心 120,260 = 文字标注处）

def shift(b, cx, cy):
    xs = [p[0] for p in b['pts']]; ys = [p[1] for p in b['pts']]
    ox = sum(xs)/len(xs); oy = sum(ys)/len(ys)
    dx, dy = cx-ox, cy-oy
    b['pts'] = [[round(p[0]+dx,1), round(p[1]+dy,1)] for p in b['pts']]
    b['x'] = round(b['x']+dx, 1) if 'x' in b else b.get('x')
    b['y'] = round(b['y']+dy, 1) if 'y' in b else b.get('y')

for path in ('web/buildings.json', 'publish/web/buildings.json', 'output/buildings_v21.json'):
    raw = open(path, 'rb').read()
    crlf = b'\r\n' in raw
    d = json.loads(raw.decode('utf-8'))
    blds = d['buildings'] if isinstance(d, dict) and 'buildings' in d else d
    n = 0
    for b in blds:
        if b['id'] in NEW:
            shift(b, *NEW[b['id']]); n += 1
    out = json.dumps(d, ensure_ascii=False, indent=1)
    if crlf: out = out.replace('\n', '\r\n')
    with open(path, 'wb') as f:
        f.write(out.encode('utf-8'))
    print(path, 'shifted', n)

# 自检
d = json.load(open('web/buildings.json', encoding='utf-8'))
blds = d['buildings'] if isinstance(d, dict) else d
for b in blds:
    if b['id'] in NEW:
        xs=[p[0] for p in b['pts']]; ys=[p[1] for p in b['pts']]
        print(b['id'], 'center=(%.0f,%.0f)' % (sum(xs)/4, sum(ys)/4))
