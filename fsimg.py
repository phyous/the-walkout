#!/usr/bin/env python3
"""fal-ai/face-swap per image. fsimg.py <face.png> <in.png>... -> <in>_fs.png. Needs FAL_KEY in the environment."""
import sys, time, urllib.request
import fal_client
face = fal_client.upload_file(sys.argv[1])
for p in sys.argv[2:]:
    t = time.time()
    r = fal_client.subscribe('fal-ai/face-swap', arguments=dict(base_image_url=fal_client.upload_file(p), swap_image_url=face))
    urllib.request.urlretrieve(r['image']['url'], p.replace('.png', '_fs.png')); print(p, f'{time.time()-t:.1f}s', flush=True)
