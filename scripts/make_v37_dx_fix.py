# -*- coding: utf-8 -*-
"""v37: 修正鼎新楼 A/B 座与教学科研楼（博文楼）重叠的问题。

依据：
1) 学校官网开工仪式官方效果图（web/realphotos/dingxin_official.jpg）：
   A 座在左（橙红体量 + 钟塔），B 座在右（灰框橙竖带），两座之间是
   宽约 30~40m 的弧形下沉广场。
2) 学校官方平面图（web/plan_ground.jpg）：教学科研楼 p13 北界 y=158.1。
   原 A 座南界 y=145、B 座南界 y=145，A 座与 p13 在 x=160~217、
   y=145~158 范围实际相交；且 A/B 间距仅 10m，前廊/钟塔/雨棚进一步
   压向 B 座，视觉上就是"楼撞在一起"。
3) 学校官网/笃行书院公开资料：鼎新楼 = 大学生科创中心（A/B 两座），
   "财菁印象"校园文创中心位于 A 座一楼，不是独立楼栋，不得另建一栋。

修正：
- A 座 x[160,220] y[185,245]，中心 (190,215)
- B 座 x[250,310] y[185,245]，中心 (280,215)
- 两座净距 30m，南界距 p13 北界 26.9m（含前廊伸出 10.6m 后仍有 16m）
- 弧形广场中心随之移到 (235,162)，位于两楼正前方

同步修改 output/buildings_v21.json、web/buildings.json、
publish/web/buildings.json 三份数据；GLB 需另外重导。
"""
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(os.path.join(ROOT, ".."))

A_PTS = [[160.0, 185.0], [220.0, 185.0], [220.0, 245.0], [160.0, 245.0]]
B_PTS = [[250.0, 185.0], [310.0, 185.0], [310.0, 245.0], [250.0, 245.0]]
A_DESC = (
    "鼎新楼A座（大学生科创中心·报告厅）：鼎新楼即大学生科创中心，A/B 两座；"
    "学校「财菁印象」校园文创中心位于 A 座一楼，不是独立楼栋。"
    "按学校官网开工仪式官方效果图重建：橙红报告厅/音乐厅体量、白色竖肋、"
    "屋顶设备块与钟塔；官方资料为地上5层，总建筑面积约33775㎡。"
    "位置按官方平面图待建区合理落位，方位为推断，非测绘成果。"
)
B_DESC = (
    "鼎新楼B座（大学生科创中心·实训楼），与 A 座共同构成大学生科创中心，"
    "两座之间设弧形下沉广场。按学校官网开工仪式官方效果图重建："
    "灰色框架、橙红竖带、玻璃首层大堂与屋顶天窗；官方资料为地上5层。"
    "位置按官方平面图待建区合理落位，方位为推断，非测绘成果。"
)

FILES = [
    os.path.join(BASE, "output", "buildings_v21.json"),
    os.path.join(BASE, "web", "buildings.json"),
    os.path.join(BASE, "publish", "web", "buildings.json"),
]

for path in FILES:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    for b in data["buildings"]:
        if b["id"] == "pDX_A":
            b["pts"] = A_PTS
            b["x"], b["y"] = 190.0, 215.0
            b["desc"] = A_DESC
            b["functional"] = "大学生科创中心（含财菁印象校园文创中心）"
        elif b["id"] == "pDX_B":
            b["pts"] = B_PTS
            b["x"], b["y"] = 280.0, 215.0
            b["desc"] = B_DESC
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("updated", os.path.relpath(path, BASE))
