#!/usr/bin/env python3
"""hairfix.py <in> <out>: darken washed-out grey 'hair' (where the original hat was) during the head-bowed stage moment."""
import cv2, numpy as np, json, subprocess, sys, os, shutil
src, dst = sys.argv[1:3]; FPS = 24000/1001; T0, T1 = 3.35, 5.75
HAIR_HUE, HAIR_MIN_SAT, HAIR_GAIN = 14, 55, 0.5   # target hair tone (OpenCV HSV hue, min saturation, value gain); tune for your subject
meta = json.load(open('work/zoom_A.json')); boxes = meta['boxes']
cap = cv2.VideoCapture(src); d = 'work/hf'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d); fi = 0
while True:
    ok, img = cap.read()
    if not ok: break
    t = fi/FPS
    if T0 <= t <= T1 and fi < len(boxes):
        x0, y0 = boxes[fi]; cx, cy = x0 + 480, y0 + 540*0.30          # head ~30% from crop top
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
        yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]
        ell = (((xx-cx)/150)**2 + ((yy-cy)/150)**2) <= 1
        grey = (hsv[..., 1] < 70) & (hsv[..., 2] > 95) & ell
        m = cv2.GaussianBlur(cv2.morphologyEx(grey.astype(np.uint8)*255, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)), (0, 0), 3).astype(np.float32)/255
        ramp = min(1, (t-T0)/0.2, (T1-t)/0.2)
        hair = hsv.copy(); hair[..., 0] = HAIR_HUE; hair[..., 1] = np.maximum(hair[..., 1], HAIR_MIN_SAT); hair[..., 2] *= HAIR_GAIN   # recolor, keep texture
        hair = cv2.cvtColor(hair.clip(0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
        a = (m*ramp)[..., None]; img = (img*(1-a) + hair*a).clip(0, 255).astype(np.uint8)
    cv2.imwrite(f'{d}/{fi+1:04d}.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 96]); fi += 1
subprocess.run(['ffmpeg','-v','error','-y','-framerate','24000/1001','-i',f'{d}/%04d.jpg','-c:v','libx264','-crf','14','-pix_fmt','yuv420p',dst], check=True); print('wrote', dst)
