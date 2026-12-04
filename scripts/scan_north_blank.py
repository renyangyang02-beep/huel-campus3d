from PIL import Image
import numpy as np

im = Image.open('web/plan_ground_clean.jpg').convert('RGB')
a = np.asarray(im).astype(int)
H, W = a.shape[:2]
print('plan size:', W, H)

# 配准: world_x=(px-635)*1.09+79.57 ; world_y=(1050-py)*1.09+178.76
def w2p(x, y):
    return int((x-79.57)/1.09+635), int(1050-(y-178.76)/1.09)

# 图书馆(0,0)北侧条带扫描：白/黄=建筑块，深色=文字
for y0 in range(40, 520, 50):
    px0, py_hi = w2p(-170, y0)
    px1, py_lo = w2p(170, y0+45)
    px0, px1 = max(min(px0,px1),0), min(max(px0,px1),W)
    py0, py1 = max(min(py_hi,py_lo),0), min(max(py_hi,py_lo),H)
    reg = a[py0:py1, px0:px1]
    if reg.size == 0:
        print('y=%d-%d out of range' % (y0, y0+45)); continue
    r,g,b = reg[:,:,0], reg[:,:,1], reg[:,:,2]
    white = ((r>200)&(g>200)&(b>180)).mean()
    yellow = ((r>180)&(g>150)&(b<130)&(r-b>60)).mean()
    dark = ((r<90)&(g<90)&(b<90)).mean()
    print('y=%3d-%3d  white=%5.2f%% yellow=%5.2f%% dark=%5.2f%%' % (y0, y0+45, white*100, yellow*100, dark*100))
