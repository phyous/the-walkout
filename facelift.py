#!/usr/bin/env python3
"""facelift.py <in> <out>: lift crushed shadows on the backlit face during 24.9–25.45s (zoom C path gives head position)."""
import cv2, numpy as np, json, subprocess, sys, os, shutil
src, dst = sys.argv[1:3]; FPS = 24000/1001; T0, T1 = 24.85, 25.5
meta = json.load(open('work/zoom_C.json')); n0, boxes = meta['n0'], meta['boxes']
lut = (np.linspace(0, 1, 256)**0.55*255).astype(np.uint8)
cap = cv2.VideoCapture(src); d = 'work/fl'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d); fi = 0
while True:
    ok, img = cap.read()
    if not ok: break
    t = fi/FPS; k = fi - n0
    if T0 <= t <= T1 and 0 <= k < len(boxes):
        x0, y0 = boxes[k]; cx, cy = x0 + 480, y0 + 540*0.30
        m = np.zeros(img.shape[:2], np.float32); cv2.ellipse(m, (int(cx), int(cy)), (70, 95), 0, 0, 360, 1.0, -1)
        L = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
        m *= np.clip((110 - L)/60, 0, 1)                       # only dark pixels
        m = cv2.GaussianBlur(m, (0, 0), 12)[..., None] * min(1, (t-T0)/0.12, (T1-t)/0.12)
        lifted = cv2.LUT(img, lut)
        img = (img*(1-m) + lifted*m).astype(np.uint8)
    cv2.imwrite(f'{d}/{fi+1:04d}.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 96]); fi += 1
subprocess.run(['ffmpeg','-v','error','-y','-framerate','24000/1001','-i',f'{d}/%04d.jpg','-c:v','libx264','-crf','14','-pix_fmt','yuv420p',dst], check=True); print('wrote', dst)
