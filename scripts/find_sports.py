from PIL import Image
import numpy as np
from scipy import ndimage

im = Image.open('web/ground_aerial_true.jpg').convert('RGB')
a = np.asarray(im).astype(int)
H, W = a.shape[:2]
SX_sat = W / 1100.0; SY_sat = H / 1220.0
LIB_PX, LIB_PY, MPP = 562, 1214, 1.09

def sat2world(px, py):
    return (px/SX_sat - LIB_PX) * MPP, (LIB_PY - py/SY_sat) * MPP

# 找运动场：大面积绿色或红色（跑道）区域
r,g,b = a[:,:,0], a[:,:,1], a[:,:,2]
# 红色跑道
red_track = (r>150)&(g<120)&(b<100)&(r-g>50)
# 大面积绿色（操场草坪）
green_grass = (g>r+15)&(g>b+15)&(g>80)

# 东运动场应在东侧 (x>200)
# 扫描东侧 x=200~800, y=-300~300
x0 = int((200/MPP + LIB_PX) * SX_sat)
x1 = int((800/MPP + LIB_PX) * SX_sat)
y0 = int((LIB_PY - 300/MPP) * SY_sat)
y1 = int((LIB_PY + 300/MPP) * SY_sat)

reg_r = red_track[y0:y1, x0:x1]
reg_g = green_grass[y0:y1, x0:x1]

# 红色跑道连通域
lab_r, n_r = ndimage.label(reg_r)
print('red track components in east area:', n_r)
for i in range(1, n_r+1):
    ys, xs = np.where(lab_r==i)
    if len(ys) < 500: continue
    wx, wy = sat2world(x0+xs.min()+xs.max()//2, y0+ys.min()+ys.max()//2)
    ww = (xs.max()-xs.min())*MPP/SX_sat; hh = (ys.max()-ys.min())*MPP/SY_sat
    print('  RED: y=%6.0f x=%6.0f  %2dm x %2dm  px=%d' % (wy, wx, ww, hh, len(ys)))

# 绿色大区域（操场）
lab_g, n_g = ndimage.label(reg_g)
print('\ngreen grass components in east area:', n_g)
for i in range(1, n_g+1):
    ys, xs = np.where(lab_g==i)
    if len(ys) < 2000: continue  # 大面积
    wx, wy = sat2world(x0+xs.min()+xs.max()//2, y0+ys.min()+ys.max()//2)
    ww = (xs.max()-xs.min())*MPP/SX_sat; hh = (ys.max()-ys.min())*MPP/SY_sat
    if ww < 30 or hh < 30: continue
    print('  GREEN: y=%6.0f x=%6.0f  %2dm x %2dm  px=%d' % (wy, wx, ww, hh, len(ys)))

# 找篮球场/网球场：蓝色或深色小矩形区域
# 篮球场通常有蓝色或红色地面
blue_court = (b>r+20)&(b>g+10)&(b>80)
lab_b, n_b = ndimage.label(blue_court[y0:y1, x0:x1])
print('\nblue court components:', n_b)
for i in range(1, n_b+1):
    ys, xs = np.where(lab_b==i)
    if len(ys) < 100: continue
    wx, wy = sat2world(x0+xs.min()+xs.max()//2, y0+ys.min()+ys.max()//2)
    ww = (xs.max()-xs.min())*MPP/SX_sat; hh = (ys.max()-ys.min())*MPP/SY_sat
    if ww < 10 or hh < 10: continue
    print('  BLUE: y=%6.0f x=%6.0f  %2dm x %2dm  px=%d' % (wy, wx, ww, hh, len(ys)))
