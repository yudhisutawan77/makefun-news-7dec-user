# main.py — "Today's News in One Image" (make.fun, Monday 7 December 2026).
#
# A single self-contained program (standard library only) that draws a
# newspaper front page — 1024x1024 PNG, at most 1 MiB — summing up the
# world news of Monday 7 December 2026, and writes it to the grader's
# output path. No third-party imports, no network, no randomness: the
# output bytes are identical on every run.
#
# How it draws text: the glyphs are DejaVu Sans Bold bitmaps rendered
# once at build time (32 px) and baked in below as base64 bit-packs
# (GLYPHS). At run time the program only unpacks those bits and blits
# them at the scale each line needs, so it runs under `python3 -P -s`.
#
# Stories on the page (all real, verified against Reuters / AFP / AP):
#   LEAD  Reko Diq mine attack, Pakistan — 9 killed, Barrick halts work
#   Gaza  Israel says Hamas military chief Nafez Sbeih killed in strike
#   Bondi 32-year-old arrested hours before the Bondi remembrance vigil
#   Sri Lanka 120 foreigners arrested in a cyber-scam centre raid
#   Red Sea Houthi missile hits a pier at Saudi Arabia's Farasan Port
#   MI6 chief Blaise Metreweli warns of AI peril in Doha
# Each card names its source and the date, Monday 7 December 2026.

import base64
import hashlib
import os
import struct
import sys
import zlib

W, H = 1024, 1024
MAX_BYTES = 1_048_576

PAPER = (246, 241, 229)
INK = (22, 22, 22)
RED = (158, 27, 27)
MUTED = (98, 92, 80)
RULEC = (64, 58, 50)
SKY = (186, 210, 224)
SAND = (214, 186, 138)
SEA = (72, 122, 148)
GREEN = (94, 128, 84)

# --- embedded bitmap font (DejaVu Sans Bold, 32 px, ASCII 32..126) --------
# Each entry: code -> (advance, width, height, x-offset, y-offset, b64 bits).
# (x-offset, y-offset) is the bitmap's top-left corner relative to the
# text origin (pen position on the baseline); y-offset is negative above it.
FONT_SIZE = 32
FONT_ASCENT = 30
FONT_DESCENT = 8
GLYPHS = {
    32: (11, 0, 0, 0, 0, ""),
    33: (15, 7, 23, 4, -23, "/fv379+/fvz58+fPngAB+/fv378A"),
    34: (17, 11, 9, 3, -23, "8f4/x/j/H+P8f4/x4A=="),
    35: (27, 23, 23, 2, -23, "AHDwAeHgA8OABwcADh4AHDwAeHAf//8///5///wPDgAcHAA4eADw8D///n///P//+B4cADw4AHBwAOHgA8OAB4cAAA=="),
    36: (22, 19, 30, 2, -25, "AMAAGAADAABgAH+AP/4P/+P//HzHj5gR8wA+YAf+AP/4D//Af/wA/8AZ+AMfIGPnDPz//5//4f/4B/gAGAADAABgAAwAAYAA"),
    37: (32, 31, 23, 1, -23, "D4APAH/AHAH/gHADx4HgDw8DgB4eDwA8HDwAeHhwAPDx4ADx44AB/44fAf88/4D4cf+AAcfPAAePDwAOHh4APDg8APB4eAHA8PAHgfPADgH/gDgB/gDwAfAA"),
    38: (28, 26, 23, 1, -23, "AP8AAP/wAH/8AB//AA/gwAPwAAB8AAAfgAAH8AAD/gPB/8Hw//h8Pj8fH4/vx8H/4fA/+H4H/B+A/gP4f8D///gf//4D/+/AH8H4"),
    39: (10, 4, 9, 3, -23, "//////A="),
    40: (15, 11, 29, 2, -24, "B8DwPgeB8D4PgfA+D8HwPgfA+B8D4HwPgfA/A+B8D4D4HwHgPgPAfA=="),
    41: (15, 10, 29, 2, -24, "eB8D4PgfB8HwPg+D4Pg/D8PwfD8Pw/D4Pg+D4fB8Hw+D4fB4AA=="),
    42: (17, 17, 15, 0, -23, "AcAA4ABwBDhHnPH/8D/gD8AP+B//HnPEOEAcAA4ABwA="),
    43: (27, 21, 20, 3, -20, "AHAAA4AAHAAA4AAHAAA4AAHAAA4A///3//+///3//+AHAAA4AAHAAA4AAHAAA4AAHAAA4AA="),
    44: (12, 8, 11, 1, -6, "Pz8/Pz8/Pjx8eHA="),
    45: (13, 11, 5, 1, -12, "f+/9/7/3/g=="),
    46: (12, 6, 6, 3, -6, "//////A="),
    47: (12, 12, 26, 0, -23, "APAOAeAeAcA8A8A4A4B4BwBwDwDgDgHgHAHAPAPAOAeAeAcA8A8A"),
    48: (22, 20, 23, 1, -23, "AfgAf/AP/4H//D8Pw/B+fgfn4H5+A+fgP34D9+A/fgP34D9+A+fgfn4H4/B+Pw/B//wP/4B/8AH4AA=="),
    49: (22, 18, 23, 3, -23, "H/Af/Af/Af/AY/AA/AA/AA/AA/AA/AA/AA/AA/AA/AA/AA/AA/AA/AA/Af/+f/+f/+f/+A=="),
    50: (22, 18, 23, 2, -23, "H/Af/4f/8f/8cH+QB+AB+AB+AB+AB+AD8AH4APwAfgA/AD+AH8AP4AfwAf/+f/+f/+f/+A=="),
    51: (22, 18, 23, 2, -23, "H/Af/4f/8f/+YH+AB+AB+AB+AB+AD8D/4D/wD/4D/+AD+AB/AA/gB/8D+//+//8//4P/AA=="),
    52: (22, 20, 23, 1, -23, "AH8AB/AA/wAf8AH/AD3wB98A+fAPHwHh8D4fA8HweB8PgfD/////////////AB8AAfAAHwAB8AAfAA=="),
    53: (22, 19, 23, 2, -23, "f/8P/+H//D//h8AA+AAfAAP/wH/+D//h//48H8QB/AAfgAPwAH4AD8gD+8D+f//P//H/+Af8AA=="),
    54: (22, 19, 23, 2, -23, "AfwA/+A//g//w/g4/AEfAAPn4P//H//z//5/j+/g/fwPvwH/4D5+B8/B+fx/H//B//Af/AD+AA=="),
    55: (22, 18, 23, 2, -23, "////////////AB+AB+AD8AD8AH4AH4APwAPwAPgAfgAfgA/AA/AB+AB+AD8AD8AH4AH4AA=="),
    56: (22, 20, 23, 1, -23, "A/wA//gf/8P//D8P4+B+Pgfj4H4/D8H/+Af/AP/wH//D8Px+B+fgPn4D5+B+fw/j//4//8D/+AP8AA=="),
    57: (22, 20, 23, 1, -23, "A/gA/+Af/wP/+D8fx+D8fgfn4H5+B+fgfn4P5/H+P//h//4P/+A+fgAHwgD8OB+D//g//wH/wAfwAA=="),
    58: (13, 7, 18, 3, -18, "fPnz58+AAAAAAAfPnz58+A=="),
    59: (13, 8, 23, 2, -18, "Pj4+Pj4+AAAAAAAAPj4+Pj5+fHx48PA="),
    60: (27, 21, 18, 3, -19, "AAAQAAeAAfwAP+AP/gP/gP/gH/gA/gAH8AA/8AB/8AB/8AB/8AB/wAD+AADwAACA"),
    61: (27, 21, 11, 3, -15, "///3//+///3//+AAAAAAAAAAH//+///3//+///w="),
    62: (27, 21, 18, 3, -19, "wAAHwAA/gAH/gAP/gAP/gAP/gAP+AAPwAB+AB/wB/8B/8B/8A/8AH8AA+AAGAAAA"),
    63: (19, 15, 23, 2, -23, "P8H/4//n/+4P0A+AHwB+APwD8B/AfwD8AfAH4AAAAAA/AH4A/AH4A/AH4AA="),
    64: (32, 28, 28, 2, -23, "AB/AAA//gAP//gB+A/APgA+B4AA8PAABw4H3nnA/+OcH/45w8Ph+Dw+H4OB4fh4Hh+HgeO4OB47g8PnnDw+8cH//hwP/8DgffAPAAAAeAAQA8AHAB+B+AD//wAD/8AAD/AA="),
    65: (25, 25, 23, 0, -23, "AH8AAH/AAD/gAD/wAB/8AA/+AA/fAAfvwAPj4APx+AHw/AH4PgD8H4B8D8B//+A///gf//wf//8PwB+PwAfH4APz8AH78AD8"),
    66: (24, 21, 23, 2, -23, "f/4D//wf//D//8fg/j8D8fgfj8D8fg/j//4f/+D//4f//j8D8fgPz8B+fgPz8B+fgfz//8f//j//4f/4AA=="),
    67: (23, 21, 23, 1, -23, "AH+AH/+B//wf/+H+Bx/AAPwAD+AAfgAD8AAfgAD8AAfgAD8AAfgAD+AAPwAB/AAH+Bwf/+B//wH/+AH+AA=="),
    68: (27, 23, 23, 2, -23, "f/wA//8B//+D//+H4P+PwH8fgH8/AH5+AP78Af34AfvwA/fgB+/AH9+AP78Afn4B/PwH8fg/4///h//+D//wH/8AAA=="),
    69: (22, 18, 23, 2, -23, "f/+f/+f/+f/+fgAfgAfgAfgAfgAf/+f/+f/+f/+fgAfgAfgAfgAfgAfgAf//f//f//f//A=="),
    70: (22, 18, 23, 2, -23, "f/+f/+f/+f/+fgAfgAfgAfgAfgAf/+f/+f/+f/+fgAfgAfgAfgAfgAfgAfgAfgAfgAfgAA=="),
    71: (26, 23, 23, 1, -23, "AH/AB//4H//wf//h/gPH8ACPwAA/gAB+AAD8AAH4D/vwH/fgP+/Af9+AH7+APz8Afn8A/H+B+H//8H//4H//gB/wAA=="),
    72: (27, 22, 23, 2, -23, "fgD9+AP34A/fgD9+AP34A/fgD9+AP34A/f//9///3///f//9+AP34A/fgD9+AP34A/fgD9+AP34A/fgD9+APwA=="),
    73: (12, 7, 23, 2, -23, "fv379+/fv379+/fv379+/fv379+A"),
    74: (12, 11, 29, -2, -23, "B+D8H4Pwfg/B+D8H4Pwfg/B+D8H4Pwfg/B+D8H4Pwfh/H9/7/n+PwA=="),
    75: (25, 24, 23, 2, -23, "fgH8fgP4fgfwfg/gfh/Afj+Afn8Afv4Af/wAf/gAf/AAf/AAf/gAf/wAfv4Afn8Afj+Afh/Afg/gfgfwfgP4fgH8fgD+"),
    76: (20, 18, 23, 2, -23, "fgAfgAfgAfgAfgAfgAfgAfgAfgAfgAfgAfgAfgAfgAfgAfgAfgAfgAfgAf//f//f//f//A=="),
    77: (32, 27, 23, 2, -23, "f4Af7/AD/f8A/7/gH/f8B/7/wP/f+D/7/4f/fvD3798+/fvnn7898/fn/n78f4/fj/H78Pw/fh+H78Pg/fg8H78AA/fgAH78AA/fgAH4"),
    78: (27, 22, 23, 2, -23, "fwD9/AP3+A/f8D9/wP3/g/f+D9/8P3/w/fvj9++P358/fnz9+Pv34e/fh/9+D/34P/fgf9+B/34D/fgP9+AfwA=="),
    79: (27, 25, 23, 1, -23, "AH+AAf/wAf/+A///gfwf4fwH8PwB/PwAfn4APz8AH5+AD+/AB/fgA/vwAfn4APz8AH4/AH8fwH8H8H+D//+Af/+AH/8AAf4A"),
    80: (23, 21, 23, 2, -23, "f/4D//wf//D//8fg/z8D+fgPz8B+fgPz8D+fg/z//8f//D//wf/4D8AAfgAD8AAfgAD8AAfgAD8AAfgAAA=="),
    81: (27, 25, 28, 1, -23, "AH+AAf/wAf/+A///gfwf4fwH8PwB/PwAfn4APz8AH5+AD+/AB/fgA/vwAfn4APz8AH5/AH8fwH8H8H+D//+A//+AH/8AAf8AAAfAAAPwAAD8AAA/AAAPgA=="),
    82: (25, 22, 23, 2, -23, "f/wB//4H//wf//B+D+H4H4fgfh+B+H4H4fgfh+D8H//gf/8B//wH//gfh/B+D8H4H4fgfx+A/H4D+fgH5+AfwA=="),
    83: (23, 19, 23, 2, -23, "B/wD//D//j//x+B5+AE/AAfgAP4AD/4B//gf/8D//Af/gAf4AH8AB+gA/+A/f//v//j//gP/AA=="),
    84: (22, 22, 23, 0, -23, "//////////////8A/AAD8AAPwAA/AAD8AAPwAA/AAD8AAPwAA/AAD8AAPwAA/AAD8AAPwAA/AAD8AAPwAA/AAA=="),
    85: (26, 22, 23, 2, -23, "fgH5+Afn4B+fgH5+Afn4B+fgH5+Afn4B+fgH5+Afn4B+fgH5+Afn4B+fgH5+Afn8D8P4fw///B//4B/+AB/gAA=="),
    86: (25, 25, 23, 0, -23, "/AA/PwAfn4APz8APw/AH4fgD8H4D8D8B+B+B+Afg/APwfgH4fgB+PwA/H4APn4AH78AD/8AA/+AAf/AAP/AAD/gAB/wAAfwA"),
    87: (35, 35, 23, 0, -23, "fgH4D8/AfwH4+A/gPx+B/AfD8D/B+H4P+D8Hwf8H4Pw94Pwfh74fA/Hzx+B+PHj8B8ePH4D88fPgH54e/AP3g9+APvB78Af+D/wA/8D/gB/4H/AB/gP+AD/Af4AH+A/wAP8A/gA="),
    88: (25, 24, 23, 0, -23, "fwB+PwD+H4D8H8H4D8P4B+PwB/fgA//gAf/AAf+AAP8AAP8AAP+AAf+AA//AA//gB+fwD+PwD8H4H4H8P4D8PwB+fgB/"),
    89: (23, 25, 23, -1, -23, "fwA/H4A/D+A/g/gfgPwfgH8fwB+PwAfvwAP/4AD/4AA/4AAf8AAH8AAB+AAA/AAAfgAAPwAAH4AAD8AAB+AAA/AAAfgAAPwA"),
    90: (23, 21, 23, 1, -23, "f//z//+f//z//+AAfwAH8AB/AAfwAH8AB/gAP4AD+AA/gAP4AD/AAfwAH8AB/AAfwAH/////////////4A=="),
    91: (15, 11, 29, 2, -24, "f8/5/z/nwPgfA+B8D4HwPgfA+B8D4HwPgfA+B8D4HwPgfA/5/z/n/A=="),
    92: (12, 12, 26, 0, -23, "8A8AcAeAeAOAPAPAHAHAHgDgDgDwBwBwB4A4A4A8A8AcAeAeAOAP"),
    93: (15, 10, 29, 2, -24, "//////8HwfB8HwfB8HwfB8HwfB8HwfB8HwfB8HwfB///////wA=="),
    94: (27, 21, 9, 3, -23, "APgAD+AA/4AP/gD98A/HwHgPB4A8eADw"),
    95: (16, 16, 3, 0, 5, "////////"),
    96: (16, 10, 6, 1, -26, "eA8B4DgHAOA="),
    97: (22, 19, 18, 1, -18, "D/gH/8D//B//wwH8AB+AA/A//j//z//5+D9+B+/A/fw/n//z//4/78Hx+A=="),
    98: (23, 20, 24, 2, -24, "fAAHwAB8AAfAAHwAB8AAfH4Hz/B//4f//H8P5+B+fgfnwD58A+fAPnwD5+B+fgfn8P5//8f/+Hz/B8fg"),
    99: (19, 16, 18, 1, -18, "AfwP/x//P/9/h34BfgD8APwA/AD8AH4AfgF/gz//H/8P/wH8"),
    100: (23, 20, 24, 1, -24, "AAPgAD4AA+AAPgAD4AA+B8Pg/z4f/+P//n8P5+B+fgfnwH78A+/APnwH5+B+fgfn8P4//+H//g/z4Hw+"),
    101: (22, 20, 18, 1, -18, "A/gA/+Af/wP/+H8Px+B8fgfvwH7//+///v//58AAfgBH8Dw//8H//A//gB/A"),
    102: (14, 15, 24, 0, -24, "AfwP+D/wf+H4A/Af/z/+f/z/+H4A/AH4A/AH4A/AH4A/AH4A/AH4A/AH4A/A"),
    103: (23, 20, 25, 1, -18, "B8Pg/z4f/+P//n8P5+B+fgfnwH78A+/APnwH5+B+fgfn8P4//+H//g/z4Hx+AAfgAH4YH8H//B//gf/gA/gA"),
    104: (23, 19, 24, 2, -24, "fAAPgAHwAD4AB8AA+AAfD4Pn+H//j//5/H8/B+fgfPgPnwHz4D58B8+A+fAfPgPnwHz4D58B8+A+"),
    105: (11, 7, 24, 2, -24, "fPnz4AAfPnz58+fPnz58+fPnz58+"),
    106: (11, 11, 31, -2, -24, "B8D4HwPgAAAB8D4HwPgfA+B8D4HwPgfA+B8D4HwPgfA+B8H4Pz/n+P4fAA=="),
    107: (21, 20, 24, 2, -24, "fAAHwAB8AAfAAHwAB8AAfA/nwfx8P4fH8Hz+B9/Af/gH/gB/4Af/AH/4B9/AfP4Hx/B8P4fB/HwPx8B+"),
    108: (11, 7, 24, 2, -24, "fPnz58+fPnz58+fPnz58+fPnz58+"),
    109: (33, 29, 18, 2, -18, "fHwPg+f4/x//z/z////n8f4/vwfg/fg/B++B+D98D8H74H4P3wPwfvgfg/fA/B++B+D98D8H74H4P3wPwfvgfg/A"),
    110: (23, 19, 18, 2, -18, "fD4Pn+H//j//5/H8/B+fgfPgPnwHz4D58B8+A+fAfPgPnwHz4D58B8+A+A=="),
    111: (22, 20, 18, 1, -18, "A/wA//Af/4P//H8P5+B+fgfvwD78A//AP/wD5+B+fgfn8P4//8H/+A//AD/A"),
    112: (23, 20, 25, 2, -18, "fH4Hz/B//4f//H8P5+B+fgfnwD58A+fAPnwD5+B+fgfn8P5//8f/+Hz/B8fgfAAHwAB8AAfAAHwAB8AAfAAA"),
    113: (23, 20, 25, 1, -18, "B8Pg/z4f/+P//n8P5+B+fgfnwH78A+/APnwH5+B+fgfn8P4//+H//g/z4Hw+AAPgAD4AA+AAPgAD4AA+AAPg"),
    114: (16, 14, 18, 2, -18, "fH3z9//f/3+F+AfgH4B8AfAHwB8AfAHwB8AfAHwB8AA="),
    115: (19, 17, 18, 1, -18, "D/Af/h//j//HwOPgEfAA/4A//A//AD/AA+QB+4H5//z//j/+A/gA"),
    116: (15, 15, 22, 0, -22, "H4A/AH4A/A//////////H4A/AH4A/AH4A/AH4A/AH4A/AD/wf+B/wH+A"),
    117: (23, 19, 18, 2, -18, "/A/fgfvwP34H78D9+B+/A/fgfvwP34H58D8+B+fA/Pw/n//x//4/78Hx+A=="),
    118: (21, 21, 18, 0, -18, "fAHz8B+fgPh8B8Pwfg+D4HwfA/H4D4+AfPwD98APvgB/8AH/AA/4AH+AAfwAD+AA"),
    119: (30, 28, 18, 1, -18, "/B8D58HwPnwfh+fB+H5+P4fD4/h8Pj/Pw+O8/D97z4H3nPgfef+B/x/4H/H/AP8P8A/w/wD+D+AP4P4Afgfg"),
    120: (21, 21, 18, 0, -18, "fgPh+D8Hw/A/HwD9+AP/gB/4AH+AAfwAD+AA/4AP/AD/8AfPwH4/B+D4Pgfj8B+A"),
    121: (21, 21, 25, 0, -18, "fAHz8B+fgPh8B8Pwfg+D4HwfAfHwD4+AfnwB98APvgA/8AH/AA/4AD+AAfwAB+AAPgAB8AAfAA/4AH+AA/wAH4AA"),
    122: (19, 17, 18, 1, -18, "f/8//5//z//gB/AH8AfwB/AH8APwA/AD8APwA/AD//3//v//f/+A"),
    123: (23, 15, 30, 4, -24, "AP4D/A/4P/B+APgB8APgB8APgB8APgD8A/g/4H+A/4H/gD8APgB8APgB8APgB8APwB/4H/A/4B/A"),
    124: (12, 4, 32, 4, -24, "/////////////////////w=="),
    125: (23, 15, 30, 4, -24, "/gH+A/4H/gD8AfgB8APgB8APgB8APgB8APwB/4D/A/4P/B+APgB8APgB8APgD8Afg/8H/A/wH8AA"),
    126: (27, 21, 8, 3, -14, "AAAAfACP/B3//+///3g/8wA+AAAA"),
}

# Decode each glyph's bit-pack once, at import time, into a row of bytes.
_BITS = {}
for _code, (_adv, _w, _h, _xo, _yo, _b64) in GLYPHS.items():
    _BITS[_code] = base64.b64decode(_b64) if _b64 else b""


def glyph_bit(code, sx, sy):
    """Bit (0/1) of glyph `code` at source pixel (sx, sy), or 0 outside."""
    adv, w, h, xo, yo, _b64 = GLYPHS[code]
    if sx < 0 or sy < 0 or sx >= w or sy >= h:
        return 0
    raw = _BITS[code]
    bit = raw[(sy * w + sx) >> 3] >> (7 - ((sy * w + sx) & 7)) & 1
    return bit


def text_width(text, scale):
    """Width in pixels of `text` drawn at `scale` (1.0 = 32 px font)."""
    total = 0.0
    for ch in text:
        g = GLYPHS.get(ord(ch))
        total += (g[0] if g else GLYPHS[32][0]) * scale
    return total


def wrap_text(text, scale, max_width):
    """Greedy word wrap; returns a list of lines that fit max_width."""
    lines = []
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for word in words:
            trial = word if not cur else cur + " " + word
            if text_width(trial, scale) <= max_width or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


class Canvas:
    """An RGB raster we paint with flat shapes and bitmap text."""

    def __init__(self, w=W, h=H, bg=PAPER):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)
        r, g, b = bg
        self.buf[0::3] = bytes([r]) * (w * h)
        self.buf[1::3] = bytes([g]) * (w * h)
        self.buf[2::3] = bytes([b]) * (w * h)

    def _set(self, x, y, col):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = col

    def _blend(self, x, y, col, alpha):
        if alpha <= 0.0 or not (0 <= x < self.w and 0 <= y < self.h):
            return
        i = (y * self.w + x) * 3
        if alpha >= 1.0:
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = col
            return
        for k in range(3):
            old = self.buf[i + k]
            self.buf[i + k] = int(old + (col[k] - old) * alpha + 0.5)

    def rect(self, x, y, w, h, col):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            span = (x1 - x0) * 3
            self.buf[base:base + span] = bytes(col) * (x1 - x0)

    def hline(self, x, y, w, col, thick=1):
        self.rect(x, y, w, thick, col)

    def vline(self, x, y, h, col, thick=1):
        self.rect(x, y, thick, h, col)

    def circle(self, cx, cy, r, col):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            dx = int((r * r - dy * dy) ** 0.5) if r * r - dy * dy >= 0 else 0
            self.rect(cx - dx, yy, dx * 2 + 1, 1, col)

    def poly(self, pts, col):
        """Scanline fill of a simple polygon given as [(x, y), ...]."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for yy in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    t = (yy - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.rect(int(xs[k]), yy, max(1, int(xs[k + 1]) - int(xs[k])), 1, col)

    def draw_glyph(self, code, pen_x, base_y, scale, col):
        adv, w, h, xo, yo, _b64 = GLYPHS[code]
        if w == 0 or h == 0:
            return
        dw, dh = w * scale, h * scale
        x0 = pen_x + xo * scale
        y0 = base_y + yo * scale
        ix0, iy0 = int(x0 + 0.5), int(y0 + 0.5)
        ix1, iy1 = int(x0 + dw + 0.5), int(y0 + dh + 0.5)
        for dy in range(iy0, iy1):
            sy0 = (dy - y0) / scale
            for dx in range(ix0, ix1):
                sx0 = (dx - x0) / scale
                if scale >= 1.0:
                    a = glyph_bit(code, int(sx0), int(sy0))
                else:
                    # box-average the source pixels this dest pixel covers
                    sx1 = sx0 + 1.0 / scale
                    sy1 = sy0 + 1.0 / scale
                    tot, cnt = 0, 0
                    j = int(sy0)
                    while j < sy1 and j < h:
                        i = int(sx0)
                        while i < sx1 and i < w:
                            tot += glyph_bit(code, i, j)
                            cnt += 1
                            i += 1
                        j += 1
                    a = (tot / cnt) if cnt else 0
                if a:
                    self._blend(dx, dy, col, a)

    def text(self, x, base_y, s, scale, col, align="left"):
        if align == "center":
            x -= text_width(s, scale) / 2.0
        elif align == "right":
            x -= text_width(s, scale)
        pen = x
        for ch in s:
            code = ord(ch)
            if code not in GLYPHS:
                code = 32
            self.draw_glyph(code, pen, base_y, scale, col)
            pen += GLYPHS[code][0] * scale

    def para(self, x, y, lines, scale, col, leading):
        """Draw wrapped lines starting at (x, y) top; returns y after last."""
        for line in lines:
            y += int(FONT_ASCENT * scale) + 2
            self.text(x, y, line, scale, col)
            y += leading - int(FONT_ASCENT * scale) - 2
        return y


def encode_png(rgb, w, h):
    """Encode raw RGB bytes as a deterministic PNG (filter 0, zlib 9)."""
    raw = bytearray()
    stride = w * 3
    for yy in range(h):
        raw.append(0)
        raw += rgb[yy * stride:(yy + 1) * stride]

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


# --- output path: ENTRY_OUT (file or dir) -> MAKEFUN_OUTPUT_DIR -> /output --
def resolve_output():
    entry_out = os.environ.get("ENTRY_OUT")
    if entry_out:
        if os.path.isdir(entry_out) or not entry_out.lower().endswith(".png"):
            return os.path.join(entry_out, "entry.png")
        return entry_out
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out_dir:
        return os.path.join(out_dir, "entry.png")
    return "/output/entry.png"


def write_entry(png):
    """Write the PNG to the resolved path, falling back to ./entry.png."""
    path = resolve_output()
    try:
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(png)
    except OSError:
        path = os.path.join(os.getcwd(), "entry.png")
        with open(path, "wb") as fh:
            fh.write(png)
    return path


# --- the front page ---------------------------------------------------------
MX = 28            # page margin
CW = W - 2 * MX    # content width


def draw_masthead(cv):
    cv.text(MX + CW / 2, 96, "THE MONDAY WORLD", 2.0, INK, align="center")
    cv.hline(MX, 112, CW, RULEC, 3)
    cv.text(MX, 138, "MONDAY, 7 DECEMBER 2026", 0.5, INK)
    cv.text(MX + CW, 138, "WORLD NEWS IN ONE PAGE", 0.5, INK, align="right")
    cv.hline(MX, 150, CW, RULEC, 1)
    cv.hline(MX, 154, CW, RULEC, 3)


# --- stories: (kicker, headline, body, source, scene) ---------------------
# All six are real stories from the Monday 7 December 2026 news cycle,
# verified against Reuters / AFP / AP / CNN before they were drawn.
STORIES = [
    ("LEAD  -  PAKISTAN",
     "GUNMEN STORM COPPER MINE, NINE KILLED, WORK HALTED",
     "Militants blasted into Barrick's Reko Diq copper-and-gold mine on "
     "Friday night, taking 23 workers hostage. Nine people were killed - "
     "one Australian, two South Africans and six Pakistanis - before "
     "troops freed 19 hostages and killed seven attackers. Barrick has "
     "suspended all work at the site.",
     "Source: Reuters / AP  -  7 Dec 2026", "mine"),
    ("MIDDLE EAST  -  GAZA",
     "ISRAEL SAYS HAMAS MILITARY CHIEF KILLED",
     "Israel's military said it killed Nafez Sbeih, head of Hamas' armed "
     "wing, in an overnight strike on Gaza. Strikes have continued almost "
     "daily despite the ceasefire agreed in October 2025.",
     "Source: Reuters  -  7 Dec 2026", "gaza"),
    ("AUSTRALIA  -  SYDNEY",
     "ARREST AT BONDI BEFORE VIGIL",
     "Police arrested a 32-year-old man at Bondi Beach hours before "
     "15,000 people gathered for 'We Are One', a concert marking one "
     "year since the Hanukkah shooting that killed 16.",
     "Source: AFP  -  7 Dec 2026", "bondi"),
    ("ASIA  -  SRI LANKA",
     "120 HELD IN SCAM-CENTRE RAID",
     "Police arrested 120 foreigners in a Colombo cyber-scam centre raid: "
     "79 Vietnamese, 39 Chinese, two Cambodians.",
     "Source: AFP  -  7 Dec 2026", "raid"),
    ("RED SEA  -  SAUDI ARABIA",
     "HOUTHI MISSILE HITS SAUDI PORT",
     "A Houthi missile struck a pier at Farasan Port on the Red Sea coast. "
     "No casualties; the coalition vowed a response.",
     "Source: AFP  -  7 Dec 2026", "redsea"),
    ("BRITAIN  -  DOHA",
     "MI6 CHIEF WARNS OF AI PERIL",
     "MI6's Blaise Metreweli warned of AI's 'potentially catastrophic "
     "risks' and said war with Russia is not 'inexorable'.",
     "Source: Reuters  -  7 Dec 2026", "ai"),
]


def scene_mine(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + w - 40, y + 26, 18, (232, 178, 90))
    cv.poly([(x, y + h), (x + w // 3, y + h // 3), (x + 2 * w // 3, y + h)],
            (168, 132, 92))
    cv.poly([(x + w // 3, y + h), (x + 2 * w // 3, y + h // 4),
             (x + w, y + h)], (140, 108, 76))
    cv.rect(x, y + h - 26, w, 26, SAND)
    cv.poly([(x + w // 2 - 14, y + h - 26), (x + w // 2 + 14, y + h - 26),
             (x + w // 2 + 6, y + h // 3), (x + w // 2 - 6, y + h // 3)],
            (52, 48, 44))


def scene_gaza(cv, x, y, w, h):
    cv.rect(x, y, w, h, (222, 206, 178))
    cv.rect(x, y + h - h // 4, w, h // 4, (120, 104, 88))
    spans = ((0.02, 0.17, 0.55), (0.23, 0.13, 0.72), (0.39, 0.18, 0.45),
             (0.61, 0.14, 0.65), (0.78, 0.18, 0.52), (0.90, 0.08, 0.40))
    for fx, fw, fh in spans:
        bw = int(w * fw)
        bh = int(h * fh)
        cv.rect(x + int(w * fx), y + h - h // 4 - bh, bw, bh, (74, 68, 60))
    cv.circle(x + w - int(w * 0.22), y + h // 3, h // 6, (90, 84, 76))
    cv.circle(x + w - int(w * 0.18), y + h // 5, h // 4, (110, 102, 92))
    cv.circle(x + int(w * 0.19), y + h // 4, h // 8, (232, 150, 60))
    cv.poly([(x + int(w * 0.15), y + h // 3), (x + int(w * 0.23), y + h // 3),
             (x + int(w * 0.19), y + h // 7)], (232, 150, 60))


def scene_bondi(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + w - 42, y + 26, 18, (232, 178, 90))
    cv.rect(x, y + h // 2, w, h // 2, SEA)
    cv.rect(x, y + h // 2 + 10, w, 4, (246, 241, 229))
    cv.rect(x, y + h // 2 + 24, w, 4, (246, 241, 229))
    cv.rect(x, y + h - 18, w, 18, SAND)
    cv.poly([(x + 46, y + h - 18), (x + 78, y + h - 18),
             (x + 62, y + h - 44)], (158, 27, 27))
    cv.vline(x + 62, y + h - 44, 26, INK, 2)


def scene_raid(cv, x, y, w, h):
    cv.rect(x, y, w, h, (38, 44, 58))
    rh = (h - 16) // 2
    for r in range(2):
        for c in range(6):
            lit = (r + c) % 3 != 0
            cv.rect(x + 14 + c * 46, y + 6 + r * rh, 34, max(4, rh - 8),
                    (96, 200, 120) if lit else (70, 80, 96))
    cv.rect(x, y + h - 16, w, 16, RED)
    cv.text(x + 10, y + h - 4, "RAID  -  120 ARRESTED", 0.375, (246, 241, 229))


def scene_redsea(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.rect(x, y + h // 2 + 8, w, h // 2 - 8, SEA)
    cv.rect(x, y + h // 2 + 16, w, 3, (246, 241, 229))
    cv.rect(x, y + h // 2 + 26, w, 3, (246, 241, 229))
    cv.poly([(x + 30, y + h // 2 + 4), (x + w - 30, y + h // 2 + 4),
             (x + w - 52, y + h - 8), (x + 52, y + h - 8)], (52, 48, 44))
    for cx in (70, 120, 170, 220):
        cv.rect(x + cx, y + h // 2 - 14, 36, 18, (158, 27, 27))
    cv.poly([(x + w - 60, y + 14), (x + w - 44, y + 30),
             (x + w - 52, y + 34), (x + w - 66, y + 20)], (232, 150, 60))
    cv.circle(x + w - 46, y + 34, 5, (232, 150, 60))


def scene_ai(cv, x, y, w, h):
    cv.rect(x, y, w, h, (28, 34, 52))
    pts = [(24, 18), (w - 30, 26), (40, h - 22), (w - 44, h - 30),
           (w // 2, 14), (w // 2 + 20, h - 16)]
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[j]
            steps = max(abs(x1 - x0), abs(y1 - y0), 1)
            for s in range(steps + 1):
                cv._set(x + x0 + (x1 - x0) * s // steps,
                        y + y0 + (y1 - y0) * s // steps, (96, 140, 190))
    for px, py in pts:
        cv.circle(x + px, y + py, 6, (140, 200, 240))
    cv.circle(x + w // 2, y + h // 2, 16, (232, 178, 90))


SCENES = {"mine": scene_mine, "gaza": scene_gaza, "bondi": scene_bondi,
          "raid": scene_raid, "redsea": scene_redsea, "ai": scene_ai}


def draw_card(cv, x, y, w, h, story, head_scale, scene_h):
    """One story card: kicker, wrapped headline, scene, body, source."""
    kicker, headline, body, source, scene = story
    cv.text(x, y + 18, kicker, 0.4375, RED)
    head_lines = wrap_text(headline, head_scale, w)
    yy = y + 26
    for line in head_lines[:2]:
        yy += int(FONT_ASCENT * head_scale) + 2
        cv.text(x, yy, line, head_scale, INK)
        yy += int(30 * head_scale) - int(FONT_ASCENT * head_scale) - 2
    sy = yy + 8
    SCENES[scene](cv, x, sy, w, scene_h)
    body_lines = wrap_text(body, 0.5, w)
    cv.para(x, sy + scene_h + 6, body_lines, 0.5, INK, 21)
    cv.text(x, y + h - 4, source, 0.375, MUTED)


def draw_lead(cv):
    """Lead story, full width: text left, drawn scene right."""
    y = 176
    story = STORIES[0]
    kicker, headline, body, source, scene = story
    cv.text(MX, y + 22, kicker, 0.5, RED)
    head_lines = wrap_text(headline, 1.0, 600)
    yy = y + 30
    for line in head_lines[:2]:
        yy += int(FONT_ASCENT * 1.0) + 2
        cv.text(MX, yy, line, 1.0, INK)
        yy += 40 - int(FONT_ASCENT * 1.0) - 2
    lines = wrap_text(body, 0.5, 600)
    yy = cv.para(MX, yy + 8, lines, 0.5, INK, 22)
    cv.text(MX, yy + 24, source, 0.375, MUTED)
    sx, sy, sw, sh = 664, y + 8, 332, 218
    scene_mine(cv, sx, sy, sw, sh)
    cv.rect(sx, sy + sh - 2, sw, 2, RULEC)
    cv.text(sx, sy + sh + 22, "Reko Diq mine, Balochistan.", 0.375, MUTED)


def draw_grid(cv):
    """Two medium cards, then three smaller cards, split by rules."""
    cv.hline(MX, 440, CW, RULEC, 1)
    draw_card(cv, MX, 452, 474, 238, STORIES[1], 0.875, 44)
    cv.vline(MX + 488, 460, 222, RULEC, 1)
    draw_card(cv, MX + 494, 452, 474, 238, STORIES[2], 0.875, 44)
    cv.hline(MX, 702, CW, RULEC, 1)
    xs = (MX, MX + 328, MX + 656)
    for x, story in zip(xs, STORIES[3:6]):
        draw_card(cv, x, 706, 312, 228, story, 0.75, 40)
    cv.vline(MX + 314, 722, 200, RULEC, 1)
    cv.vline(MX + 642, 722, 200, RULEC, 1)


def draw_footer(cv):
    cv.hline(MX, 940, CW, RULEC, 1)
    cv.text(MX, 962, "Sources: Reuters, AFP, AP, CNN  -  All stories from the Monday 7 December 2026 news cycle.",
            0.375, MUTED)
    cv.text(MX, 984, "THE MONDAY WORLD  -  one page, one day. Every story is dated Monday 7 December 2026.",
            0.375, MUTED)


def build_frontpage():
    cv = Canvas()
    draw_masthead(cv)
    draw_lead(cv)
    draw_grid(cv)
    draw_footer(cv)
    return cv


def main():
    cv = build_frontpage()
    png = encode_png(cv.buf, W, H)
    if len(png) > MAX_BYTES:
        print(f"error: entry.png is {len(png)} bytes, over the 1 MiB gate",
              file=sys.stderr)
        return 1
    path = write_entry(png)
    print(f"wrote {path} ({W}x{H}, {len(png)} bytes, "
          f"sha256 {hashlib.sha256(png).hexdigest()[:16]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
