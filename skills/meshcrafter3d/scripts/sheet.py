# SPDX-License-Identifier: GPL-3.0-or-later
"""Put pictures side by side to look at them in one go.   python sheet.py out.png a.png b.png ... [-c columns] [-w width of each]"""
import argparse

from PIL import Image

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("out")
p.add_argument("images", nargs="+")
p.add_argument("-c", type=int, default=3)
p.add_argument("-w", type=int, default=600)
a = p.parse_args()
ims = [Image.open(f).convert("RGB") for f in a.images]
ims = [i.resize((a.w, round(a.w * i.height / i.width)), Image.LANCZOS) for i in ims]
h = max(i.height for i in ims)
o = Image.new("RGB", (a.w * min(a.c, len(ims)), h * -(-len(ims) // a.c)), (30, 30, 30))
for k, i in enumerate(ims):
    o.paste(i, (k % a.c * a.w, k // a.c * h))
o.save(a.out)
print(a.out, o.size)
