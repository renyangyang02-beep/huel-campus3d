from PIL import Image
import numpy as np
import json

im = Image.open('web/plan_ground.jpg').convert('RGB')
a = np.asarray(im).astype(int)
H, W = a.shape[:2]

LIB_PX, LIB_PY, MPP = 562, 1214, 1.09

# 已知建筑在 buildings.json 中的世界坐标
d = json.load(open('web/buildings.json', encoding='utf-8'))
blds = d['buildings'] if isinstance(d, dict) else d

# 用多个已知建筑验证配准
# 选有明显白色建筑块的建筑
test_buildings = [
    ('p07', '图书馆', 0, 0.2),
    ('p12', '建树楼', 424, 94.8),
    ('p13', '博文楼', 170.8, 109.5),
    ('p19', '第三餐厅', 270.6, 439.6),
    ('p17', '第二餐厅', -114.5, 353.4),
    ('p01', '文锦楼', 96, -164.9),
]

r,g,b = a[:,:,0], a[:,:,1], a[:,:,2]
white = (r>180)&(g>180)&(b>160)

print('=== 配准验证：buildings.json坐标 → 平面图像素 → 白色建筑块比例 ===')
for bid, name, wx, wy in test_buildings:
    px = int(wx/MPP + LIB_PX)
    py = int(LIB_PY - wy/MPP)
    if px<0 or px>=W or py<0 or py>=H:
        print('  %s %s (%6.1f,%6.1f) -> 像素(%d,%d) 越界' % (bid, name, wx, wy, px, py))
        continue
    region = white[max(py-12,0):py+12, max(px-18,0):px+18]
    wpct = region.mean()*100 if region.size>0 else 0
    print('  %s %s (%6.1f,%6.1f) -> 像素(%d,%d) 白色%.0f%%' % (bid, name, wx, wy, px, py, wpct))

# === 反向验证：在平面图上找白色建筑块，反算世界坐标 ===
print('\n=== 平面图白色建筑块 → 世界坐标 ===')
from scipy import ndimage
lab, n = ndimage.label(white)
print('白色连通域:', n)
bldg_centroids = []
for i in range(1, n+1):
    ys, xs = np.where(lab==i)
    if len(ys) < 200: continue  # 至少200像素
    h = ys.max()-ys.min()+1; w = xs.max()-xs.min()+1
    if h < 15 or w < 15: continue  # 至少15x15像素
    cx = xs.mean(); cy = ys.mean()
    wx = (cx - LIB_PX) * MPP
    wy = (LIB_PY - cy) * MPP
    bldg_centroids.append((wy, wx, len(ys), int(w*MPP), int(h*MPP)))

bldg_centroids.sort()
print('白色建筑块 (world_y, world_x, px, w_m, h_m):')
for wy, wx, n, wm, hm in bldg_centroids[:30]:
    print('  y=%6.0f x=%6.0f  %2dm x %2dm  px=%d' % (wy, wx, wm, hm, n))
