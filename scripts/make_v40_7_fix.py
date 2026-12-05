# v40.7: 鼎新楼远离鉴湖 + 补东运动场周边建筑/看台/球场
# 用户指正：鼎新楼距湖太近；东运动场一圈有房子；主席看台缺失；东运动场南边有篮球场网球场
import json, math

# === 1. 鼎新楼移到 y=350（距鉴湖北缘 168m，原 78m）===
DX_NEW = {'pDX_A': (75, 350), 'pDX_B': (165, 350)}

def shift(b, cx, cy):
    xs = [p[0] for p in b['pts']]; ys = [p[1] for p in b['pts']]
    ox = sum(xs)/len(xs); oy = sum(ys)/len(ys)
    dx, dy = cx-ox, cy-oy
    b['pts'] = [[round(p[0]+dx,1), round(p[1]+dy,1)] for p in b['pts']]
    if 'x' in b: b['x'] = round(b['x']+dx, 1)
    if 'y' in b: b['y'] = round(b['y']+dy, 1)

for path in ('web/buildings.json', 'publish/web/buildings.json', 'output/buildings_v21.json'):
    raw = open(path, 'rb').read()
    crlf = b'\r\n' in raw
    d = json.loads(raw.decode('utf-8'))
    blds = d['buildings'] if isinstance(d, dict) and 'buildings' in d else d
    for b in blds:
        if b['id'] in DX_NEW:
            shift(b, *DX_NEW[b['id']])
    out = json.dumps(d, ensure_ascii=False, indent=1)
    if crlf: out = out.replace('\n', '\r\n')
    open(path, 'wb').write(out.encode('utf-8'))
print('鼎新楼移至 y=350')

# === 2. 新增缺失建筑 ===
# 卫星图证据：东运动场在 y≈147, x≈462（200m×306m 大绿地）
# 周边建筑 + 主席看台 + 篮球场/网球场
NEW_BLDGS = [
    # 东运动场北侧建筑（ satellite y≈100, x≈400-500）
    {'id':'pSPORT_N1','name':'体育训练馆（东运动场北）','kind':'sports',
     'x':430,'y':100,'height':18,'floors':4,
     'pts':[[400,80],[460,80],[460,120],[400,120]],
     'desc':'东运动场北侧配套建筑','tags':['体育','训练']},
    # 东运动场西侧建筑
    {'id':'pSPORT_W1','name':'体育馆附属（东运动场西）','kind':'sports',
     'x':300,'y':180,'height':15,'floors':3,
     'pts':[[280,160],[320,160],[320,200],[280,200]],
     'desc':'东运动场西侧附属用房','tags':['体育']},
    # 主席看台（东运动场南侧，弧形看台）
    {'id':'pSTAND','name':'主席看台','kind':'sports',
     'x':462,'y':100,'height':12,'floors':2,
     'pts':[[420,85],[504,85],[504,115],[420,115]],
     'desc':'东运动场主席看台','tags':['体育','看台']},
    # 篮球场（东运动场南侧，卫星图蓝色区域 y≈190, x≈250）
    {'id':'pBASKET','name':'篮球场','kind':'sports',
     'x':250,'y':190,'height':0,'floors':0,
     'pts':[[220,170],[280,170],[280,210],[220,210]],
     'desc':'篮球场（东运动场南侧）','tags':['体育','篮球']},
    # 网球场（篮球场东侧）
    {'id':'pTENNIS','name':'网球场','kind':'sports',
     'x':310,'y':195,'height':0,'floors':0,
     'pts':[[290,175],[330,175],[330,215],[290,215]],
     'desc':'网球场（东运动场南侧）','tags':['体育','网球']},
]

for path in ('web/buildings.json', 'publish/web/buildings.json', 'output/buildings_v21.json'):
    raw = open(path, 'rb').read()
    crlf = b'\r\n' in raw
    d = json.loads(raw.decode('utf-8'))
    blds = d['buildings'] if isinstance(d, dict) and 'buildings' in d else d
    existing_ids = {b['id'] for b in blds}
    added = 0
    for nb in NEW_BLDGS:
        if nb['id'] not in existing_ids:
            blds.append(nb)
            added += 1
    out = json.dumps(d, ensure_ascii=False, indent=1)
    if crlf: out = out.replace('\n', '\r\n')
    open(path, 'wb').write(out.encode('utf-8'))
    print('%s: +%d buildings' % (path, added))

# 自检
d = json.load(open('web/buildings.json', encoding='utf-8'))
blds = d['buildings'] if isinstance(d, dict) else d
print('\n总建筑数:', len(blds))
A = next(b for b in blds if b['id']=='pDX_A')
print('鼎新楼A: (%s, %s)' % (A['x'], A['y']))
for b in blds:
    if b['id'] in ('pSPORT_N1','pSPORT_W1','pSTAND','pBASKET','pTENNIS'):
        print('  %s %s (%s, %s)' % (b['id'], b['name'], b['x'], b['y']))
