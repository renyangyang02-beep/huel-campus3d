# -*- coding: utf-8 -*-
"""收集河南财经政法大学郑东校区(东校区)公开网页中的航拍/街景/四季照片，
建立本地参考素材库 + 可复核 manifest。

注意：
- 图片只作为建模参考，放在 output/ref_library（不进 web/，不对外分发）。
- manifest 记录来源 URL、发布日期、抓取时间、原始尺寸、季节线索和地标线索。
- 人工复核后的标注写入 output/ref_library/annotations.json，由 build_ref_annotations.py 合并。

用法: python scripts/collect_ref_library.py
"""
import io
import json
import os
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(os.path.join(ROOT, '..', 'output', 'ref_library'))
IMGDIR = os.path.join(BASE, 'images')
SHEETDIR = os.path.join(BASE, 'sheets')
os.makedirs(IMGDIR, exist_ok=True)
os.makedirs(SHEETDIR, exist_ok=True)

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122 Safari/537.36'

# 来源清单：全部为学校官方/官方媒体/主流媒体公开页面
SOURCES = [
    dict(id='wx_aerial_2023', name='招生办公众号·航拍风光篇', kind='wechat', date='2023-06-16',
         season='夏', view='aerial',
         url='http://mp.weixin.qq.com/s?__biz=MzA3MTAyNTQ4MQ==&mid=2727847870&idx=1&sn=92adada7fdeffe4baf99505a183efe8a&chksm=b9f1a08fb4f5859ea8f4cb2eee1b25b6a47bad9a472c698623706696781afba4b7b252bc2aeb',
         note='官方航拍文章，正文含3张静帧和一段视频；静帧优先用于屋顶/中轴定位'),
    dict(id='wx_scenery', name='学校公众号·校园风景篇', kind='wechat', date='2022-06',
         season='夏', view='ground',
         url='http://mp.weixin.qq.com/s?__biz=MjM5MTM0NjI1Mw==&mid=2650177419&idx=1&sn=a126703426325692661b253506f61355&chksm=bf3affdaf22501b931ae0e6d9335688381f9656e5c6f9fd72910d879332b2506cad5f277f515#rd',
         note='官方校园风景，图书馆/明湖/鉴湖/弘毅山/思源瀑布'),
    dict(id='wx_buildings_2025', name='校团委·新生楼宇图鉴', kind='wechat', date='2025',
         season='秋', view='ground',
         url='http://mp.weixin.qq.com/s?__biz=MzA4MDM4OTQxNw==&mid=2651412976&idx=1&sn=945360667c6eb36ddc5c6e30023830b8&chksm=8522e9a6dd9466b7ac523f14424b994036662e1e95fb535714ffeb96ffcbda2366b0a42f1c39#rd',
         note='含楼宇名称对照，可校验中文名与建筑对应关系'),
    dict(id='wx_freshman_2026', name='校园自媒体·新生打卡图鉴', kind='wechat', date='2026',
         season='夏', view='ground',
         url='http://mp.weixin.qq.com/s?__biz=MzE5ODc2NzMzNg==&mid=2247483907&idx=1&sn=f74e75284aaedc5d7cf5155044ed5903&chksm=97a46aac40c11cf5b30caaa3c1de80654d201f68f4055cea6b8e7e801889d2c65e0bbe9cd631#rd',
         note='含图书馆实拍与校园全景描述，来源非学校官方，仅作辅助'),
    dict(id='sohu_spring_2024', name='搜狐·语文课本封面(学校图片库)', kind='generic', date='2024-03-04',
         season='春', view='ground',
         url='https://www.sohu.com/a/761665369_121124345',
         note='14处地标标注：南门/花海/第一教学楼/绿荫小径/第二食堂/花廊/致远亭/教学科研楼/鉴湖/东体育场/弘毅坡/图书馆/经世亭'),
    dict(id='dingxin_seasons', name='顶端新闻·财大四季花事', kind='generic', date='2026-03',
         season='四季', view='ground',
         url='https://www.dingxinwen.cn/news/145CD4E649BA4E78',
         note='按月份/地点标注花期，是季节植被颜色与位置的重要参考'),
    dict(id='sina_spring', name='新浪·校园春景', kind='generic', date='2025-12',
         season='春', view='ground',
         url='https://www.sina.cn/news/detail/5285089284195431.html',
         note='弘毅山/明湖/思源瀑/知行楼/鼎新楼/博文楼春季实拍；原图来自小红书已授权'),
    dict(id='huel_env_spring', name='学校官网·环境育人调研', kind='generic', date='2025-04',
         season='春', view='ground',
         url='https://www.huel.edu.cn/info/1405/9208.htm',
         note='官方页面：二月兰油菜花(校园东南角)、静雅广场郁金香(图书馆北)、博洽书院紫荆、弘毅山海棠、明湖鉴湖垂柳樱花'),
    dict(id='haedu_scenery', name='河南招生考试信息网·校园环境', kind='generic', date='2025-03-26',
         season='四季', view='mixed',
         url='https://10484.gaokao.haedu.cn/strategy/style/2025/0326/74133.html',
         note='春夏秋冬文字描述与配图，可用于整体氛围校核'),
    dict(id='haedu_campus', name='河南招生考试信息网·三大校区', kind='generic', date='2025-03-26',
         season='夏', view='mixed',
         url='https://10484.gaokao.haedu.cn/strategy/style/2025/0326/74134.html',
         note='郑东/文北/文南对照图，确认只看郑东校区'),
]

SKIP_PAT = re.compile(r'(logo|icon|wxfrom|qrcode|erweima|weixin|appmsg|footer|nav_|list_box|default/|sina\.png|loading|placeholder|avatar|headimg)', re.I)


def fetch(url, referer=None):
    req = urllib.request.Request(url, headers={
        'User-Agent': UA,
        'Referer': referer or urllib.parse.urljoin(url, '/'),
        'Accept-Language': 'zh-CN,zh;q=0.9',
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def extract_urls(html, src):
    html = html.replace('\\/', '/')
    pats = [
        r'data-src=["\']([^"\']+)',
        r'data-original=["\']([^"\']+)',
        r'<img[^>]+src=["\']([^"\']+)',
        r'"(?:murl|original|url|picUrl|imageUrl)"\s*:\s*"([^"]+?\.(?:jpg|jpeg|png|webp)[^"]*)"',
    ]
    out = []
    for p in pats:
        out += re.findall(p, html, re.I)
    clean = []
    for u in out:
        u = u.replace('&amp;', '&').strip()
        if u.startswith('//'):
            u = 'https:' + u
        if not u.startswith('http'):
            u = urllib.parse.urljoin(src, u)
        # 微信 qpic 图片路径没有扩展名，格式写在 wx_fmt 查询参数里
        is_img = (re.search(r'\.(jpg|jpeg|png|webp)', u, re.I)
                  or re.search(r'[?&]wx_fmt=(?:jpeg|jpg|png|webp)', u, re.I))
        if is_img and not SKIP_PAT.search(u):
            clean.append(u)
    # 去重保序
    seen, uniq = set(), []
    for u in clean:
        key = u.split('?')[0]
        if key in seen:
            continue
        seen.add(key)
        uniq.append(u)
    return uniq


def caption_near(html, url):
    """尝试从图片标签附近抓 alt/title，或从 HTML 中该 URL 前后抓中文短句。"""
    key = os.path.basename(url.split('?')[0])[:24]
    i = html.find(key)
    if i < 0:
        return ''
    chunk = html[max(0, i - 500):i + 500]
    m = re.search(r'alt=["\']([^"\']{1,60})["\']', chunk)
    if m and re.search(r'[\u4e00-\u9fa5]', m.group(1)):
        return m.group(1)
    return ''


def download(u, path, referer):
    req = urllib.request.Request(u, headers={'User-Agent': UA, 'Referer': referer})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    im = Image.open(io.BytesIO(data)).convert('RGB')
    if im.width < 320 or im.height < 220:
        return None
    # 限制体积：长边 1800，JPEG 质量 86
    if max(im.size) > 1800:
        im.thumbnail((1800, 1800), Image.LANCZOS)
    im.save(path, 'JPEG', quality=86, optimize=True)
    return im.size


def sheet(entries, name):
    if not entries:
        return
    tw, th, cols = 260, 196, 5
    rows = (len(entries) + cols - 1) // cols
    canvas = Image.new('RGB', (cols * tw, rows * (th + 42)), 'white')
    d = ImageDraw.Draw(canvas)
    for i, e in enumerate(entries):
        p = os.path.join(IMGDIR, e['file'])
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert('RGB')
        im.thumbnail((tw - 8, th - 8))
        x = (i % cols) * tw + 4
        y = (i // cols) * (th + 42) + 4
        canvas.paste(im, (x, y))
        label = e['id']
        d.text((x + 2, y + th), label, fill='black')
        cap = (e.get('caption') or '')[:22]
        d.text((x + 2, y + th + 16), cap, fill='#444')
    out = os.path.join(SHEETDIR, name + '_sheet.jpg')
    canvas.save(out, quality=88)
    print('SHEET', out)


def main():
    manifest = []
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    for src in SOURCES:
        print('\nSOURCE', src['id'])
        try:
            raw = fetch(src['url'])
            html = raw.decode('utf-8', 'ignore')
        except Exception as e:
            print('  fetch failed', repr(e)[:120])
            continue
        urls = extract_urls(html, src['url'])
        if src['kind'] == 'wechat':
            # 微信正文 livereload 图片，data-src 已抓到；只保留 mmbiz qpic
            urls = [u for u in urls if 'qpic.cn' in u or 'qq.com' in urllib.parse.urlparse(u).netloc]
        print('  candidates', len(urls))
        saved = []
        for i, u in enumerate(urls):
            ext = '.jpg'
            fn = '%s_%02d%s' % (src['id'], i, ext)
            path = os.path.join(IMGDIR, fn)
            try:
                if os.path.exists(path):
                    im = Image.open(path)
                    size = im.size
                else:
                    size = download(u, path, src['url'])
                if not size:
                    continue
            except Exception as e:
                print('  skip', i, repr(e)[:80])
                continue
            saved.append(dict(
                id='%s_%02d' % (src['id'], i),
                file=fn,
                source_id=src['id'],
                source_name=src['name'],
                source_url=src['url'],
                image_url=u,
                publish_date=src['date'],
                captured_at=now,
                width=size[0], height=size[1],
                season_hint=src['season'],
                view_hint=src['view'],
                caption=caption_near(html, u),
                source_note=src['note'],
                # 以下由 annotations.json 人工复核覆盖
                view='', season='', landmarks=[], position='', confidence='', note=''
            ))
        print('  saved', len(saved))
        manifest += saved
        sheet(saved, src['id'])

    path = os.path.join(BASE, 'manifest.json')
    json.dump(dict(generated_at=now,
                   note='公开网页参考素材，仅用于本地建模定位与季节校核，不对外分发；人工标注见 annotations.json',
                   sources=[{k: v for k, v in s.items() if k != 'url'} | dict(url=s['url']) for s in SOURCES],
                   items=manifest),
              open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    sheet(manifest, 'ALL')
    print('TOTAL', len(manifest), '->', path)


if __name__ == '__main__':
    main()
