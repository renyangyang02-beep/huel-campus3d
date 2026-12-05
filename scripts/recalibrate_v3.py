from PIL import Image
import numpy as np
import json
from scipy import ndimage

im = Image.open('web/ground_aerial_true.jpg').convert('RGB')
a = np.asarray(im).astype(int)
H, W = a.shape[:2]
SX = W / 1100.0; SY = H / 1220.0

# 中心区域找建筑
x0 = int((-300/1.09 + 562) * SX)
x1 = int((600/1.09 + 562) * SX)
y0 = int((1214 - 600/1.09) * SY)
y1 = int((1214 + 300/1.09) * SY)
reg = a[y0:y1, x0:x1]
r,g,b = reg[:,:,0], reg[:,:,1], reg[:,:,2]
bright = (r>140)&(g>140)&(b>130)&(np.abs(r-g)<40)&(np.abs(g-b)<40)

lab, n = ndimage.label(bright)
sat_bldgs = []
for i in range(1, n+1):
    ys, xs = np.where(lab==i)
    if len(ys) < 300: continue
    h = ys.max()-ys.min()+1; w = xs.max()-xs.min()+1
    if h < 15 or w < 15: continue
    sat_bldgs.append((xs.mean()+x0, ys.mean()+y0, len(ys)))

# 已知建筑 + 卫星图上最近建筑块
known = [
    ('p07', '图书馆', 0, 0.2),
    ('p12', '建树楼', 424, 94.8),
    ('p13', '博文楼', 170.8, 109.5),
    ('p19', '第三餐厅', 270.6, 439.6),
    ('p17', '第二餐厅', -114.5, 353.4),
    ('pZX', '知行楼', -200, 200),
]

matches = []
for bid, name, wx, wy in known:
    est_sx = (wx/1.09 + 562) * SX
    est_sy = (1214 - wy/1.09) * SY
    best = min(sat_bldgs, key=lambda s: np.hypot(s[0]-est_sx, s[1]-est_sy))
    matches.append((bid, name, wx, wy, best[0], best[1]))
    print('  %s %s (%.0f,%.0f) -> sat(%.0f,%.0f)' % (bid, name, wx, wy, best[0], best[1]))

# 最小二乘: sat_px = a*world_x + b, sat_py = c*world_y + d
A_x = np.array([[wx, 1] for bid,name,wx,wy,sx,sy in matches])
b_x = np.array([sx for bid,name,wx,wy,sx,sy in matches])
A_y = np.array([[wy, 1] for bid,name,wx,wy,sx,sy in matches])
b_y = np.array([sy for bid,name,wx,wy,sx,sy in matches])

solx = np.linalg.lstsq(A_x, b_x)[0]
soly = np.linalg.lstsq(A_y, b_y)[0]

print('\n=== 卫星图配准参数 ===')
print('  sat_px = %.4f * world_x + %.1f' % (solx[0], solx[1]))
print('  sat_py = %.4f * world_y + %.1f' % (soly[0], soly[1]))

# 换算成平面图参数
new_LIB_PX = solx[1] / SX
new_MPP = solx[0] / SX
new_LIB_PY = soly[1] / SY
new_MPP_Y = soly[0] / SY
print('\n=== 平面图配准参数 ===')
print('  LIB_PX = %.1f (旧562 偏差%.1f)' % (new_LIB_PX, new_LIB_PX-562))
print('  LIB_PY = %.1f (旧1214 偏差%.1f)' % (new_LIB_PY, new_LIB_PY-1214))
print('  MPP = %.4f (旧1.09)' % new_MPP)

# 验证
print('\n=== 验证 ===')
for bid, name, wx, wy, sx, sy in matches:
    pred_sx = wx * solx[0] + solx[1]
    pred_sy = wy * soly[0] + soly[1]
    err = np.hypot(pred_sx - sx, pred_sy - sy)
    print('  %s %s 误差 %.0fpx (%.1fm)' % (bid, name, err, err/SX*1.09))

# 旧参数验证
print('\n=== 旧参数验证 ===')
for bid, name, wx, wy, sx, sy in matches:
    old_sx = (wx/1.09 + 562) * SX
    old_sy = (1214 - wy/1.09) * SY
    err = np.hypot(old_sx - sx, old_sy - sy)
    print('  %s %s 误差 %.0fpx (%.1fm)' % (bid, name, err, err/SX*1.09))
