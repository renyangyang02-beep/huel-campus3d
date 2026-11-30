# -*- coding: utf-8 -*-
"""v23：按官方资料与用户现场核实，修正图书馆与鼎新楼的数据。

图书馆：地上 12 层 / 建筑高度 60.06m / 一层报告厅 / 二层起阅览 / 正面 28 级大台阶。
鼎新楼：学校官网明确地上 5 层、总建筑面积约 33775㎡；按官网开工仪式背景中的官方
效果图重建 A/B 两座（左橙红报告厅+钟塔，右灰框橙色竖带），替代旧版 13/11 层玻璃塔。
"""
import json
import math
import os
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(ROOT, '..', 'output'))
WEB = os.path.abspath(os.path.join(ROOT, '..', 'web'))
PUB_WEB = os.path.abspath(os.path.join(ROOT, '..', 'publish', 'web'))

LAT0, LON0 = 34.7837, 113.8206
MX = 111320.0 * math.cos(math.radians(LAT0))

LIBRARY = {
    'height': 60,
    'z': 30,
    'floorH': 5.0,
    'desc': ('郑东校区标志性图书馆，官方资料：地下1层、地上12层、建筑高度约60米。'
             '一层为报告厅与门厅，二层起为阅览区；正面设28级大台阶通往二层主入口，'
             '背面衔接大报告厅体量。'),
    'verify_height': '官方建设资料：地上12层、建筑高度60.06米；现场核实二层主入口与28级台阶',
}

INNOVATION = {
    'pDX_A': {
        'name': '鼎新楼A座（大学生科创中心·报告厅）',
        'pts': [[160.0, 145.0], [220.0, 145.0], [220.0, 205.0], [160.0, 205.0]],
        'height': 21,
        'floors': 5,
        'z': 10.5,
        'desc': ('鼎新楼A座，大学生科创中心西侧体量。按学校官网开工仪式官方效果图重建：'
                 '橙红报告厅/音乐厅体量、白色竖肋、屋顶设备块与钟塔；官方资料为地上5层，'
                 '总建筑面积约33775㎡。'),
    },
    'pDX_B': {
        'name': '鼎新楼B座（大学生科创中心·实训楼）',
        'pts': [[230.0, 145.0], [285.0, 145.0], [285.0, 205.0], [230.0, 205.0]],
        'height': 21,
        'floors': 5,
        'z': 10.5,
        'desc': ('鼎新楼B座，大学生科创中心东侧体量。按学校官网开工仪式官方效果图重建：'
                 '灰色框架、橙红竖带、玻璃首层大堂与屋顶天窗；官方资料为地上5层。'),
    },
}

PHOTO = {
    'id': 'dingxin_render',
    'file': 'dingxin_official.jpg',
    'title': '鼎新楼·大学生科创中心（学校官方效果图）',
    'desc': ('学校官网开工仪式背景中的官方效果图：A/B两座、地上五层，A座为橙红体量与钟塔，'
             'B座为灰框橙色竖带；中央设下沉广场台阶。非实景照片。'),
    'bids': ['pDX_A', 'pDX_B'],
    'kind': 'render',
    'scope': 'building',
}


def latlon(x, y):
    return round(LAT0 + y / 111320.0, 6), round(LON0 + x / MX, 6)


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def save(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def update_buildings(path):
    data = load(path)
    buildings = data['buildings'] if isinstance(data, dict) else data
    for b in buildings:
        bid = b.get('id')
        if bid == 'p07':
            b.update({k: v for k, v in LIBRARY.items() if k not in ('verify_height',)})
            if isinstance(b.get('verify'), dict):
                b['verify']['height'] = LIBRARY['verify_height']
        elif bid in INNOVATION:
            cfg = INNOVATION[bid]
            pts = cfg['pts']
            cx = round(sum(p[0] for p in pts) / len(pts), 1)
            cy = round(sum(p[1] for p in pts) / len(pts), 1)
            lat, lon = latlon(cx, cy)
            b['name'] = cfg['name']
            b['pts'] = pts
            b['x'], b['y'] = cx, cy
            b['lat'], b['lon'] = lat, lon
            b['height'] = cfg['height']
            b['floors'] = cfg['floors']
            b['floorH'] = 4.2
            b['z'] = cfg['z']
            b['desc'] = cfg['desc']
            if isinstance(b.get('verify'), dict):
                b['verify']['height'] = '学校官网/招标公告：地上5层、地下局部1层、总建筑面积约33775㎡'
                b['verify']['photo'] = '学校官网开工仪式官方效果图（非实景）'
                b['verify']['plan'] = '方位推断（官方旧平面图未标该楼；位置按卫星图空地复核）'
    save(path, data)


def update_photos(path):
    data = load(path)
    for i, p in enumerate(data.get('photos', [])):
        if p.get('id') == 'dingxin_render':
            data['photos'][i] = dict(PHOTO)
            break
    else:
        data.setdefault('photos', []).append(dict(PHOTO))
    save(path, data)
    return data


def update_photo_library(path):
    data = load(path)
    lib = data.setdefault('photoLibrary', [])
    for i, p in enumerate(lib):
        if p.get('pid') == 'dingxin_render' or p.get('id') == 'dingxin_render':
            q = dict(PHOTO)
            q['pid'] = 'dingxin_render'
            q['src'] = './realphotos/' + PHOTO['file']
            q['cap'] = PHOTO['title'] + ' · ' + PHOTO['desc']
            lib[i] = q
            break
    for b in data.get('buildings', []):
        if b.get('id') in INNOVATION:
            q = dict(PHOTO)
            q['src'] = './realphotos/' + PHOTO['file']
            q['cap'] = PHOTO['title'] + ' · ' + PHOTO['desc']
            b['photos'] = [q]
    save(path, data)


def main():
    # 效果图文件已在站点中；这里只同步数据。
    for path in (os.path.join(OUT, 'buildings_v21.json'),
                 os.path.join(WEB, 'buildings.json'),
                 os.path.join(PUB_WEB, 'buildings.json')):
        if os.path.exists(path):
            update_buildings(path)
            print('updated', path)
    photos_path = os.path.join(WEB, 'photos.json')
    update_photos(photos_path)
    shutil.copyfile(photos_path, os.path.join(PUB_WEB, 'photos.json'))
    print('updated', photos_path)
    for path in (os.path.join(WEB, 'buildings.json'), os.path.join(PUB_WEB, 'buildings.json')):
        update_photo_library(path)
        print('photoLibrary synced', path)


if __name__ == '__main__':
    main()
