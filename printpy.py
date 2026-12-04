#!/usr/bin/env python3
"""printpy.py <in.mp4> <out.mp4> [--debug N]: erase model-drawn text on the blurple shirt back and print a clean TEXT ('@py')."""
import cv2, numpy as np, json, subprocess, sys, os, shutil
from PIL import Image, ImageDraw, ImageFont
src, dst = sys.argv[1:3]; DEBUG = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[3] == '--debug' else None
FPS = 24000/1001
TEXT = '@py'                                                # what gets printed on the shirt back
BACK = [(8.0, 15.2), (16.8, 24.4), (26.4, 27.75)]          # seconds squarely facing away
cap = cv2.VideoCapture(src); N = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); W = int(cap.get(3)); H = int(cap.get(4))
# text sprite
f = ImageFont.truetype('/System/Library/Fonts/SFNSRounded.ttf', 400); f.set_variation_by_name('Heavy') if hasattr(f, 'set_variation_by_name') else None
tmp = Image.new('L', (1600, 600)); d = ImageDraw.Draw(tmp); bb = d.textbbox((0, 0), TEXT, font=f)
SPR = Image.new('L', (bb[2]-bb[0]+40, bb[3]-bb[1]+40)); ImageDraw.Draw(SPR).text((20-bb[0], 20-bb[1]), TEXT, font=f, fill=255)
SPR = np.asarray(SPR, dtype=np.float32)/255; SH, SW = SPR.shape
def shirt_mask(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, (108, 70, 40), (135, 255, 255))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n < 2: return None
    i = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    if st[i, cv2.CC_STAT_AREA] < (W*H)*0.004: return None
    return (lab == i).astype(np.uint8)*255
def in_back(t): return [k for k, (a, b) in enumerate(BACK) if a <= t <= b]
# pass 1: measure shirt geometry
geo = {}
for fi in range(N):
    ok, img = cap.read()
    if not ok: break
    t = fi/FPS
    if not in_back(t): continue
    m = shirt_mask(img)
    if m is None: continue
    hull = cv2.convexHull(cv2.findNonZero(m)); full = np.zeros_like(m); cv2.fillConvexPoly(full, hull, 255)
    x, y, w, h = cv2.boundingRect(hull)
    ys, xs = np.nonzero(full[y:y+int(h*0.5)]); cx = xs.mean() if len(xs) else x+w/2
    geo[fi] = dict(cx=float(cx), cy=float(y + h*0.37), w=float(w), h=float(h))
# smooth geometry within each segment
keys = sorted(geo)
for k in ('cx', 'cy', 'w'):
    arr = np.array([geo[i][k] for i in keys]); g = np.exp(-np.arange(-6, 7)**2/18); g /= g.sum()
    sm = np.convolve(np.pad(arr, 6, mode='edge'), g, 'valid')
    for i, v in zip(keys, sm): geo[i][k+'_s'] = float(v)
# pass 2: render
cap = cv2.VideoCapture(src); tmpd = 'work/pp'; shutil.rmtree(tmpd, ignore_errors=True); os.makedirs(tmpd)
for fi in range(N):
    ok, img = cap.read()
    if not ok: break
    if fi in geo and (DEBUG is None or fi == DEBUG):
        g = geo[fi]; m = shirt_mask(img)
        hull = cv2.convexHull(cv2.findNonZero(m)); full = np.zeros_like(m); cv2.fillConvexPoly(full, hull, 255)
        full = cv2.erode(full, np.ones((9, 9), np.uint8))
        # erase light/garbled marks inside the shirt hull
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        marks = ((full > 0) & ((hsv[..., 1] < 90) | (hsv[..., 2] > 235))).astype(np.uint8)*255
        marks = cv2.dilate(marks, np.ones((5, 5), np.uint8))
        img = cv2.inpaint(img, marks, 7, cv2.INPAINT_TELEA)
        # place sprite
        tw = g['w_s']*0.58; s = tw/SW; th = SH*s
        spr = cv2.resize(SPR, (max(1, int(tw)), max(1, int(th))), interpolation=cv2.INTER_AREA)
        x0, y0 = int(g['cx_s']-tw/2), int(g['cy_s']-th/2)
        a = np.zeros((H, W), np.float32)
        ys, xs = max(0, y0), max(0, x0); ye, xe = min(H, y0+spr.shape[0]), min(W, x0+spr.shape[1])
        a[ys:ye, xs:xe] = spr[ys-y0:ye-y0, xs-x0:xe-x0]
        a *= cv2.GaussianBlur(full, (0, 0), 2)/255.0                     # occlusion by arms etc.
        a = cv2.GaussianBlur(a, (0, 0), 0.8)
        # shade: follow shirt lighting (luma relative to the shirt's median)
        L = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32); med = np.median(L[full > 0]) + 1
        shade = np.clip(cv2.GaussianBlur(L, (0, 0), 3)/med, 0.55, 1.15)[..., None]
        ink = np.array([238, 238, 242], np.float32)*shade
        seg = in_back(fi/FPS)[0]; t = fi/FPS; a0, b0 = BACK[seg]
        ramp = min(1.0, (t-a0)/0.25, (b0-t)/0.25)
        A = (a*ramp)[..., None]
        img = (img.astype(np.float32)*(1-A) + ink*A).clip(0, 255).astype(np.uint8)
    if DEBUG is not None:
        if fi == DEBUG: cv2.imwrite(dst, img); print('debug frame written'); break
        continue
    cv2.imwrite(f'{tmpd}/{fi+1:04d}.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 96])
if DEBUG is None:
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '24000/1001', '-i', f'{tmpd}/%04d.jpg', '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', dst], check=True)
    print('wrote', dst, len(geo), 'frames printed')
