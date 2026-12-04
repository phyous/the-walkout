#!/usr/bin/env python3
"""Retry no-face frames by lifting shadows (gamma) before swapping, then restoring the original tone curve. Needs FAL_KEY in the environment."""
import os, glob, urllib.request, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
import fal_client
face = fal_client.upload_file('work/fs/face.png'); G = 0.5
lut = (np.linspace(0, 1, 256)**G*255).astype(np.uint8); inv = (np.linspace(0, 1, 256)**(1/G)*255).astype(np.uint8)
def one(nf):
    p = nf[:-len('.noface')]; lift = p.replace('.png', '_lift.png'); cv2.imwrite(lift, cv2.LUT(cv2.imread(p), lut))
    try:
        r = fal_client.subscribe('fal-ai/face-swap', arguments=dict(base_image_url=fal_client.upload_file(lift), swap_image_url=face))
        tmp = p.replace('.png', '_fsl.png'); urllib.request.urlretrieve(r['image']['url'], tmp)
        cv2.imwrite(p.replace('.png', '_fs.png'), cv2.LUT(cv2.imread(tmp), inv)); os.remove(nf); return 'ok'
    except Exception as e: return 'noface' if 'No face' in str(e) else 'err'
from collections import Counter
todo = glob.glob('work/fsz_B/*.noface') + glob.glob('work/fsz_C/*.noface') + glob.glob('work/fsz_A/*.noface')
with ThreadPoolExecutor(10) as ex: print(Counter(ex.map(one, todo)))
