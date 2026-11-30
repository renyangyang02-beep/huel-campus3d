# 建筑效果图批量渲染管线

> 适用项目：河南财经政法大学（郑东校区）三维校园 `huel-campus3d`
>
> 当前状态：**脚本已实现，单栋渲染验证通过；批量生成 67 张、网页接入和发布同步尚未执行。**

---

## 1. 目标与边界

### 目标
把校园内全部 67 栋建筑，从现有 3D 模型中批量渲染成统一风格的“建筑效果图”，达到类似科创中心官方效果图那种干净、立体、易辨认的观感。

### 明确边界
- **模型驱动**：图片来自已有 3D 模型逐栋渲染，不是 AI 凭空生成。
- **不冒充实景**：所有批量图在数据中标记为 `kind=render`，页面统一显示“模型效果图（非实景）”。
- **不反向当证据**：渲染图只用于展示；不能把渲染出来的立面当成真实立面依据再写回模型。
- **实景优先**：一栋楼若已有核实过的实景照片，信息卡仍优先显示实景，模型效果图作为补充。

### 证据优先级
1. 学校官方平面图：定建筑位置与轮廓。
2. 实景照片：定层数、立面、入口、材质等可验证细节。
3. 官方效果图：定新建建筑（如科创中心）的体量与配色。
4. 模型渲染图：只做统一展示，不参与真实性判断。

---

## 2. 输入资产

| 资产 | 路径 | 用途 |
|---|---|---|
| Blender 场景 | `output/HUEL_Zhengdong_Campus.blend` | 建筑、地面、道路、树木、材质来源 |
| 建模数据 | `output/buildings_v21.json` | 67 栋建筑的 `id / pts / height / floors / kind` |
| 照片主数据 | `web/photos.json` | 实景照片与效果图的统一归属表 |
| 卫星地面 | `web/ground_aerial.jpg` | 场景地面纹理 |
| 场地对象 | `SITE_*`、`GRP_landscape` | 地面、湖、道路、约 1100 棵树 |
| 建筑分组 | `GRP_<建筑ID>` | 每栋楼的独立对象组，用于单楼隔离渲染 |

---

## 3. 目录与产出

| 类型 | 路径 |
|---|---|
| 渲染脚本 | `scripts/render_building_cards.py` |
| 效果图输出 | `web/realphotos/renders/<建筑ID>.png` |
| 照片登记 | `web/photos.json` |
| 网页数据 | `web/buildings.json` |
| 发布副本 | `publish/web/` 下对应文件 |

---

## 4. 渲染规范

### 4.1 单楼隔离
每栋建筑只渲染一次，规则固定：

- 显示当前建筑的完整分组：`GRP_<建筑ID>` 及其全部子对象。
- 保留场地：`SITE_*` 与 `GRP_landscape`，让效果图有真实校园地面、道路和树木环境。
- 隐藏其它建筑分组。
- 隐藏 `INTERIORS` 集合，室内空间不进入建筑效果图。

这样每张图只出现一栋目标楼，但环境一致，便于横向比较。

### 4.2 相机
统一使用透视相机，固定东南向 3/4 视角：

- 相机类型：`PERSP`
- 焦距：`45 mm`
- 由目标楼包围盒计算中心 `(cx, cy)`、宽 `w`、深 `d`、高 `h`
- 取景半径：`radius = max(w, d, h × 1.35, 18)`
- 相机距离：`dist = radius × 1.9 + 28`
- 相机位置：`(cx + 0.78·dist, cy − 0.86·dist, z0 + 0.55·h + 0.72·dist)`
- 视线目标：`(cx, cy, z0 + 0.46·h)`

该规则对高层、裙房、长条形楼都能自动取景，不需要逐栋手调镜头。

### 4.3 光照与色彩
- 世界环境光：沿用 `.blend` 内已保存的世界设置。
- 太阳光：统一方向 `(40°, −18°, −28°)`，能量 `2.3`，角度 `7°`。
- 分辨率：`900 × 600`，PNG，RGB，8-bit。
- 色彩管理：优先 `AgX`，尝试 `Medium High Contrast`。

### 4.4 渲染引擎与黑条处理
- **Eevee（脚本默认值）**：速度快，单栋约 1.3～2.3 秒；67 张全量约 86 秒。
- **首帧黑条问题**：headless Eevee 的**第一张**渲染会产生横向黑条（实测第一批仅 `p13` 中招，其余 66 张干净）。根因是首帧初始化，不是随机伪影。
- **解决方式**：脚本在正式循环前先以**相同分辨率（900×600）**渲染一张丢弃的预热图 `output/_render_warmup.png`。低分辨率预热（64×64）无效，必须同分辨率。修复后重渲 `p13`，黑色像素占比从 6.6% 降为 0。
- **Cycles（可选）**：8 samples + 降噪也能消除黑条，但部分屋顶材质会变黑，暂不作为默认方案。

---

## 5. 脚本使用

```bash
# 全部 67 栋
python scripts/render_building_cards.py

# 只渲染指定楼，调试用
python scripts/render_building_cards.py p07 p12 pDX_A
```

脚本会读取 `output/buildings_v21.json` 并依次渲染 `GRP_<ID>`，输出到 `web/realphotos/renders/<ID>.png`。

### 已修复的问题
1. headless Blender 中重建 World 节点会触发 `Segmentation fault`：已改为**直接沿用 BLEND 内已保存的世界设置**。
2. 首帧横向黑条：已加入**同分辨率丢弃式预热渲染**，正式输出前先消耗掉首帧异常。

---

## 6. 数据接入

### 6.1 在 `photos.json` 登记效果图
每栋楼追加一条 `kind=render` 记录：

```json
{
  "id": "render_p12",
  "file": "renders/p12.png",
  "title": "建树楼 · 模型效果图",
  "desc": "依据官方平面图轮廓与现有 3D 模型批量渲染，非实景照片。",
  "bids": ["p12"],
  "kind": "render",
  "scope": "building"
}
```

注意：
- `file` 相对 `web/realphotos/` 写，因此图片放在 `web/realphotos/renders/`。
- `bids` 必须写对应建筑 ID。
- `desc` 必须明确“非实景”。

### 6.2 重新生成网页数据
```bash
python scripts/make_web_data.py v21
```

该脚本会自动：
- 补 `src = './realphotos/' + file`
- 写入 `photoLibrary`
- 写入每栋楼的 `b.photos`
- 保留网页侧已有字段，不会冲掉 `hasInterior` 等人工数据

### 6.3 页面展示逻辑
- 信息卡取图：`photosFor(b)` 读取 `b.photos`。
- `photoForBid()` 优先选择 `kind=real`，所以实景照片始终优先。
- 没有实景照片的楼，显示模型效果图，并在图片说明前加 `[模型效果图]`。
- 相册页 `gallery.html` 会把 `kind=render` 自动归入“3D效果图”分类。

### 6.4 需要同步修改的页面文案
- `index.html` 信息卡标题：“实景照片” → “照片 / 效果图”。
- `index.html` 图片说明：`vpCap` 加 `[模型效果图] / [实景]` 前缀。
- `index.html` 数据说明弹窗：更新“暂无实景的楼展示模型效果图，非实景”的表述。
- `gallery.html` 页头：说明相册同时包含实景照片与模型渲染图。
- `make_web_data.py` 的 `verify.photo`：改为“3D 模型批量渲染图（非实景；轮廓依据官方平面图，高度/材质为示意）”。

### 6.5 同步发布目录
```bash
cp -r web/realphotos/renders publish/web/realphotos/renders
cp web/photos.json publish/web/photos.json
cp web/buildings.json publish/web/buildings.json
cp web/index.html publish/web/index.html
cp web/gallery.html publish/web/gallery.html
```

---

## 7. 验证清单

批量执行后必须逐项确认：

1. `web/realphotos/renders/` 下有 67 张 PNG，文件名为 `<建筑ID>.png`。
2. 每张图尺寸 `900 × 600`，非空白、无横向黑条。
3. `photos.json` 中有 67 条新增 `render` 记录，`bids` 无重复遗漏。
4. `buildings.json` 中 67 栋楼 `photos` 均非空，且实景优先。
5. `web/` 与 `publish/web/` 关键文件 MD5 一致。
6. 浏览器打开信息卡：实景楼优先显示实景，无实景楼显示模型效果图。
7. 相册页“3D效果图”分类可筛出全部批量图。
8. 数据说明弹窗明确写出“模型效果图非实景”。

---

## 8. 当前验证结果

| 项目 | 结果 |
|---|---|
| 脚本语法 | 通过 |
| 批量 67 张 | **已完成：67/67 张成功生成，无跳过、无失败** |
| 尺寸一致性 | 67 张全部 `900 × 600` PNG |
| 黑条检查 | 加入同分辨率预热后，67 张黑色像素占比全部为 0 |
| 完整性 | 与 `buildings_v21.json` 的 67 个 ID 一一对应，无缺失、无多余 |
| 总览拼图 | `output/render_contact_sheet.jpg`（9 列网格，含 ID 标签） |
| headless World 节点崩溃 | 已修复，改为沿用 BLEND 世界设置 |
| Cycles 测试 | 可消除黑条，但屋顶材质偏黑，未作为默认方案 |
| `photos.json` 接入 | **已完成**：22 张实景 + 67 张模型效果图，共 89 条，67 栋楼均有展示图 |
| 页面文案修改 | **已完成**：`index.html`、`index3d.html`、`gallery.html` 均区分实景与模型效果图 |
| `publish/` 图片同步 | **已完成**：67 张已复制到 `publish/web/realphotos/renders/` |
| 页面数据/文案同步 | **已完成**：`buildings.json`、`photos.json`、三个页面、README 均已同步；MD5 一致 |
| JS 语法检查 | 通过（内联脚本逐段 `node --check`） |

---

## 9. 后续调整逻辑

这次管线解决的是“怎么展示得统一好看”，但真正的准确性仍然来自前期素材和建模。后续所有修改按以下闭环执行：

1. **素材先核对**：新照片或官方图先判断归属，登记进 `photos.json`，标注 `kind=real / render / official`。
2. **证据分层使用**：官方图定轮廓位置，实景照片定立面细节，官方效果图定新建建筑体量。
3. **参数化建模**：把确认后的细节写进 `scripts/build_campus_v21.py`，不要直接手改导出的 GLB。
4. **重新生成模型**：重跑建模脚本，得到新的 `.blend` 与 `.glb`。
5. **批量渲染**：重跑本管线，生成统一风格效果图。
6. **保留可信度标注**：每栋楼的 `verify` 字段继续说明“哪里是官方配准、哪里是示意、照片是否核实”。
7. **无素材不编造**：没有可确认实景的楼，统一显示模型效果图并明确标注，不套用其他楼照片。

按这个逻辑，模型会越来越接近真实，而展示层始终统一、干净、可追溯。

---

## 10. 执行记录

以下步骤已按顺序全部完成：

1. 写 `photos.json` 的 67 条 `render` 记录，与 22 张实景合并为 89 条主数据。
2. 运行 `make_web_data.py v21`，生成 `buildings.json` 与 `photoLibrary`。
3. 修改 `index.html`、`index3d.html`、`gallery.html`：区分实景与模型效果图，更新数据说明弹窗。
4. 同步 `web/` 到 `publish/web/`，包括图片、数据、页面与 README。
5. 按第 7 节清单验证：67 张图齐全、无黑条、无缺失文件、MD5 一致、JS 语法通过。

如后续追求更高材质真实感，再单独处理 Cycles 下的屋顶材质节点，不影响当前 Eevee 出图流程。
