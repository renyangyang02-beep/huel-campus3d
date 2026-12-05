from PIL import Image
import numpy as np
import json
from scipy import ndimage

im = Image.open('web/ground_aerial_true.jpg').convert('RGB')
a = np.asarray(im).astype(int)
H, W = a.shape[:2]
SX = W / 1100.0; SY = H / 1220.0
print('sat:', W, H, 'SX=%.2f SY=%.2f' % (SX, SY))

# 只在图书馆附近区域找建筑（世界 x=-300~600, y=-300~600）
x0 = int((-300/1.09 + 562) * SX)
x1 = int((600/1.09 + 562) * SX)
y0 = int((1214 - 600/1.09) * SY)
y1 = int((1214 + 300/1.09) * SY)
reg = a[y0:y1, x0:x1]
r,g,b = reg[:,:,0], reg[:,:,1], reg[:,:,2]
bright = (r>140)&(g>140)&(b>130)&(np.abs(r-g)<40)&(np.abs(g-b)<40)

lab, n = ndimage.label(bright)
print('components in center:', n)

sat_bldgs = []
for i in range(1, n+1):
    ys, xs = np.where(lab==i)
    if len(ys) < 300: continue
    h = ys.max()-ys.min()+1; w = xs.max()-xs.min()+1
    if h < 15 or w < 15: continue
    # 转换回卫星图像素
    sat_x = xs.mean() + x0
    sat_y = ys.mean() + y0
    sat_bldgs.append((sat_x, sat_y, len(ys), w, h))

print('sat buildings:', len(sat_bldgs))

# 已知建筑
known = [
    ('p07', '图书馆', 0, 0.2),
    ('p12', '建树楼', 424, 94.8),
    ('p13', '博文楼', 170.8, 109.5),
    ('p19', '第三餐厅', 270.6, 439.6),
    ('p17', '第二餐厅', -114.5, 353.4),
    ('p01', '文锦楼', 96, -164.9),
    ('pZX', '知行楼', -200, 200),
]

# 旧配准估算每个已知建筑最近的卫星图建筑块
matches = []
for bid, name, wx, wy in known:
    est_px = wx/1.09 + 562
    est_py = 1214 - wy/1.09
    est_sx = est_px * SX
    est_sy = est_py * SY
    best = None; best_d = 1e9
    for sx, sy, npx, w, h in sat_bldgs:
        d = np.hypot(sx - est_sx, sy - est_sy)
        if d < best_d:
            best_d = d; best = (sx, sy, npx, w, h)
    if best:
        matches.append((bid, name, wx, wy, best[0], best[1]))
        print('  %s %s (%.0f,%.0f) -> sat(%.0f,%.0f) d=%.0f' % (
            bid, name, wx, wy, best[0], best[1], best_d))

# 最小二乘求解
if len(matches) >= 3:
    import numpy.linalg as la
    A = []; bx = []; by = []
    for bid, name, wx, wy, sx, sy in matches:
        A.append([wx, 1]); bx.append(sx)
        A.append([wy, 1]); by.append(sy)
    A = np.array(A)
    solx = la.lstsq(A, np.array(bx))[0]
    soly = la.lstsq(A, np.array(by))[0]
    print('\n=== 卫星图配准参数 ===')
    print('  sat_px = %.4f * world_x + %.1f' % (solx[0], solx[1]))
    print('  sat_py = %.4f * world_y + %.1f' % (soly[0], soly[1]))

    # 换算成平面图参数
    new_LIB_PX = solx[1] / SX
    new_MPP = solx[0] / SX
    new_LIB_PY = soly[1] / SY
    new_MPP_Y = soly[0] / SY
    print('\n=== 平面图配准参数 ===')
    print('  LIB_PX = %.1f (旧 562, 偏差 %.1f)' % (new_LIB_PX, new_LIB_PX-562))
    print('  LIB_PY = %.1f (旧 1214, 偏差 %.1f)' % (new_LIB_PY, new_LIB_PY-1214))
    print('  MPP_X = %.4f (旧 1.09)' % new_MPP)
    print('  MPP_Y = %.4f (旧 1.09)' % new_MPP_Y)

    # 验证
    print('\n=== 验证 ===')
    for bid, name, wx, wy, sx, sy in matches:
        pred_sx = wx * solx[0] + solx[1]
        pred_sy = wy * soly[0] + soly[1]
        err = np.hypot(pred_sx - sx, pred_sy - sy)
        print('  %s %s 预测(%.0f,%.0f) 实际(%.0f,%.0f) 误差%.0fpx' % (
            bid, name, pred_sx, pred_sy, sx, sy, err))
