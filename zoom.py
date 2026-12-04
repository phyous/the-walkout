#!/usr/bin/env python3
"""Build face-zoom driving clips. Writes work/zoom_<seg>.mp4 + work/zoom_<seg>.json (per-frame crop boxes in 1080p px)."""
import json, subprocess, numpy as np, os, sys
from PIL import Image
FPS = 24000/1001; CH = 540; CW = 960   # crop = half frame height, 16:9
SEGS = {
 'A': (0.0, 7.2, [(0,.36,.39),(.5,.35,.36),(1,.36,.31),(1.5,.36,.27),(2,.37,.22),(2.5,.39,.20),(3,.475,.22),(3.5,.46,.27),(4,.44,.33),(4.5,.40,.33),(5,.30,.29),(5.5,.29,.29),(6,.36,.20),(6.5,.375,.24),(7,.36,.24),(7.2,.36,.24)]),
 'B': (15.0, 16.7, [(15.0,.50,.12),(15.25,.52,.10),(15.5,.54,.09),(15.75,.545,.13),(16,.525,.07),(16.25,.50,.07),(16.7,.50,.10)]),
 'C': (24.2, 26.2, [(24.2,.49,.13),(24.5,.49,.11),(24.75,.51,.10),(25,.46,.04),(25.25,.62,.09),(25.5,.62,.07),(25.75,.60,.18),(26,.56,.18),(26.2,.55,.18)]),
}
def path(seg):
    t0, t1, kf = SEGS[seg]; kt = np.array([k[0] for k in kf]); kx = np.array([k[1] for k in kf]); ky = np.array([k[2] for k in kf])
    n0, n1 = int(round(t0*FPS)), int(round(t1*FPS)); fr = np.arange(n0, n1)
    x = np.interp(fr/FPS, kt, kx); y = np.interp(fr/FPS, kt, ky)
    k = np.exp(-np.arange(-8, 9)**2/(2*4**2)); k /= k.sum()   # smooth camera
    x = np.convolve(np.pad(x, 8, mode='edge'), k, 'valid'); y = np.convolve(np.pad(y, 8, mode='edge'), k, 'valid')
    boxes = []
    for xi, yi in zip(x, y):
        cx, cy = xi*1920, yi*1080 + 0.2*CH        # head ~30% from top of crop
        x0 = int(np.clip(cx - CW/2, 0, 1920-CW)); y0 = int(np.clip(cy - CH/2, 0, 1080-CH))
        boxes.append((x0, y0))
    return n0, fr, boxes
for seg in (sys.argv[1:] or SEGS):
    n0, fr, boxes = path(seg); d = f'work/zf_{seg}'; os.makedirs(d, exist_ok=True)
    t0 = n0/FPS
    subprocess.run(['ffmpeg','-v','error','-y','-ss',f'{t0:.4f}','-i','src/walkout.mp4','-frames:v',str(len(fr)),'-q:v','1',f'{d}/%04d.jpg'], check=True)
    files = sorted(os.listdir(d))[:len(fr)]
    for f, (x0, y0) in zip(files, boxes):
        Image.open(f'{d}/{f}').crop((x0, y0, x0+CW, y0+CH)).resize((1280, 720), Image.LANCZOS).save(f'{d}/{f}', quality=96)
    subprocess.run(['ffmpeg','-v','error','-y','-framerate','24000/1001','-i',f'{d}/%04d.jpg','-c:v','libx264','-crf','14','-pix_fmt','yuv420p',f'work/zoom_{seg}.mp4'], check=True)
    json.dump({'n0': int(n0), 'boxes': boxes}, open(f'work/zoom_{seg}.json','w'))
    print(seg, len(fr), 'frames from', n0)
