"""Contact sheet of the five lane-field textures.  python3 make_fields_sheet.py [srcdir] [out.png]"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', 'game', 'assets', 'env')
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'fields_sheet.png')
NAMES = ['gourd', 'snow', 'fizz', 'grumble', 'empty']
pad, label = 24, 40
w, h = 512, 768
small = 128  # also show each at in-game-ish size
sheet = Image.new('RGB', (pad + len(NAMES) * (w + pad), pad + label + h + pad + int(small * 1.5) + pad), (14, 22, 26))
d = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 26)
except Exception:
    font = ImageFont.load_default()
for i, n in enumerate(NAMES):
    x = pad + i * (w + pad)
    im = Image.open(os.path.join(SRC, 'land_%s.png' % n)).convert('RGB')
    d.text((x, pad), 'land_%s.png' % n, fill=(220, 230, 235), font=font)
    sheet.paste(im, (x, pad + label))
    sm = im.resize((small, int(small * 1.5)), Image.LANCZOS)
    sheet.paste(sm, (x + (w - small) // 2, pad + label + h + pad))
sheet.save(OUT)
print('wrote', OUT, sheet.size)
