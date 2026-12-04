#!/usr/bin/env python3
"""composite.py <base.mp4> <out.mp4>: upscale base to 1080p, paste sharp face-zoom renders back with feathered masks."""
import json, os, subprocess, sys, shutil, numpy as np
from PIL import Image, ImageFilter
base, out = sys.argv[1:3]; W, H, CW, CH = 1920, 1080, 960, 540; EDGE = 8; FPS = 24000/1001
d = 'work/comp'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
subprocess.run(['ffmpeg','-v','error','-i',base,'-vf','scale=1920:1080:flags=lanczos','-q:v','1',f'{d}/%04d.jpg'], check=True)
# feathered rect mask for a crop
m = Image.new('L', (CW, CH), 0); m.paste(255, (60, 40, CW-60, CH-40)); MASK = np.asarray(m.filter(ImageFilter.GaussianBlur(28)), dtype=np.float32)/255
for seg in 'ABC':
    src_z = f'out/zoom_{seg}_fs.mp4' if os.path.exists(f'out/zoom_{seg}_fs.mp4') else f'out/zoom_{seg}.mp4'
    meta = json.load(open(f'work/zoom_{seg}.json')); n0, boxes = meta['n0'], meta['boxes']
    zd = f'work/zr_{seg}'; shutil.rmtree(zd, ignore_errors=True); os.makedirs(zd)
    subprocess.run(['ffmpeg','-v','error','-i',src_z,'-vf',f'scale={CW}:{CH}:flags=lanczos','-q:v','1',f'{zd}/%04d.jpg'], check=True)
    zf = sorted(os.listdir(zd)); n = min(len(zf), len(boxes))
    for i in range(n):
        p = f'{d}/{n0+i+1:04d}.jpg'
        if not os.path.exists(p): continue
        ramp = min(1, (i+1)/EDGE, (n-i)/EDGE) if seg != 'A' or i >= n-EDGE else 1.0   # A starts at frame 0: no fade-in
        if seg == 'A':
            t = (n0+i)/FPS; gap = min(1, max(0, (3.45-t)/0.2, (t-5.65)/0.2))   # head-bowed stretch: keep base render
            ramp = min(1, (n-i)/EDGE, gap)
        x0, y0 = boxes[i]
        bg = np.asarray(Image.open(p), dtype=np.float32); fg = np.asarray(Image.open(f'{zd}/{zf[i]}'), dtype=np.float32)
        a = (MASK*ramp)[..., None]; reg = bg[y0:y0+CH, x0:x0+CW]
        bg[y0:y0+CH, x0:x0+CW] = fg*a + reg*(1-a)
        Image.fromarray(bg.clip(0,255).astype('uint8')).save(p, quality=97)
    print(seg, n, 'frames pasted at', n0)
subprocess.run(['ffmpeg','-v','error','-y','-framerate','24000/1001','-i',f'{d}/%04d.jpg','-c:v','libx264','-crf','14','-pix_fmt','yuv420p',out], check=True)
print('wrote', out)
