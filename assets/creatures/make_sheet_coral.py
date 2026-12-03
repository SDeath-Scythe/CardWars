"""Contact sheet of the Coralreach card portraits + land: python3 make_sheet_coral.py"""
import os
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(HERE, "..", "..", "game", "assets")
IDS = [("jelly", "Drift Jelly"), ("crab", "Shellback Crab"), ("eel", "Volt Eel"), ("octo", "Ink Octopus"),
       ("tortoise", "Reef Tortoise"), ("kraken", "Abyss Kraken"), ("riptide", "Riptide"), ("lighthouse", "Reef Lighthouse")]
FIELDS = ["land_coral"]
W, H, COLS, LAB = 384, 288, 4, 22
rows = (len(IDS) + COLS - 1) // COLS
FH = rows * (H + LAB) - LAB
FW = int(512 * FH / 768)
sheet = Image.new("RGB", (COLS * W + len(FIELDS) * (FW + 8), rows * (H + LAB)), (12, 12, 16))
d = ImageDraw.Draw(sheet)
for i, (cid, name) in enumerate(IDS):
    p = os.path.join(G, "cards", cid + ".png")
    if not os.path.exists(p):
        continue
    x, y = (i % COLS) * W, (i // COLS) * (H + LAB)
    sheet.paste(Image.open(p).convert("RGB"), (x, y))
    d.text((x + 6, y + H + 5), f"{cid} - {name}", fill=(230, 230, 230))
for k, f in enumerate(FIELDS):
    p = os.path.join(G, "env", f + ".png")
    if not os.path.exists(p):
        continue
    x = COLS * W + 8 + k * (FW + 8)
    sheet.paste(Image.open(p).convert("RGB").resize((FW, FH), Image.LANCZOS), (x, 0))
    d.text((x + 6, FH + 5), f + ".png", fill=(230, 230, 230))
sheet.save(os.path.join(HERE, "contact_sheet_coral.png"))
print("wrote contact_sheet_coral.png", sheet.size)
