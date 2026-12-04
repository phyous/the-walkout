#!/usr/bin/env python3
"""blendfs.py: for each zoom segment, blend face-swapped frames into the zoom render only on the performer's head when facing camera -> out/zoom_<seg>_fs.mp4"""
import json, os, subprocess, numpy as np, cv2
YAW = 0.7
for seg in 'ABC':
    d = f'work/fsz_{seg}'; frames = sorted(f for f in os.listdir(d) if len(f) == 8 and f.endswith('.png'))
    fs = [f'{d}/{f[:-4]}_fs.png' for f in frames]
    have = [p for p in fs if os.path.exists(p)]
    det = {}
    if have:
        out = subprocess.run(['work/faces'] + have, capture_output=True, text=True).stdout
        for l in out.splitlines(): o = json.loads(l); det[o['f']] = o['faces']
    # choose performer face: nearest to expected head (0.5, 0.30) and big
    boxes, ok = [], []
    for p in fs:
        best = None
        for (x, y, w, h, yaw) in det.get(p, []):
            cx, cy = x + w/2, y + h/2; dist = abs(cx-0.5) + abs(cy-0.3)
            if h > 0.08 and dist < 0.35 and (best is None or dist < best[0]): best = (dist, (cx, cy, w, h, yaw))
        if best and abs(best[1][4]) <= YAW: boxes.append(best[1][:4]); ok.append(1.0)
        else: boxes.append(None); ok.append(0.0)
    # temporal: fill gaps' boxes by neighbor, smooth alpha with 4-frame ramps
    ok = np.array(ok); a = np.convolve(np.pad(ok, 3, mode='edge'), np.ones(7)/7, 'valid'); a = np.minimum(a, ok * 1.0 + (a > 0.5) * 0)  # never use swap where no detection
    last = None
    for i in range(len(boxes)):
        if boxes[i] is None: boxes[i] = last
        else: last = boxes[i]
    od = f'work/fsb_{seg}'; os.makedirs(od, exist_ok=True)
    for i, f in enumerate(frames):
        img = cv2.imread(f'{d}/{f}')
        if a[i] > 0.01 and boxes[i] is not None and os.path.exists(fs[i]):
            sw = cv2.imread(fs[i]); sw = cv2.resize(sw, (img.shape[1], img.shape[0]))
            H, W = img.shape[:2]; cx, cy, w, h = boxes[i]
            m = np.zeros((H, W), np.float32)
            cv2.ellipse(m, (int(cx*W), int((cy+0.02)*H)), (int(w*W*0.62), int(h*H*0.72)), 0, 0, 360, 1.0, -1)
            m = cv2.GaussianBlur(m, (0, 0), max(3, w*W*0.12))[..., None] * a[i]
            img = (img*(1-m) + sw*m).astype(np.uint8)
        cv2.imwrite(f'{od}/{i+1:04d}.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 97])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '24000/1001', '-i', f'{od}/%04d.jpg', '-c:v', 'libx264', '-crf', '12', '-pix_fmt', 'yuv420p', f'out/zoom_{seg}_fs.mp4'], check=True)
    print(seg, len(frames), 'frames;', int(ok.sum()), 'swapped')
