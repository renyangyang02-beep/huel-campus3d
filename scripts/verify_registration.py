from PIL import Image
import numpy as np
import json

# === 验证配准参数 ===
# 平面图配准: world_x=(px-LIB_PX)*MPP, world_y=(LIB_PY-py)*MPP
# LIB_PX=562, LIB_PY=1214, MPP=1.09

im = Image.open('web/plan_ground.jpg').convert('RGB')
a = np.asarray(im).astype(int)
H, W = a.shape[:2]
print('plan size:', W, H)

LIB_PX, LIB_PY, MPP = 562, 1214, 1.09

# 1. 找图书馆在平面图上的位置（蓝色大建筑/白色建筑群中心）
# 图书馆在 buildings.json 中 x=0, y=0.2
# 按配准: px=562, py=1214
# 检查该位置像素颜色
print('\n=== 配准点 (562,1214) 像素颜色 ===')
print('  RGB:', a[1214, 562])

# 2. 找建树楼 (x=424, y=94.8) 在平面图上的位置
# px = 424/1.09 + 562 = 389 + 562 = 951
# py = 1214 - 94.8/1.09 = 1214 - 87 = 1127
jianshu_px = int(424/MPP + LIB_PX)
jianshu_py = int(LIB_PY - 94.8/MPP)
print('\n=== 建树楼配准点 (%d,%d) ===' % (jianshu_px, jianshu_py))
print('  RGB:', a[jianshu_py, jianshu_px])
# 检查周边是否有白色建筑块
region = a[jianshu_py-10:jianshu_py+10, jianshu_px-15:jianshu_px+15]
white = ((region[:,:,0]>180)&(region[:,:,1]>180)&(region[:,:,2]>160)).mean()
print('  白色建筑块比例: %.1f%%' % (white*100))

# 3. 找第三餐厅 (x=270.6, y=439.6) 在平面图上的位置
canteen_px = int(270.6/MPP + LIB_PX)
canteen_py = int(LIB_PY - 439.6/MPP)
print('\n=== 第三餐厅配准点 (%d,%d) ===' % (canteen_px, canteen_py))
print('  RGB:', a[canteen_py, canteen_px])
region2 = a[canteen_py-10:canteen_py+10, canteen_px-15:canteen_px+15]
white2 = ((region2[:,:,0]>180)&(region2[:,:,1]>180)&(region2[:,:,2]>160)).mean()
print('  白色建筑块比例: %.1f%%' % (white2*100))

# 4. 图书馆在平面图上的实际位置——扫描白色建筑块群
# 图书馆是校园中心最大的白色建筑群
r,g,b = a[:,:,0], a[:,:,1], a[:,:,2]
white_all = (r>180)&(g>180)&(b>160)
# 找图书馆附近的白色建筑块（中心区域）
center_region = white_all[1100:1320, 480:650]
ys, xs = np.where(center_region)
if len(ys)>0:
    cx = xs.mean() + 480
    cy = ys.mean() + 1100
    wx = (cx - LIB_PX) * MPP
    wy = (LIB_PY - cy) * MPP
    print('\n=== 平面图中心白色建筑块中心 ===')
    print('  像素: (%d, %d)' % (cx, cy))
    print('  换算世界坐标: (%.1f, %.1f)' % (wx, wy))
    print('  buildings.json 图书馆: (0, 0.2)')
    print('  偏差: dx=%.1f dy=%.1f' % (wx-0, wy-0.2))
