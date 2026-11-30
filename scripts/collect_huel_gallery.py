# -*- coding: utf-8 -*-
"""从河南财经政法大学官方「HUEL光影集」校园共享图库采集参考照片。

公开 API: https://image.huel.edu.cn/api/photos?search=<kw>&limit=<n>&page=<p>
每条记录含 title / tags / photographer / createdAt / mediumKey 等原始元数据。
图片仅保存到 output/ref_library/gallery，作为建模参考，不对外分发。

用法: python scripts/collect_huel_gallery.py
"""
import io
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(os.path.join(ROOT, '..', 'output', 'ref_library'))
IMGDIR = os.path.join(BASE, 'gallery')
SHEETDIR = os.path.join(BASE, 'sheets')
os.makedirs(IMGDIR, exist_ok=True)
os.makedirs(SHEETDIR, exist_ok=True)

API = 'https://image.huel.edu.cn/api/'
SITE = 'https://image.huel.edu.cn'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122 Safari/537.36'

# 关键词分组：航拍定位 → 建筑单体 → 四季植被
QUERIES = [
    ('aerial', '航拍'),
    ('panorama', '全景'),
    ('scenery', '校园风光'),
    ('library', '图书馆'),
    ('dingxin', '鼎新楼'),
    ('teaching', '教学楼'),
    ('lake', '明湖'),
    ('ginkgo', '银杏'),
    ('snow', '雪漫财大'),
    ('summer', '夏日'),
    ('spring', '春'),
    ('autumn', '秋日'),
]


def api_get(path):
    req = urllib.request.Request(API + path, headers={'User-Agent': UA, 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode('utf-8', 'ignore'))


def fetch_img(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Referer': SITE + '/'})
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.read()


def make_sheet(entries, name):
    if not entries:
        return
    tw, th, cols = 250, 190, 5
    rows = (len(entries) + cols - 1) // cols
    canvas = Image.new('RGB', (cols * tw, rows * (th + 40)), 'white')
    d = ImageDraw.Draw(canvas)
    for i, e in enumerate(entries):
        p = os.path.join(IMGDIR, e['file'])
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert('RGB')
        im.thumbnail((tw - 8, th - 8))
        x = (i % cols) * tw + 4
        y = (i // cols) * (th + 40) + 4
        canvas.paste(im, (x, y))
        d.text((x + 2, y + th + 2), e['id'], fill='black')
        d.text((x + 2, y + th + 18), (e.get('title') or '')[:20], fill='#444')
    out = os.path.join(SHEETDIR, name + '_sheet.jpg')
    canvas.save(out, quality=88)
    print('SHEET', out)


def main():
    allitems, bygroup = [], {}
    seen = set()
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    for group, kw in QUERIES:
        print('\nQUERY', group, kw)
        try:
            j = api_get('photos?' + urllib.parse.urlencode({'search': kw, 'limit': 100, 'page': 1}))
        except Exception as e:
            print('  query failed', repr(e)[:120])
            continue
        data = j.get('data', []) or []
        print('  results', len(data))
        saved = []
        for x in data:
            pid = x.get('id')
            if not pid or pid in seen:
                continue
            key = x.get('mediumKey') or x.get('thumbnailKey') or x.get('storageKey')
            if not key:
                continue
            seen.add(pid)
            fn = 'g_%s_%s.jpg' % (group, pid[:12])
            path = os.path.join(IMGDIR, fn)
            try:
                if os.path.exists(path):
                    im = Image.open(path)
                    size = im.size
                else:
                    raw = fetch_img(SITE + key)
                    im = Image.open(io.BytesIO(raw)).convert('RGB')
                    im.save(path, 'JPEG', quality=85, optimize=True)
                    size = im.size
            except Exception as e:
                print('  img failed', pid, repr(e)[:70])
                continue
            tags = [t.get('tag', {}).get('name', '') for t in (x.get('tags') or [])]
            title = x.get('title') or ''
            # 由关键词组 + 标题/标签推断季节和视角（仅作初筛，后续人工复核）
            season = ''
            for s, words in [('冬', ['雪', '冬']), ('秋', ['秋', '银杏', '黄叶', '落叶']),
                             ('春', ['春', '花', '玉兰', '樱花', '郁金香']), ('夏', ['夏', '荷', '绿荫'])]:
                if any(w in title or any(w in t for t in tags) for w in words):
                    season = s
                    break
            view = 'aerial' if any(w in title or any(w in t for t in tags) for w in ['航拍', '鸟瞰', '全景']) else 'ground'
            e = dict(
                id='g_%s_%s' % (group, pid[:12]),
                photo_id=pid, file=fn, group=group, keyword=kw,
                title=title,
                photographer=(x.get('photographer') or {}).get('nickname', ''),
                created_at=x.get('createdAt', ''),
                license=x.get('licenseType', ''),
                width=size[0], height=size[1],
                tags=tags,
                image_url=SITE + key,
                original_url=SITE + (x.get('storageKey') or ''),
                source_url=SITE + '/photo/' + pid,
                season_hint=season, view_hint=view,
                captured_at=now,
                view='', season='', landmarks=[], position='', confidence='', note=''
            )
            saved.append(e)
        print('  saved', len(saved))
        bygroup[group] = saved
        allitems += saved
        make_sheet(saved, 'gallery_' + group)

    path = os.path.join(BASE, 'manifest_gallery.json')
    json.dump(dict(generated_at=now,
                   note='官方校园共享图库公开图片，仅用于本地建模定位与季节校核；人工标注见 annotations.json',
                   api=API, queries=[dict(group=g, keyword=k) for g, k in QUERIES],
                   items=allitems),
              open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    make_sheet(allitems, 'gallery_ALL')
    print('TOTAL', len(allitems), '->', path)


if __name__ == '__main__':
    main()
