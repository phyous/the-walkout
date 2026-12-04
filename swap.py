#!/usr/bin/env python3
"""Wan 2.2 Animate replace on fal. swap.py <video> <ref_image> <out.mp4> [resolution]. Needs FAL_KEY in the environment."""
import sys, time, json, urllib.request
import fal_client
video, ref, out = sys.argv[1:4]; res = sys.argv[4] if len(sys.argv) > 4 else '720p'
t = time.time()
vu = fal_client.upload_file(video); iu = fal_client.upload_file(ref)
print('submitted' if False else 'uploaded', f'{time.time()-t:.0f}s', flush=True)
def log(u):
    if isinstance(u, fal_client.InProgress) and u.logs:
        for l in u.logs[-2:]: print('  ', l.get('message', '')[:160], flush=True)
r = fal_client.subscribe('fal-ai/wan/v2.2-14b/animate/replace',
    arguments=dict(video_url=vu, image_url=iu, resolution=res, video_quality='maximum', num_inference_steps=20, seed=7),
    with_logs=True, on_queue_update=log, client_timeout=3600)
urllib.request.urlretrieve(r['video']['url'], out)
json.dump({k: v for k, v in r.items() if k != 'video'} | {'video_url': r['video']['url']}, open(out + '.json', 'w'), indent=1)
print('done', out, f'{time.time()-t:.0f}s', flush=True)
