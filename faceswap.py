#!/usr/bin/env python3
"""fal-ai/face-swap on a video. faceswap.py <video> <face.jpg> <out.mp4>. Needs FAL_KEY in the environment."""
import sys, time, json, urllib.request
import fal_client
video, face, out = sys.argv[1:4]; t = time.time()
r = fal_client.subscribe('fal-ai/face-swap', arguments=dict(
    base_image_url=fal_client.upload_file(video), swap_image_url=fal_client.upload_file(face)), client_timeout=3600)
url = (r.get('video') or r.get('image') or {}).get('url')
print(json.dumps({k: v for k, v in r.items()}, default=str)[:400])
urllib.request.urlretrieve(url, out); print('done', out, f'{time.time()-t:.0f}s')
