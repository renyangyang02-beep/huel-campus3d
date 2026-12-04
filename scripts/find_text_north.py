from PIL import Image
import numpy as np
from scipy import ndimage

im = Image.open('web/plan_ground_clean.jpg').convert('RGB')
a = np.asarray(im).astype(int)
H, W = a.shape[:2]

def w2p(x, y):
    return (x-79.57)/1.09+635, 1050-(y-178.76)/1.09
def p2wx(px): return (px-635)*1.09+79.57
def p2wy(py): return (1050-py)*1.09+178.76

# 图书馆北侧 20~540m，x -220~220
pxA, pyA = w2p(-220, 20)
pxB, pyB = w2p(220, 540)
x0, x1 = int(max(min(pxA,pxB),0)), int(min(max(pxA,pxB),W))
y0, y1 = int(max(min(pyA,pyB),0)), int(min(max(pyA,pyB),H))
reg = a[y0:y1, x0:x1]
r,g,b = reg[:,:,0], reg[:,:,1], reg[:,:,2]
grayish = (np.abs(r-g)<28)&(np.abs(g-b)<28)&(r<115)

lab, n = ndimage.label(grayish)
print('components:', n)
cands = []
for i in range(1, n+1):
    ys, xs = np.where(lab==i)
    if len(ys) < 12 or len(ys) > 900:   # 文字连通域大小过滤
        continue
    h = ys.max()-ys.min()+1; w = xs.max()-xs.min()+1
    if h > 40 or w > 220: continue      # 排除道路长条
    if h > 3*w + 6 or w > 3*h + 6: continue  # 排除长条
    cands.append((p2wy(y0+ys.min()), p2wy(y0+ys.max()), p2wx(x0+xs.min()), p2wx(x0+xs.max()), len(ys)))

# 聚类：按 y 分行
cands.sort()
print('text-like blobs (y_top, y_bot, x_left, x_right, px):')
for c in cands:
    print('  y=%6.1f~%6.1f x=%6.1f~%6.1f n=%d' % c)
