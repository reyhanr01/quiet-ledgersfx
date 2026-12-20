import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

src = Image.open(r'c:\Users\tbnrr\sightline\quietledger\video_01_3d\stills\08_split_compare.jpg').convert('RGBA')
W, H = src.size
ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(ov)

# Smooth dark gradient over lower caption & upper header so cover is spotless
for y in range(H):
    a = 0
    if y < 310:
        a = int(175 * (1 - y / 310))
    if y > 1220:
        a = max(a, int(255 * min(1.0, (y - 1220) / 110)))
    if a > 0:
        d.line([(0, y), (W, y)], fill=(13, 12, 11, a))

# Subtle gold divider line continuing cleanly down the center
for y in range(1220, H):
    d.rectangle([538, y, 541, y], fill=(229, 190, 103, 95))

img = Image.alpha_composite(src, ov)
d = ImageDraw.Draw(img)
fp = r'C:\Windows\Fonts\segoeuib.ttf'
if not os.path.exists(fp):
    fp = r'C:\Windows\Fonts\arialbd.ttf'
f_big = ImageFont.truetype(fp, 96)
f_sub = ImageFont.truetype(fp, 36)
f_wm = ImageFont.truetype(fp, 28)

def center_text(y, txt, font, fill, sw=8):
    bb = d.textbbox((0, 0), txt, font=font, stroke_width=sw)
    x = (W - (bb[2] - bb[0])) // 2
    d.text((x, y), txt, font=font, fill=fill, stroke_width=sw, stroke_fill=(13, 12, 11, 255))

# Positioned cleanly ABOVE the SPENT IT ALL / KEPT THE GAP pills (pills are at y=300)
center_text(82, 'SAME $10K', f_big, (243, 239, 230, 255), 10)
center_text(182, 'RAISE.', f_big, (229, 190, 103, 255), 10)
center_text(1450, 'TWO COWORKERS. DIFFERENT LIFE.', f_sub, (243, 239, 230, 255), 6)
center_text(1655, 'Q U I E T   L E D G E R', f_wm, (229, 190, 103, 215), 3)

out = Path(r'c:\Users\tbnrr\sightline\quietledger\video_01_3d\renders\video_01_3d_cover.jpg')
img.convert('RGB').save(out, 'JPEG', quality=95)
print('saved clean cover:', out)
