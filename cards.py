#!/usr/bin/env python3
"""Caption bar (4:5 meme frame) + end card frames."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SF = '/System/Library/Fonts/SFNS.ttf'
HN = '/System/Library/Fonts/HelveticaNeue.ttc'
def font(sz, w=700):
    f = ImageFont.truetype(SF, sz)
    f.set_variation_by_axes([100, min(96, max(17, sz/2)), 400, w])
    return f
# 1) caption bar for 1080x1350: white top area 1080x(1350-608)=742? keep video 1080x608 centered lower; caption above
W, H, VH = 1080, 1350, 608
bar = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(bar)
cap = "me walking into Stripe\non day one"
f = ImageFont.truetype(HN, 72, index=10)
bb = d.multiline_textbbox((0, 0), cap, font=f, spacing=14)
top_h = H - VH
d.multiline_text(((W - (bb[2]-bb[0]))//2, (top_h - (bb[3]-bb[1]))//2 - 10), cap, font=f, fill='black', spacing=14, align='center')
bar.save('work/meme_bg.png')
# 2) end card 1920x1080: Stripe-ish mesh gradient, white type
EW, EH = 1920, 1080
y, x = np.mgrid[0:EH, 0:EW] / EH
def blob(cx, cy, r): return np.exp(-((x-cx)**2 + (y-cy)**2) / (2*r*r))[..., None]
base = np.ones((EH, EW, 3)) * np.array([10, 37, 64]) / 255  # deep navy
for (cx, cy, r, col) in [(0.2, 0.1, 0.45, (99, 91, 255)), (1.4, 0.2, 0.5, (0, 212, 255)), (0.9, 1.1, 0.5, (255, 91, 160)), (1.6, 1.0, 0.35, (255, 186, 39))]:
    a = blob(cx, cy, r) * 0.95; base = base * (1 - a) + np.array(col) / 255 * a
img = Image.fromarray((base.clip(0, 1) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(30))
d = ImageDraw.Draw(img)
t1, t2 = "Day One.", "Back at Stripe."
f1, f2 = font(150, 680), font(60, 480)
w1 = d.textlength(t1, font=f1); w2 = d.textlength(t2, font=f2)
d.text(((EW - w1) / 2, 400), t1, font=f1, fill='white')
d.text(((EW - w2) / 2, 590), t2, font=f2, fill=(255, 255, 255, 220))
img.save('work/endcard.png')
