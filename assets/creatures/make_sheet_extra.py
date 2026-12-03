"""Contact sheet of the extra creatures, spells and fields: python3 make_sheet_extra.py"""
import os
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(HERE, "..", "..", "game", "assets")
CARDS = ["snapper", "yeti", "rocket", "drake", "bard", "mimic",
         "lash", "nap", "volcano", "geyser", "firestorm", "gravecall", "rally", "frostsnap"]
FIELDS = ["land_cinder", "land_gloom"]
W, H, COLS, LAB = 384, 288, 4, 22
rows = (len(CARDS) + COLS - 1) // COLS
FH = rows * (H + LAB) - LAB
FW = int(512 * FH / 768)
sheet = Image.new("RGB", (COLS * W + 2 * (FW + 8), rows * (H + LAB)), (12, 12, 16))
d = ImageDraw.Draw(sheet)
for i, cid in enumerate(CARDS):
    x, y = (i % COLS) * W, (i // COLS) * (H + LAB)
    sheet.paste(Image.open(os.path.join(G, "cards", cid + ".png")).convert("RGB"), (x, y))
    d.text((x + 6, y + H + 5), cid, fill=(230, 230, 230))
for k, f in enumerate(FIELDS):
    x = COLS * W + 8 + k * (FW + 8)
    sheet.paste(Image.open(os.path.join(G, "env", f + ".png")).convert("RGB").resize((FW, FH), Image.LANCZOS), (x, 0))
    d.text((x + 6, FH + 5), f + ".png", fill=(230, 230, 230))
sheet.save(os.path.join(HERE, "contact_sheet_extra.png"))
print("wrote contact_sheet_extra.png", sheet.size)
