import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

src = Image.open(r'c:\Users\tbnrr\sightline\quietledger\video_01_v3\stills\08_split_47k.jpg').convert('RGBA')
W, H = src.size
ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(ov)

# Solid dark top fade clears progress bar cleanly + smooth bottom fade clears subtitle
for y in range(H):
    a = 0
    if y < 145:
        a = 255
    elif y < 285:
        a = int(255 * (1 - (y - 145) / 140))
    if y > 1215:
        a = max(a, int(255 * min(1.0, (y - 1215) / 100)))
    if a > 0:
        d.line([(0, y), (W, y)], fill=(13, 12, 11, a))

# Subtle gold vertical divider line down the bottom fade
for y in range(1215, H):
    d.rectangle([538, y, 541, y], fill=(229, 190, 103, 95))

img = Image.alpha_composite(src, ov)
d = ImageDraw.Draw(img)

fp = r'C:\Windows\Fonts\segoeuib.ttf'
if not os.path.exists(fp):
    fp = r'C:\Windows\Fonts\arialbd.ttf'
f_big = ImageFont.truetype(fp, 92)
f_mid = ImageFont.truetype(fp, 44)
f_sub = ImageFont.truetype(fp, 34)
f_wm = ImageFont.truetype(fp, 28)

def center_text(y, txt, font, fill, sw=8, cx=None):
    bb = d.textbbox((0, 0), txt, font=font, stroke_width=sw)
    tw = bb[2] - bb[0]
    x = ((W - tw) // 2) if cx is None else (cx - tw // 2)
    d.text((x, y), txt, font=font, fill=fill, stroke_width=sw, stroke_fill=(13, 12, 11, 255))

# Clean top headline inside center safe zone
center_text(60, 'SAME $10K', f_big, (243, 239, 230, 255), 10)
center_text(154, 'RAISE.', f_big, (229, 190, 103, 255), 10)

# Left / right outcome comparison labels below the desks
center_text(1320, 'BROKE.', f_mid, (255, 140, 120, 255), 7, cx=270)
center_text(1320, 'STRESS-FREE.', f_mid, (246, 214, 121, 255), 7, cx=810)

center_text(1465, 'FIVE YEARS LATER.', f_sub, (243, 239, 230, 255), 6)
center_text(1655, 'Q U I E T   L E D G E R', f_wm, (229, 190, 103, 220), 3)

out = Path(r'c:\Users\tbnrr\sightline\quietledger\video_01_v3\renders\video_01_v3_cover.jpg')
img.convert('RGB').save(out, 'JPEG', quality=95)
print('saved', out)
