from PIL import Image
import numpy as np

im = Image.open('web/plan_ground_clean.jpg').convert('RGB')
a = np.asarray(im).astype(int)
H, W = a.shape[:2]

def w2p(x, y):
    return int((x-79.57)/1.09+635), int(1050-(y-178.76)/1.09)

def region_stats(x0, y0, x1, y1):
    px0, py0 = w2p(x0, y0)
    px1, py1 = w2p(x1, y1)
    px0, px1 = max(min(px0,px1),0), min(max(px0,px1),W)
    py0, py1 = max(min(py0,py1),0), min(max(py0,py1),H)
    reg = a[py0:py1, px0:px1]
    r,g,b = reg[:,:,0], reg[:,:,1], reg[:,:,2]
    green = ((g>r+12)&(g>b+12)).mean()*100      # 草地
    white = ((r>200)&(g>200)&(b>180)).mean()*100 # 建筑
    gray_text = ((np.abs(r-g)<28)&(np.abs(g-b)<28)&(r<115)).mean()*100
    return green, white, gray_text

# 图书馆(0,0)北侧候选区域
spots = {
    'A: (120,260) 文字簇中心': (60, 220, 180, 300),
    'B: (0,325) 文字簇': (-40, 300, 40, 345),
    'C: (60,150)': (-20, 100, 140, 200),
    'D: (0,80)': (-60, 40, 60, 120),
    'E: (100,380)': (40, 340, 160, 420),
}
for name, (x0,y0,x1,y1) in spots.items():
    g, w, t = region_stats(x0,y0,x1,y1)
    print('%-24s 草地=%5.1f%% 建筑白块=%5.1f%% 灰文字=%4.1f%%' % (name, g, w, t))
