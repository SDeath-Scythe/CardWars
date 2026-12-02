"""Contact sheet of the Cinder Wastes + Gloomwood card portraits: python3 make_sheet_cinder_gloom.py"""
import os
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
CARDS = os.path.join(HERE, "..", "..", "game", "assets", "cards")
IDS = [("emberling", "Emberling"), ("magmaw", "Magma Maw"), ("ashhound", "Ash Hound"), ("pyre", "Pyre Giant"),
       ("hag", "Cinder Hag"), ("forge", "Brimstone Forge"), ("wisp", "Grave Wisp"), ("leech", "Bog Leech"),
       ("stag", "Hollow Stag"), ("mourner", "Moss Mourner"), ("thornback", "Elder Thornback"), ("shrine", "Lantern Shrine")]
W, H, COLS = 384, 288, 6
rows = (len(IDS) + COLS - 1) // COLS
sheet = Image.new("RGB", (COLS * W, rows * (H + 22)), (12, 12, 16))
d = ImageDraw.Draw(sheet)
for i, (cid, name) in enumerate(IDS):
    p = os.path.join(CARDS, cid + ".png")
    if not os.path.exists(p):
        continue
    x, y = (i % COLS) * W, (i // COLS) * (H + 22)
    sheet.paste(Image.open(p).convert("RGB"), (x, y))
    d.text((x + 6, y + H + 5), f"{cid} - {name}", fill=(230, 230, 230))
sheet.save(os.path.join(HERE, "contact_sheet_cinder_gloom.png"))
print("wrote contact_sheet_cinder_gloom.png", sheet.size)
