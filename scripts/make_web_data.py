# -*- coding: utf-8 -*-
"""把建模数据(buildings_vXX.json, pts世界坐标)转成网页所需格式:
补 x/y(建筑中心, y向北为正) 和 lat/lon(由campus原点反算)。
网页 index.html 大量依赖 b.x/b.y 做飞行定位/标签/小地图pin,
selectBuilding 还用 b.lat.toFixed(6)/b.lon.toFixed(6) —— 缺这些字段会抛异常导致点击速览无反应。
用法: python scripts/make_web_data.py [版本号, 默认v16]
      python scripts/make_web_data.py v21 --recompute   # 强制按 pts 重算 x/y/lat/lon

注意：网页 buildings.json 里有些字段（hasInterior/floorH/z/facade 等）是网页侧
人工补充的，建模源 buildings_vXX.json 里没有。默认从旧网页数据合并保留这些字段，
避免重新生成后"进入内部查看"等功能失效。只有显式加 --recompute 才重算坐标。
"""
import json, os, sys, math

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(ROOT, '..', 'output'))
WEB = os.path.abspath(os.path.join(ROOT, '..', 'web'))
ver = sys.argv[1] if len(sys.argv) > 1 else 'v16'

src = os.path.join(OUT, 'buildings_%s.json' % ver)
d = json.load(open(src, encoding='utf-8'))
campus = d['campus']
lat0, lon0 = campus['lat0'], campus['lon0']

def to_latlon(x, y):
    # x: 东向米, y: 北向米 (相对原点)
    lat = lat0 + y / 111320.0
    lon = lon0 + x / (111320.0 * math.cos(math.radians(lat0)))
    return round(lat, 6), round(lon, 6)

WEB_JSON = os.path.join(WEB, 'buildings.json')
force_recompute = '--recompute' in sys.argv
old_by_id = {}
old_campus = {}
if os.path.exists(WEB_JSON):
    try:
        old_data = json.load(open(WEB_JSON, encoding='utf-8'))
        old_campus = old_data.get('campus', {})
        old_by_id = {x['id']: x for x in old_data.get('buildings', [])}
    except Exception as e:
        print('警告：读取旧网页数据失败，将按建模源重算：', e)
for k, v in old_campus.items():
    d['campus'].setdefault(k, v)  # 网页侧已核实的总说明不被源数据覆盖

# 实景照片：全站唯一数据源 web/photos.json，按画面题字逐张核对后归属到具体建筑。
PHOTOS_JSON = os.path.join(WEB, 'photos.json')
pdata = {'photos': []}
if os.path.exists(PHOTOS_JSON):
    pdata = json.load(open(PHOTOS_JSON, encoding='utf-8'))

# 把照片主数据整体挂进输出，供实景打卡/相册等按 scope 取用（统一数据源）。
# 统一补 src/pid 字段，让页面 photosByIds 与信息卡 b.photos 结构一致。
_plib = []
for p in pdata.get('photos', []):
    q = dict(p)
    q['pid'] = p.get('id', p.get('pid', ''))
    q['src'] = './realphotos/' + p['file']
    q['cap'] = p.get('title', '') + ' · ' + p.get('desc', '')
    _plib.append(q)
d['photoLibrary'] = _plib

for b in d['buildings']:
    pts = b['pts']
    cx = round(sum(p[0] for p in pts) / len(pts), 1)
    cy = round(sum(p[1] for p in pts) / len(pts), 1)
    lat, lon = to_latlon(cx, cy)
    ob = old_by_id.get(b['id'])
    if ob:
        # 保留网页侧已核对/人工补充的字段
        for k, v in ob.items():
            if k not in b:
                b[k] = v
    if force_recompute or not ob:
        b['x'], b['y'] = cx, cy
        b['lat'], b['lon'] = lat, lon
    else:
        # 默认保留旧坐标，避免小数位变化造成无意义 diff
        for k in ('x', 'y', 'lat', 'lon'):
            if k in ob:
                b[k] = ob[k]

# culture/functional 兜底(个别老建筑缺)
for b in d['buildings']:
    b.setdefault('culture', b['name'])
    b.setdefault('functional', '')

# 博文楼是教学科研楼，原 kind=office 会让页面把它显示成"办公/行政"，按官方图名称纠正。
# 注意：这里只改网页元数据，不影响已导出的 GLB 体块与立面。
for b in d['buildings']:
    if b['id'] == 'p13':
        b['kind'] = 'classroom'

# 为每栋楼生成 photos 数组（src/cap/kind），页面信息卡直接读取，不再按 kind 猜测。
photo_by_bid = {}
fallback_photos = []
for p in pdata['photos']:
    item = {'src': './realphotos/' + p['file'], 'cap': p['title'] + ' · ' + p['desc'],
            'title': p['title'], 'desc': p['desc'], 'kind': p.get('kind', 'real'),
            'scope': p.get('scope', 'building'), 'pid': p['id']}
    if p.get('scope') == 'campus':
        fallback_photos.append(item)
    for bid in p.get('bids', []):
        photo_by_bid.setdefault(bid, []).append(item)

# 数据可信度：把"哪里准、哪里只是示意"明确写进数据，页面直接展示给学生。
# 规则来源见 README「数据说明」与 output/key_refs/ 官方平面图。
def photo_status(b):
    plist = photo_by_bid.get(b['id'], [])
    if not plist:
        return '暂无可确认的单体实景，页面展示校园全景'
    if all(p['kind'] == 'render' for p in plist):
        return '3D模型批量渲染图（非实景；轮廓依据官方平面图，高度/材质为示意）'
    if any(p['kind'] == 'real' for p in plist):
        # 至善楼所挂为"办公楼实景"，画面无清晰题字，楼名归属待考，措辞需保守
        if b['id'] == 'p00':
            return '办公楼实景（楼名题字未辨认，归属待考）'
        return '实景照片已逐张核实（按楼体题字/招牌归属）'
    return '暂无可确认的单体实景'

def verify_info(b):
    bid = b['id']
    if bid.startswith('pDX'):
        plan = '方位推断（官方旧图未标该楼）'
        plan_level = 'inferred'
    elif bid in ('p12', 'pZX', 'pHOSP', 'pLOGI', 'pKIND', 'pBATH', 'pDXSY', 'pDXSY2', 'pDXSY3'):
        plan = '官方平面图标注 + 坐标复核'
        plan_level = 'medium'
    else:
        plan = '官方平面图配准（米级）'
        plan_level = 'high'
    return {
        'plan': plan,
        'planLevel': plan_level,
        'height': '楼层/高度按常见层数示意，非测绘成果',
        'photo': photo_status(b),
    }

KIND_TAGS = {
    'library': ['自习', '研讨', '展览'],
    'classroom': ['上课', '自习'],
    'lab': ['实验', '科研'],
    'office': ['行政服务'],
    'canteen': ['餐饮', '生活服务'],
    'dorm': ['住宿', '书院社区'],
    'innovation': ['创新创业', '学科交叉'],
    'gate': ['出入口', '打卡'],
    'commercial': ['生活服务', '商业'],
    'gym': ['体育', '训练'],
    'activity': ['学生活动'],
}
for b in d['buildings']:
    b['verify'] = verify_info(b)
    b['tags'] = KIND_TAGS.get(b.get('kind'), ['校园地标'])
    # 单体照片优先；无单体照片的楼给校园全景兜底（明确标注非该楼实景）
    own = photo_by_bid.get(b['id'], [])
    if own:
        b['photos'] = own
    else:
        b['photos'] = [dict(p, cap='校园全景（非本楼实景）· ' + p['cap']) for p in fallback_photos]

# 默认保持网页数据结构不变：不把建模源的中间字段（facade/roof/plan_idx...）带进网页。
if old_by_id and not force_recompute:
    for i, b in enumerate(d['buildings']):
        ob = old_by_id.get(b['id'])
        if not ob:
            continue
        keep = {k: b.get(k, v) for k, v in ob.items()}
        keep['verify'] = b['verify']
        keep['tags'] = b['tags']
        keep['photos'] = b['photos']  # 照片由主数据刷新，不保留旧的按类型猜测结果
        if b['id'] == 'p13':
            keep['kind'] = 'classroom'
        d['buildings'][i] = keep
    if old_campus:
        d['campus'] = {k: d['campus'].get(k, v) for k, v in old_campus.items()}

for dst in [os.path.join(WEB, 'buildings.json'),
            os.path.abspath(os.path.join(ROOT, '..', 'publish', 'web', 'buildings.json'))]:
    json.dump(d, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print('wrote', dst)

# 照片主数据也同步到 publish，供相册页与信息卡共用同一份数据
if os.path.exists(PHOTOS_JSON):
    import shutil
    pub_photos = os.path.abspath(os.path.join(ROOT, '..', 'publish', 'web', 'photos.json'))
    shutil.copyfile(PHOTOS_JSON, pub_photos)
    print('wrote', pub_photos)

print('建筑数', len(d['buildings']))
for b in d['buildings'][:3]:
    print(' ', b['id'], b['name'], 'x=%.1f y=%.1f' % (b['x'], b['y']),
          'lat=%.6f lon=%.6f' % (b['lat'], b['lon']))
