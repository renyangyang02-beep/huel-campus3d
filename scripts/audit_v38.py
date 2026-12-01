#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v38：数据溯源标注 + 自检（只读网页数据，不碰建模源）

来源：三份外部建议报告（2026-11-30）均建议
  - 按栋分配精度：10 栋地标做照片级，其余位置/体量对即可
  - 给高度、轮廓标来源，让人看得出哪些核准、哪些示意
  - 加一个数据自检脚本，检查字段完整性/高度合理性/坐标范围

本脚本做两件事：
  1) 给 web/buildings.json 补结构化溯源字段（完全从已有 verify/照片派生，不新增猜测）
  2) 自检并输出报告

字段说明（全部是派生标注，不是新测绘）：
  height_source      assumed / photo / public   ——取自已有 verify.height 文本
  outline_source     轮廓来源文本               ——取自已有 footprint_source 或官方平面图
  precision_level    A(地标) / B(主要) / C(背景) ——按下面明确规则
  has_real_photo     是否有非渲染图照片

运行：python scripts/audit_v38.py
同步：脚本会把 web/buildings.json 复制到 publish/web/buildings.json
"""
import json, os, shutil, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, 'web')
PUB = os.path.join(ROOT, 'publish', 'web')
SRC = os.path.join(WEB, 'buildings.json')

# A 级地标：有可核实实景/官方效果图，或是使用者最关注的地标。
# 名单依据：web/realphotos/ 中实际存在的实景照片 + README 重点建筑 + 用户反馈重点。
A_LEVEL_IDS = {
    'p07',    # 图书馆（正立面实景）
    'p13',    # 教学科研楼·博文楼（重点地标）
    'p12',    # 建树楼（实景照片）
    'pDX_A',  # 鼎新楼A座（官方效果图）
    'pDX_B',  # 鼎新楼B座（官方效果图）
    'pZX',    # 综合实验楼·知行楼（实景照片）
    'p19',    # 第三餐厅（实景照片）
    'p17',    # 第二餐厅（实景照片）
    'p00',    # 行政办公楼·至善楼（实景照片，题字归属待考）
    'pGateS', # 南门（实景照片）
}


def derive_height_source(note):
    """从已有文字标注派生，不新增任何判断。"""
    n = str(note or '')
    if '照片' in n:
        return 'photo'
    if '资料' in n:
        return 'public'
    return 'assumed'


def has_real_photo(b):
    for p in b.get('photos', []):
        src = str(p.get('src', ''))
        if src and 'renders' not in src:
            return True
    return False


def annotate(b):
    v = b.get('verify') or {}
    b['height_source'] = derive_height_source(v.get('height'))
    b['outline_source'] = b.get('footprint_source') or '官方《郑东校区平面图》配准轮廓'
    b['outline_level'] = v.get('planLevel') or 'high'
    b['has_real_photo'] = has_real_photo(b)
    if b['id'] in A_LEVEL_IDS:
        b['precision_level'] = 'A'
    elif b.get('kind') != 'dorm':
        b['precision_level'] = 'B'
    else:
        b['precision_level'] = 'C'
    return b


def check(bs):
    """返回 (问题列表, 统计 dict)"""
    problems = []
    ids = [b.get('id') for b in bs]
    for k, n in collections.Counter(ids).items():
        if n > 1:
            problems.append(f'重复 id：{k} × {n}')

    need = ['id', 'name', 'floors', 'height', 'pts', 'x', 'y']
    for b in bs:
        bid = b.get('id', '?')
        for k in need:
            if k not in b or b[k] is None:
                problems.append(f'{bid}: 缺字段 {k}')

        pts = b.get('pts') or []
        if len(pts) < 3:
            problems.append(f'{bid}: 轮廓点数 < 3')
        else:
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            if max(xs) - min(xs) < 1 or max(ys) - min(ys) < 1:
                problems.append(f'{bid}: 轮廓包围盒过小')

        # 网页坐标应等于轮廓中心（两源一致性的核心检查）
        if len(pts) >= 3 and b.get('x') is not None and b.get('y') is not None:
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            if abs(cx - b['x']) > 1.5 or abs(cy - b['y']) > 1.5:
                problems.append(f'{bid}: 网页中心与轮廓中心偏差 >1.5m '
                                f'(pts=({cx:.1f},{cy:.1f}), json=({b["x"]:.1f},{b["y"]:.1f}))')

        f = b.get('floors'); h = b.get('height')
        if isinstance(f, (int, float)) and isinstance(h, (int, float)):
            if h <= 0 or f <= 0:
                problems.append(f'{bid}: 高度/层数非正数')
            else:
                per = h / f
                # 门楼/体育馆/活动中心是大空间，层高天然高于普通楼层，单独放宽
                hi = 15.0 if b.get('kind') in ('gate', 'gym', 'activity') else 6.0
                if not (2.5 <= per <= hi):
                    problems.append(f'{bid}: 层高异常 {per:.2f}m (h={h}, floors={f}, kind={b.get("kind")})')
        if b.get('lat') is not None and not (30 < b['lat'] < 40):
            problems.append(f'{bid}: 纬度超出河南范围 {b["lat"]}')
        if b.get('lon') is not None and not (110 < b['lon'] < 117):
            problems.append(f'{bid}: 经度超出河南范围 {b["lon"]}')

    stats = {
        'total': len(bs),
        'levels': dict(collections.Counter(b.get('precision_level') for b in bs)),
        'height_source': dict(collections.Counter(b.get('height_source') for b in bs)),
        'real_photo': sum(1 for b in bs if b.get('has_real_photo')),
        'floors': dict(collections.Counter(b.get('floors') for b in bs)),
    }
    return problems, stats


def main():
    data = json.load(open(SRC, encoding='utf-8'))
    bs = data.get('buildings', [])
    for b in bs:
        annotate(b)

    # 显式记录本次标注来自派生，不是新测绘
    data['audit'] = {
        'version': 'v38',
        'note': '溯源字段由已有 verify/照片派生，非新测绘；A/B/C 为工作量分层，不代表精度等级测量值。',
        'a_level_ids': sorted(A_LEVEL_IDS),
    }

    problems, stats = check(bs)

    # 保持原有 2 空格缩进 + CRLF 行尾，避免整文件 diff
    with open(SRC, 'w', encoding='utf-8', newline='\r\n') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    shutil.copyfile(SRC, os.path.join(PUB, 'buildings.json'))

    lines = [
        '云上财大 v38 数据自检报告',
        f'建筑总数：{stats["total"]}',
        f'精度分层：A={stats["levels"].get("A",0)} B={stats["levels"].get("B",0)} C={stats["levels"].get("C",0)}',
        f'高度来源：{stats["height_source"]}',
        f'有实景照片：{stats["real_photo"]} 栋',
        f'楼层分布：{stats["floors"]}',
        '',
        f'问题数：{len(problems)}',
    ]
    lines += [f'  - {p}' for p in problems[:60]]
    text = '\n'.join(lines)
    out = os.path.join(ROOT, 'output', 'v38_audit_report.txt')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(text + '\n')
    print(text)
    print(f'\n报告已写入 {out}')


if __name__ == '__main__':
    main()
