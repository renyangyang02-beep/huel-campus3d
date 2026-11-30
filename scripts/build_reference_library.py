# -*- coding: utf-8 -*-
"""合并网页采集清单 + 官方图库清单 + 人工标注，生成统一参考素材库。

输出：
  output/ref_library/reference_library.json  统一标注数据
  output/ref_library/index.html              本地可筛选的看图标注页
  output/ref_library/README.md               素材来源与使用说明

用法: python scripts/build_reference_library.py
"""
import html
import json
import os
from collections import Counter
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(os.path.join(ROOT, '..', 'output', 'ref_library'))

# 地标关键字典：命中标题/标签即写入标注
LANDMARKS = {
    '图书馆': ['图书馆'], '明湖': ['明湖'], '鉴湖': ['鉴湖'],
    '经世亭': ['经世亭', '湖心亭'], '致远亭': ['致远亭'],
    '弘毅山': ['弘毅山'], '思源瀑': ['思源瀑', '瀑布'],
    '鼎新楼': ['鼎新楼', '科创中心', '科创楼'], '钟楼': ['钟楼'],
    '第一教学楼': ['第一教学楼', '文韬楼'], '第二教学楼': ['第二教学楼', '文锦楼'],
    '教学科研楼': ['教学科研楼', '博文楼', '教科楼'],
    '知行楼': ['知行楼', '综合实验楼'], '建树楼': ['建树楼'],
    '至善楼': ['至善楼', '行政楼'], '南门': ['南门'],
    '东体育场': ['东操场', '东体育场'], '西体育场': ['西操场', '西体育场'],
    '宿舍书院': ['宿舍', '书院', '静苑', '雅苑', '馨苑', '怡苑'],
    '食堂': ['食堂', '餐厅'], '银杏林': ['银杏'], '致远大草坪': ['致远', '草坪'],
    '荷花': ['荷花', '荷塘', '莲蓬'], '玉兰': ['玉兰'], '郁金香': ['郁金香'],
    '雪景': ['雪'], '二月兰': ['二月兰'], '油菜花': ['油菜花'],
}

# 位置关系：来自官方平面图、招生页与学校官微，作为标注模板
POSITION_TEMPLATES = {
    '图书馆': '校园南门中轴线上，中心位置；明湖在其东侧，鉴湖在教科楼西侧',
    '明湖': '图书馆东侧，湖中有经世亭，晚樱在湖西侧',
    '鉴湖': '教学科研楼西侧，夏季荷花',
    '鼎新楼': '校园东部，A/B 两座与钟楼相邻',
    '钟楼': '紧邻鼎新楼，红棕色竖板与圆形钟面',
    '第一教学楼': '图书馆南侧中轴西侧（文韬楼）',
    '第二教学楼': '图书馆南侧中轴东侧（文锦楼）',
    '教学科研楼': '图书馆东北侧（博文楼）',
    '知行楼': '图书馆北侧合院式综合实验楼，带内庭院水面',
    '弘毅山': '鉴湖北侧、乐学路以北，山顶致远亭，思源瀑在旁',
    '经世亭': '明湖东岸，钢结构玻璃圆顶',
    '东体育场': '校园东侧，靠近东门',
    '西体育场': '校园西侧',
    '银杏林': '西门内、第二商业街附近；11 月中旬金黄',
    '致远大草坪': '鼎新楼南侧大面积草坪',
    '二月兰': '校园东南角、弘毅山北',
    '油菜花': '校园东南角、鼎新楼旁',
    '郁金香': '图书馆北侧静雅广场',
}


def infer_view(title, tags, hint=''):
    s = ' '.join([title] + tags + [hint])
    if any(w in s for w in ['航拍', '鸟瞰', '俯瞰', '俯拍', '全景']):
        return 'aerial'
    if any(w in s for w in ['操场', '体育场', '运动会']):
        return 'aerial'
    return 'ground'


def infer_season(title, tags, hint=''):
    s = ' '.join([title] + tags + [hint])
    for season, words in [
        ('冬', ['雪', '冬', '枯树']),
        ('秋', ['秋', '银杏', '黄叶', '落叶', '金黄']),
        ('春', ['春', '玉兰', '樱花', '郁金香', '油菜花', '二月兰', '花海', '花']),
        ('夏', ['夏', '荷', '绿荫', '绿茵']),
    ]:
        if any(w in s for w in words):
            return season
    return hint or ''


def infer_landmarks(title, tags):
    s = ' '.join([title] + tags)
    found = []
    for name, words in LANDMARKS.items():
        if any(w in s for w in words):
            found.append(name)
    return found[:6]


def infer_position(landmarks, source):
    hits = [POSITION_TEMPLATES[k] for k in landmarks if k in POSITION_TEMPLATES]
    if not hits:
        return ''
    return '；'.join(dict.fromkeys(hits))[:220]


def infer_confidence(source, title, tags, manual):
    if manual:
        return 'high'
    s = ' '.join([title] + tags)
    if source == 'official_gallery':
        return 'high' if any(w in s for w in LANDMARKS) else 'medium'
    return 'low' if not any(w in s for w in LANDMARKS) else 'medium'


def main():
    web = json.load(open(os.path.join(BASE, 'manifest.json'), encoding='utf-8'))['items']
    gal = json.load(open(os.path.join(BASE, 'manifest_gallery.json'), encoding='utf-8'))['items']
    ann = json.load(open(os.path.join(BASE, 'annotations.json'), encoding='utf-8'))['items']

    # 明显不是校园照片的条目（校徽横幅、二维码海报、平台 logo、小程序贴纸）
    exclude = {'wx_aerial_2023_00', 'wx_aerial_2023_01', 'wx_aerial_2023_02',
               'sohu_spring_2024_00', 'sohu_spring_2024_15', 'dingxin_seasons_10'}

    items = []
    for e in web:
        if e['id'] in exclude:
            continue
        title = e.get('caption', '') or e.get('source_note', '')
        tags = [e.get('source_name', ''), e.get('view_hint', '')]
        manual = ann.get(e['id'], {})
        item = dict(
            id=e['id'], source='web', source_name=e['source_name'],
            source_url=e['source_url'], image_url=e['image_url'],
            file='images/' + e['file'], thumb='images/' + e['file'],
            title=e.get('caption') or e['source_name'],
            date=e.get('publish_date', ''), photographer='',
            width=e['width'], height=e['height'],
            tags=[], license='公开网页参考',
            view=manual.get('view') or infer_view(title, tags, e.get('view_hint', '')),
            season=manual.get('season') or infer_season(title, tags, e.get('season_hint', '')),
            landmarks=manual.get('landmarks') or infer_landmarks(title, tags),
            position=manual.get('position') or '',
            confidence=manual.get('confidence') or infer_confidence('web', title, tags, False),
            note=manual.get('note') or e.get('source_note', ''),
            annotated=bool(manual),
        )
        if not item['position']:
            item['position'] = infer_position(item['landmarks'], 'web')
        items.append(item)

    for e in gal:
        manual = ann.get(e['id'], {})
        title = e.get('title', '')
        tags = e.get('tags', [])
        item = dict(
            id=e['id'], source='official_gallery', source_name='HUEL光影集（学校官方）',
            source_url=e['source_url'], image_url=e['image_url'],
            file='gallery/' + e['file'], thumb='gallery/' + e['file'],
            title=title, date=(e.get('created_at') or '')[:10],
            photographer=e.get('photographer', ''),
            width=e['width'], height=e['height'], tags=tags,
            license=e.get('license', ''),
            view=manual.get('view') or infer_view(title, tags, e.get('view_hint', '')),
            season=manual.get('season') or infer_season(title, tags, e.get('season_hint', '')),
            landmarks=manual.get('landmarks') or infer_landmarks(title, tags),
            position=manual.get('position') or '',
            confidence=manual.get('confidence') or infer_confidence('official_gallery', title, tags, False),
            note=manual.get('note') or '',
            annotated=bool(manual),
        )
        if not item['position']:
            item['position'] = infer_position(item['landmarks'], 'official_gallery')
        items.append(item)

    # 未被人工标注但存在于 annotations.json 的 id 提示
    valid = {e['id'] for e in items}
    missing = [k for k in ann if k not in valid]
    if missing:
        print('WARN unused annotation ids:', missing)

    summary = dict(
        total=len(items),
        by_source=dict(Counter(e['source'] for e in items)),
        by_view=dict(Counter(e['view'] or '未标注' for e in items)),
        by_season=dict(Counter(e['season'] or '未标注' for e in items)),
        by_confidence=dict(Counter(e['confidence'] for e in items)),
        manually_annotated=sum(1 for e in items if e['annotated']),
    )
    out = dict(
        version=1,
        generated_at=datetime.now().strftime('%Y-%m-%d %H:%M'),
        coordinate_system='x 向东、y 向北、单位米；图书馆中心 (0,0)',
        usage='仅用于本地 3D 建模定位与季节配色校核，不对外分发图片',
        summary=summary,
        items=items,
    )
    json.dump(out, open(os.path.join(BASE, 'reference_library.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    # 本地看图页
    cards = []
    for e in items:
        cards.append(
            '<div class="card" data-view="{v}" data-season="{s}" data-conf="{c}">'
            '<img src="{f}" loading="lazy" alt="{t}">'
            '<div class="meta"><b>{id}</b> <span class="pill {c}">{c}</span>'
            '<div class="title">{t}</div>'
            '<div class="line">视角 {v} · 季节 {s} · {d}</div>'
            '<div class="line">地标：{lm}</div>'
            '<div class="line pos">{pos}</div>'
            '<div class="line"><a href="{u}" target="_blank" rel="noopener">来源</a> · {src}</div>'
            '</div></div>'.format(
                v=html.escape(e['view'] or '未标注'), s=html.escape(e['season'] or '未标注'),
                c=html.escape(e['confidence']), f=html.escape(e['file']),
                t=html.escape(e['title'] or ''), id=html.escape(e['id']),
                d=html.escape(e['date']), lm=html.escape('、'.join(e['landmarks']) or '—'),
                pos=html.escape(e['position'] or '—'), u=html.escape(e['source_url']),
                src=html.escape(e['source_name']),
            ))
    page = '''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>东校区航拍与街景参考库</title>
<style>
:root{color-scheme:light}body{margin:0;background:#f4f6f8;color:#1c2733;font:14px/1.5 -apple-system,"Microsoft YaHei",sans-serif}
header{position:sticky;top:0;z-index:5;background:#fff;padding:14px 20px;border-bottom:1px solid #dde4eb;box-shadow:0 2px 10px #0000000a}
h1{margin:0 0 10px;font-size:19px}.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
button{border:1px solid #c8d3de;background:#fff;border-radius:16px;padding:5px 12px;cursor:pointer;color:#25405b}
button.on{background:#1b5e8a;color:#fff;border-color:#1b5e8a}
#grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px;padding:18px}
.card{background:#fff;border:1px solid #dde4eb;border-radius:10px;overflow:hidden;box-shadow:0 1px 4px #0000000a}
.card img{width:100%;height:170px;object-fit:cover;display:block;background:#e8edf1}
.meta{padding:10px}.meta b{font-size:11px;color:#6a7b8b}.title{font-weight:600;margin:4px 0}
.line{color:#5b6b7a;font-size:12px}.pos{color:#365b78}
.pill{float:right;font-size:11px;padding:0 6px;border-radius:8px;background:#eef3f7;color:#456}
.pill.high{background:#e5f4e9;color:#26723f}.pill.low{background:#fff1e2;color:#9a5c14}
a{color:#1b5e8a}</style></head><body>
<header><h1>河南财经政法大学郑东校区 · 航拍与街景参考库</h1>
<div class="bar"><span>视角</span><button class="f on" data-k="view" data-v="">全部</button>
<button class="f" data-k="view" data-v="aerial">航拍</button><button class="f" data-k="view" data-v="ground">地面</button>
<span>季节</span><button class="f on" data-k="season" data-v="">全部</button>
<button class="f" data-k="season" data-v="春">春</button><button class="f" data-k="season" data-v="夏">夏</button>
<button class="f" data-k="season" data-v="秋">秋</button><button class="f" data-k="season" data-v="冬">冬</button>
<span id="count"></span></div></header><div id="grid">CARDS</div>
<script>
let f={view:'',season:''};
function apply(){let n=0;document.querySelectorAll('.card').forEach(c=>{
 let ok=(!f.view||c.dataset.view===f.view)&&(!f.season||c.dataset.season===f.season);
 c.style.display=ok?'':'none';if(ok)n++;});document.getElementById('count').textContent='显示 '+n+' 张';}
document.querySelectorAll('.f').forEach(b=>b.onclick=()=>{let k=b.dataset.k;f[k]=b.dataset.v;
 b.parentNode.querySelectorAll('[data-k="'+k+'"]').forEach(x=>x.classList.remove('on'));b.classList.add('on');apply();});
apply();
</script></body></html>'''
    open(os.path.join(BASE, 'index.html'), 'w', encoding='utf-8').write(page.replace('CARDS', ''.join(cards)))

    readme = '''# 东校区航拍与街景参考库

> 本地建模参考，不随网站发布，不对外分发图片。

- 统一清单：`reference_library.json`（{total} 张）
- 看图标注页：`index.html`（可按视角/季节筛选）
- 人工复核标注：`annotations.json`；其余条目由标题与标签自动推断
- 图片目录：`images/`（公开网页）、`gallery/`（学校官方图库）、`sheets/`（联系表）

## 来源构成
{sources}

## 视角 / 季节
{views} / {seasons}

## 已确认的定位关系
1. 图书馆在南门中轴线上，正门与台阶朝南，方形屋顶中央有天窗，明湖紧贴其东侧，湖中经世亭。
2. 第一/第二教学楼在图书馆南侧中轴两侧对称，与官方平面图和卫星底图一致；现有 p01/p02 轮廓无需平移。
3. 鉴湖在教学科研楼西侧；弘毅山在鉴湖北侧，致远亭与思源瀑在山上。
4. 鼎新楼 A/B 座与钟楼在校园东部；雪景航拍可确认五层结构与相邻关系。
5. 宿舍区在北部与东北部，东体育场在东侧，银杏林集中在西门内与第二商业街附近。
6. 校园整体朝向：卫星底图与现有世界坐标 (x 东、y 北) 一致，本次未做整体旋转或平移。

## 季节观察
- 春：新叶浅绿，玉兰/樱花/郁金香/二月兰/油菜花集中，色调明亮但绿量偏低。
- 夏：树冠浓密深绿，湖面荷叶，绿荫覆盖率高。
- 秋：金黄集中在银杏大道与湖岸；常绿树仍占多数，整体是绿中带金，不宜全园泛黄。
- 冬：多数落叶树只剩枝干，常绿骨架仍在；雪为局部覆盖，不建议整园纯白。

## 版权与用途
学校官方图库条目标注为 `CAMPUS_NON_COMMERCIAL`，仅作非商业建模参考；其他网页图片来自官方公众号、学校官网与主流媒体页面，均记录来源 URL 与日期。
'''.format(total=summary['total'], sources=summary['by_source'],
           views=summary['by_view'], seasons=summary['by_season'])
    open(os.path.join(BASE, 'README.md'), 'w', encoding='utf-8').write(readme)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print('->', os.path.join(BASE, 'reference_library.json'))


if __name__ == '__main__':
    main()
