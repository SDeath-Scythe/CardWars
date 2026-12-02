"""Contact sheet of all card portraits: python3 make_sheet.py"""
import os
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
CARDS = os.path.join(HERE, "..", "..", "game", "assets", "cards")
IDS = ["goon", "hay", "colossus", "scare", "pup", "scholar", "sentry", "muncher", "imp", "witch", "brute", "golem",
       "shield", "titan", "dome", "pile", "tower"]
W, H, COLS = 384, 288, 5
rows = (len(IDS) + COLS - 1) // COLS
sheet = Image.new("RGB", (COLS * W, rows * (H + 22)), (12, 12, 16))
d = ImageDraw.Draw(sheet)
for i, cid in enumerate(IDS):
    p = os.path.join(CARDS, cid + ".png")
    if not os.path.exists(p):
        continue
    x, y = (i % COLS) * W, (i // COLS) * (H + 22)
    sheet.paste(Image.open(p).convert("RGB"), (x, y))
    d.text((x + 6, y + H + 5), cid, fill=(230, 230, 230))
sheet.save(os.path.join(HERE, "contact_sheet.png"))
print("wrote contact_sheet.png", sheet.size)
