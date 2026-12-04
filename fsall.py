#!/usr/bin/env python3
"""Face-swap every frame of out/zoom_{A,B,C}.mp4 with the real photo (fal-ai/face-swap, $0.001/img). Writes work/fsz_<seg>/NNNN.png (+ _fs.png when a face was found). Needs FAL_KEY in the environment."""
import os, sys, subprocess, urllib.request, time
from concurrent.futures import ThreadPoolExecutor
import fal_client
face = fal_client.upload_file('work/fs/face.png')
jobs = []
for seg in 'ABC':
    d = f'work/fsz_{seg}'; os.makedirs(d, exist_ok=True)
    if not os.listdir(d): subprocess.run(['ffmpeg', '-v', 'error', '-i', f'out/zoom_{seg}.mp4', f'{d}/%04d.png'], check=True)
    jobs += [f'{d}/{f}' for f in sorted(os.listdir(d)) if f.endswith('.png') and '_fs' not in f]
def one(p):
    out = p.replace('.png', '_fs.png')
    if os.path.exists(out) or os.path.exists(p + '.noface'): return 'skip'
    for a in range(3):
        try:
            r = fal_client.subscribe('fal-ai/face-swap', arguments=dict(base_image_url=fal_client.upload_file(p), swap_image_url=face))
            urllib.request.urlretrieve(r['image']['url'], out); return 'ok'
        except Exception as e:
            if 'No face' in str(e): open(p + '.noface', 'w').close(); return 'noface'
            time.sleep(3)
    return 'err'
from collections import Counter
with ThreadPoolExecutor(10) as ex: print(Counter(ex.map(one, jobs)))
