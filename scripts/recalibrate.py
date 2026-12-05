from PIL import Image
import numpy as np
import json
from scipy import ndimage

# === 用卫星图重新校准配准参数 ===
# 卫星图是真实航拍，配准应该更可靠
im = Image.open('web/ground_aerial_true.jpg').convert('RGB')
a = np.asarray(im).astype(int)
H, W = a.shape[:2]
print('sat size:', W, H)

# 已知建筑在 buildings.json 中的世界坐标
d = json.load(open('web/buildings.json', encoding='utf-8'))
blds = d['buildings'] if isinstance(d, dict) else d

# 找卫星图上的建筑（白色/浅色屋顶）
r,g,b = a[:,:,0], a[:,:,1], a[:,:,2]
bright = (r>140)&(g>140)&(b>130)&(np.abs(r-g)<40)&(np.abs(g-b)<40)

lab, n = ndimage.label(bright)
print('bright components:', n)

# 收集卫星图建筑块
sat_bldgs = []
for i in range(1, n+1):
    ys, xs = np.where(lab==i)
    if len(ys) < 500: continue  # 至少500像素
    h = ys.max()-ys.min()+1; w = xs.max()-xs.min()+1
    if h < 20 or w < 20: continue
    sat_bldgs.append((xs.mean(), ys.mean(), len(ys), w, h))

print('sat buildings:', len(sat_bldgs))

# 已知建筑（选有明显建筑块的）
known = [
    ('p07', '图书馆', 0, 0.2, 60),       # 图书馆 60m高，最大建筑
    ('p12', '建树楼', 424, 94.8, 30),     # 建树楼
    ('p13', '博文楼', 170.8, 109.5, 26),  # 博文楼
    ('p19', '第三餐厅', 270.6, 439.6, 16), # 第三餐厅
    ('p17', '第二餐厅', -114.5, 353.4, 13), # 第二餐厅
    ('p01', '文锦楼', 96, -164.9, 26),    # 文锦楼
    ('pZX', '知行楼', -200, 200, 20),     # 知行楼(综合实验楼)
]

# 对每个已知建筑，找最近的卫星图建筑块
print('\n=== 已知建筑 → 最近卫星图建筑块 ===')
matches = []
for bid, name, wx, wy, h in known:
    best = None; best_d = 1e9
    for sx, sy, npx, w, hh in sat_bldgs:
        # 暂时用旧配准估算
        d = np.hypot(sx - (wx/1.09 + 562*W/1100), sy - (1214 - wy/1.09)*H/1220)
        if d < best_d:
            best_d = d; best = (sx, sy, npx, w, hh)
    if best:
        sx, sy, npx, w, hh = best
        matches.append((bid, name, wx, wy, sx, sy, npx, w, hh))
        print('  %s %s (%.0f,%.0f) -> sat(%.0f,%.0f) px=%d %dm x %dm' % (
            bid, name, wx, wy, sx, sy, npx, w*1.09*W/1100, hh*1.09*H/1220))

# 用匹配对求解配准参数：sat_px = a * world_x + b, sat_py = c * world_y + d
# 最小二乘法
if len(matches) >= 3:
    import numpy.linalg as la
    A_mat = []; b_vec_x = []; b_vec_y = []
    for bid, name, wx, wy, sx, sy, npx, w, hh in matches:
        A_mat.append([wx, 1])
        b_vec_x.append(sx)
        A_mat.append([wy, 1])
        b_vec_y.append(sy)
    A = np.array(A_mat)
    bx = np.array(b_vec_x); by = np.array(b_vec_y)
    sol_x = la.lstsq(A, bx)[0]
    sol_y = la.lstsq(A, by)[0]
    print('\n=== 新配准参数（最小二乘法）===')
    print('  sat_px = %.4f * world_x + %.1f' % (sol_x[0], sol_x[1]))
    print('  sat_py = %.4f * world_y + %.1f' % (sol_y[0], sol_y[1]))
    print('  反算: world_x = (sat_px - %.1f) / %.4f' % (sol_x[1], sol_x[0]))
    print('        world_y = (sat_py - %.1f) / %.4f' % (sol_y[1], sol_y[0]))

    # 换算成平面图参数 (plan 1100x1220)
    SX = W / 1100.0; SY = H / 1220.0
    # sat_px = world_x * sol_x[0] + sol_x[1]
    # plan_px = sat_px / SX = world_x * sol_x[0]/SX + sol_x[1]/SX
    new_LIB_PX = sol_x[1] / SX
    new_MPP_X = sol_x[0] / SX
    new_LIB_PY = sol_y[1] / SY
    new_MPP_Y = sol_y[0] / SY
    print('\n=== 平面图配准参数 ===')
    print('  LIB_PX = %.1f (旧 562)' % new_LIB_PX)
    print('  MPP_X = %.4f (旧 1.09)' % new_MPP_X)
    print('  LIB_PY = %.1f (旧 1214)' % new_LIB_PY)
    print('  MPP_Y = %.4f (旧 1.09)' % new_MPP_Y)

    # 验证：用新参数反算已知建筑
    print('\n=== 新参数验证 ===')
    for bid, name, wx, wy, sx, sy, npx, w, hh in matches:
        pred_px = wx * new_MPP_X + new_LIB_PX
        pred_py = -wy * new_MPP_Y + new_LIB_PY
        err = np.hypot(pred_px - sx/SX, pred_py - sy/SY)
        print('  %s %s 预测(%.0f,%.0f) 实际(%.0f,%.0f) 误差%.0fpx' % (
            bid, name, pred_px, pred_py, sx/SX, sy/SY, err))
