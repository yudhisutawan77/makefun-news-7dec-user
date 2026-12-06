#!/usr/bin/env python3
"""Build-time only: render DejaVuSans-Bold glyphs to a compact bitmap atlas.

This script runs HERE on the build machine (PIL available) and emits a
Python literal (GLYPHS dict) that gets pasted into main.py. main.py itself
uses ONLY the standard library at runtime; the atlas is static data.
"""
import base64
import json
import sys

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SIZE = 32
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/atlas_literal.py"

font = ImageFont.truetype(FONT, SIZE)
ascent, descent = font.getmetrics()

glyphs = {}
for code in range(32, 127):
    ch = chr(code)
    # advance width
    adv = int(round(font.getlength(ch)))
    # render glyph alone on a temp image, crop to bbox
    img = Image.new("L", (SIZE * 2, SIZE * 2), 0)
    d = ImageDraw.Draw(img)
    d.text((SIZE // 2, SIZE // 2), ch, font=font, fill=255)
    bbox = img.getbbox()
    if bbox is None:
        glyphs[code] = (adv, 0, 0, 0, 0, "")
        continue
    x0, y0, x1, y1 = bbox
    w, h = x1 - x0, y1 - y0
    crop = img.crop(bbox)
    # pack bits row-major, 1 bit per pixel, MSB first
    px = list(crop.getdata())
    bits = bytearray()
    cur = 0
    n = 0
    for v in px:
        cur = (cur << 1) | (1 if v >= 128 else 0)
        n += 1
        if n == 8:
            bits.append(cur)
            cur = 0
            n = 0
    if n:
        bits.append(cur << (8 - n))
    # glyph origin: top-left of bbox relative to text origin (baseline).
    # PIL drew at (SIZE//2, SIZE//2); baseline is at SIZE//2 + ascent.
    xo = x0 - SIZE // 2
    yo = y0 - (SIZE // 2 + ascent)
    glyphs[code] = (adv, w, h, xo, yo, base64.b64encode(bytes(bits)).decode())

with open(OUT, "w") as fh:
    fh.write("FONT_SIZE = %d\n" % SIZE)
    fh.write("FONT_ASCENT = %d\n" % ascent)
    fh.write("FONT_DESCENT = %d\n" % descent)
    fh.write("GLYPHS = {\n")
    for code in sorted(glyphs):
        adv, w, h, xo, yo, b64 = glyphs[code]
        fh.write("    %d: (%d, %d, %d, %d, %d, \"%s\"),\n" % (code, adv, w, h, xo, yo, b64))
    fh.write("}\n")

total = sum(len(v[5]) for v in glyphs.values())
print("glyphs:", len(glyphs), "base64 chars:", total, "ascent:", ascent, "descent:", descent)
