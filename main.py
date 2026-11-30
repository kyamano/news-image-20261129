#!/usr/bin/env python3
"""news-image-20261129 -- draws one image summing up the world news of
Sunday 29 November 2026.

Pure Python 3 standard library, no network, fully deterministic: two runs
write byte-identical PNGs. Output goes to $MAKEFUN_OUTPUT_DIR when set,
else /output when it exists, else the directory holding this script.
"""

import os
import struct
import zlib
from pathlib import Path

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 234)   # warm newsprint
CARD = (255, 255, 255)
INK = (24, 24, 24)
MUTED = (74, 74, 74)
NAVY = (16, 35, 63)
RED = (176, 42, 32)
BLUE = (31, 78, 121)
GREEN = (30, 132, 73)
GOLD = (184, 134, 11)
TEAL = (23, 107, 107)
PURPLE = (108, 52, 131)
BORDER = (206, 200, 186)
LIGHT = (232, 227, 214)
SKY = (214, 228, 240)
YELLOW = (244, 196, 48)
ORANGE = (214, 106, 24)
UNBLUE = (66, 103, 178)

# ------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 cells, '#' = ink. Uppercase ASCII only.
FONT = {
    'A': (" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    'B': ("#### ", "#   #", "#   #", "#### ", "#   #", "#   #", "#### "),
    'C': (" ####", "#    ", "#    ", "#    ", "#    ", "#    ", " ####"),
    'D': ("#### ", "#   #", "#   #", "#   #", "#   #", "#   #", "#### "),
    'E': ("#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#####"),
    'F': ("#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#    "),
    'G': (" ####", "#    ", "#    ", "# ###", "#   #", "#   #", " ### "),
    'H': ("#   #", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    'I': ("#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "#####"),
    'J': ("  ###", "   # ", "   # ", "   # ", "   # ", "#  # ", " ##  "),
    'K': ("#   #", "#  # ", "# #  ", "##   ", "# #  ", "#  # ", "#   #"),
    'L': ("#    ", "#    ", "#    ", "#    ", "#    ", "#    ", "#####"),
    'M': ("#   #", "## ##", "# # #", "# # #", "#   #", "#   #", "#   #"),
    'N': ("#   #", "##  #", "##  #", "# # #", "#  ##", "#  ##", "#   #"),
    'O': (" ### ", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    'P': ("#### ", "#   #", "#   #", "#### ", "#    ", "#    ", "#    "),
    'Q': (" ### ", "#   #", "#   #", "#   #", "# # #", "#  # ", " ## #"),
    'R': ("#### ", "#   #", "#   #", "#### ", "# #  ", "#  # ", "#   #"),
    'S': (" ####", "#    ", "#    ", " ### ", "    #", "    #", "#### "),
    'T': ("#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  "),
    'U': ("#   #", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    'V': ("#   #", "#   #", "#   #", "#   #", "#   #", " # # ", "  #  "),
    'W': ("#   #", "#   #", "#   #", "# # #", "# # #", "## ##", "#   #"),
    'X': ("#   #", "#   #", " # # ", "  #  ", " # # ", "#   #", "#   #"),
    'Y': ("#   #", "#   #", " # # ", "  #  ", "  #  ", "  #  ", "  #  "),
    'Z': ("#####", "    #", "   # ", "  #  ", " #   ", "#    ", "#####"),
    '0': (" ### ", "#   #", "#  ##", "# # #", "##  #", "#   #", " ### "),
    '1': ("  #  ", " ##  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "),
    '2': (" ### ", "#   #", "    #", "   # ", "  #  ", " #   ", "#####"),
    '3': ("#### ", "    #", "    #", " ### ", "    #", "    #", "#### "),
    '4': ("   # ", "  ## ", " # # ", "#  # ", "#####", "   # ", "   # "),
    '5': ("#####", "#    ", "#### ", "    #", "    #", "#   #", " ### "),
    '6': (" ### ", "#    ", "#    ", "#### ", "#   #", "#   #", " ### "),
    '7': ("#####", "    #", "   # ", "  #  ", "  #  ", "  #  ", "  #  "),
    '8': (" ### ", "#   #", "#   #", " ### ", "#   #", "#   #", " ### "),
    '9': (" ### ", "#   #", "#   #", " ####", "    #", "    #", " ### "),
    ' ': ("     ", "     ", "     ", "     ", "     ", "     ", "     "),
    '.': ("     ", "     ", "     ", "     ", "     ", " ##  ", " ##  "),
    ',': ("     ", "     ", "     ", "     ", " ##  ", " ##  ", " #   "),
    "'": ("  #  ", "  #  ", "  #  ", "     ", "     ", "     ", "     "),
    '-': ("     ", "     ", "     ", " ### ", "     ", "     ", "     "),
    ':': ("     ", " ##  ", " ##  ", "     ", " ##  ", " ##  ", "     "),
    ';': ("     ", " ##  ", " ##  ", "     ", " ##  ", " ##  ", " #   "),
    '!': ("  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "     ", "  #  "),
    '?': (" ### ", "#   #", "    #", "   # ", "  #  ", "     ", "  #  "),
    '(': ("   ##", "  #  ", " #   ", " #   ", " #   ", "  #  ", "   ##"),
    ')': ("##   ", "  #  ", "   # ", "   # ", "   # ", "  #  ", "##   "),
    '/': ("    #", "    #", "   # ", "  #  ", " #   ", "#    ", "#    "),
    '&': (" ##  ", "#  # ", "# #  ", " #   ", "# # #", "#  # ", " ## #"),
    '%': ("#   #", "#  # ", "   # ", "  #  ", " #   ", "#  # ", "#   #"),
    '+': ("     ", "  #  ", "  #  ", " ### ", "  #  ", "  #  ", "     "),
    '=': ("     ", "     ", " ### ", "     ", " ### ", "     ", "     "),
    '"': (" # # ", " # # ", "     ", "     ", "     ", "     ", "     "),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def wrap(text, max_w, scale):
    """Greedy word wrap; returns list of lines, each <= max_w px."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray()
        row = bytes(bg) * w
        for _ in range(h):
            self.buf += row

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = c

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                self.buf[i], self.buf[i + 1], self.buf[i + 2] = c
                i += 3

    def hline(self, x, y, w, c):
        self.rect(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.rect(x, y, 1, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.px(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) ** 2) ** 0.5) if abs(yy - cy) <= r else -1
            if dx < 0:
                continue
            if fill:
                self.rect(cx - dx, yy, 2 * dx + 1, 1, c)
            else:
                self.px(cx - dx, yy, c)
                self.px(cx + dx, yy, c)

    def poly(self, pts, c):
        """Scanline fill of a simple polygon."""
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.rect(int(xs[j]), y, max(1, int(xs[j + 1]) - int(xs[j])), 1, c)

    def text(self, x, y, s, scale, c):
        cx = x
        for ch in s:
            g = FONT.get(ch, FONT['?'])
            for r in range(7):
                row = g[r]
                for cc in range(5):
                    if row[cc] == '#':
                        self.rect(cx + cc * scale, y + r * scale, scale, scale, c)
            cx += 6 * scale
        return cx

    def text_center(self, y, s, scale, c):
        self.text((self.w - text_width(s, scale)) // 2, y, s, scale, c)


# ------------------------------------------------------------------ icons
# Each icon draws inside a ~56x56 box whose top-left is (ox, oy).

def icon_quake(cv, ox, oy):
    cv.rect(ox + 2, oy + 40, 52, 4, INK)
    cv.rect(ox + 2, oy + 48, 52, 4, INK)
    pts = [(ox + 2, oy + 22), (ox + 10, oy + 22), (ox + 14, oy + 8),
           (ox + 20, oy + 34), (ox + 26, oy + 14), (ox + 32, oy + 28),
           (ox + 38, oy + 6), (ox + 44, oy + 22), (ox + 52, oy + 22)]
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], RED)
        cv.line(a[0], a[1] + 1, b[0], b[1] + 1, RED)


def icon_racecar(cv, ox, oy):
    cv.rect(ox + 4, oy + 26, 46, 12, RED)
    cv.rect(ox + 18, oy + 16, 20, 12, RED)
    cv.rect(ox + 22, oy + 19, 12, 8, SKY)
    cv.circle(ox + 14, oy + 40, 7, INK)
    cv.circle(ox + 42, oy + 40, 7, INK)
    cv.circle(ox + 14, oy + 40, 3, LIGHT)
    cv.circle(ox + 42, oy + 40, 3, LIGHT)
    cv.line(ox + 2, oy + 30, ox - 4, oy + 30, GOLD)
    cv.line(ox + 2, oy + 34, ox - 6, oy + 34, GOLD)


def icon_moto(cv, ox, oy):
    cv.circle(ox + 11, oy + 42, 10, INK, fill=False)
    cv.circle(ox + 45, oy + 42, 10, INK, fill=False)
    cv.circle(ox + 11, oy + 42, 2, INK)
    cv.circle(ox + 45, oy + 42, 2, INK)
    cv.line(ox + 11, oy + 42, ox + 26, oy + 24, RED)
    cv.line(ox + 45, oy + 42, ox + 30, oy + 24, RED)
    cv.line(ox + 26, oy + 24, ox + 39, oy + 24, RED)
    cv.line(ox + 39, oy + 24, ox + 45, oy + 14, RED)
    cv.line(ox + 45, oy + 14, ox + 50, oy + 10, RED)
    cv.line(ox + 30, oy + 24, ox + 24, oy + 34, RED)


def icon_swiss(cv, ox, oy):
    cv.rect(ox + 6, oy + 6, 44, 44, RED)
    cv.rect(ox + 22, oy + 14, 12, 28, CARD)
    cv.rect(ox + 14, oy + 22, 28, 12, CARD)


def icon_troops(cv, ox, oy):
    # transport plane flying in: fuselage, nose, wings, tail, windows
    cv.poly([(ox + 46, oy + 22), (ox + 54, oy + 26), (ox + 46, oy + 30)], NAVY)
    cv.rect(ox + 6, oy + 22, 42, 8, NAVY)
    cv.rect(ox + 22, oy + 30, 10, 14, NAVY)
    cv.rect(ox + 8, oy + 14, 6, 8, NAVY)
    cv.rect(ox + 12, oy + 24, 5, 4, SKY)
    cv.rect(ox + 19, oy + 24, 5, 4, SKY)
    cv.rect(ox + 26, oy + 24, 5, 4, SKY)
    cv.line(ox + 2, oy + 26, ox - 4, oy + 26, GOLD)
    cv.line(ox + 2, oy + 30, ox - 6, oy + 30, GOLD)


def icon_missile(cv, ox, oy):
    cv.poly([(ox + 28, oy + 4), (ox + 22, oy + 18), (ox + 34, oy + 18)], RED)
    cv.rect(ox + 23, oy + 18, 10, 22, INK)
    cv.poly([(ox + 23, oy + 40), (ox + 15, oy + 50), (ox + 23, oy + 46)], INK)
    cv.poly([(ox + 33, oy + 40), (ox + 41, oy + 50), (ox + 33, oy + 46)], INK)
    cv.poly([(ox + 28, oy + 44), (ox + 24, oy + 54), (ox + 32, oy + 54)], ORANGE)


def icon_tanker(cv, ox, oy):
    cv.poly([(ox + 4, oy + 30), (ox + 52, oy + 30), (ox + 46, oy + 44),
             (ox + 10, oy + 44)], NAVY)
    cv.rect(ox + 10, oy + 18, 10, 12, RED)
    cv.rect(ox + 22, oy + 18, 10, 12, GOLD)
    cv.rect(ox + 34, oy + 18, 10, 12, GREEN)
    cv.poly([(ox + 48, oy + 8), (ox + 43, oy + 18), (ox + 53, oy + 18)], ORANGE)
    cv.rect(ox + 2, oy + 48, 52, 3, BLUE)


def icon_podiums(cv, ox, oy):
    cv.poly([(ox + 6, oy + 28), (ox + 20, oy + 28), (ox + 24, oy + 50),
             (ox + 2, oy + 50)], BLUE)
    cv.poly([(ox + 34, oy + 28), (ox + 48, oy + 28), (ox + 52, oy + 50),
             (ox + 30, oy + 50)], RED)
    cv.line(ox + 13, oy + 28, ox + 13, oy + 14, INK)
    cv.line(ox + 41, oy + 28, ox + 41, oy + 14, INK)
    cv.circle(ox + 13, oy + 12, 3, INK)
    cv.circle(ox + 41, oy + 12, 3, INK)
    cv.line(ox + 6, oy + 20, ox + 20, oy + 20, INK)


def icon_helmet(cv, ox, oy):
    cv.circle(ox + 28, oy + 30, 18, UNBLUE)
    cv.rect(ox + 8, oy + 30, 40, 16, CARD)  # cut lower half -> dome
    cv.rect(ox + 6, oy + 30, 44, 5, UNBLUE)
    cv.rect(ox + 10, oy + 46, 36, 3, GREEN)
    cv.line(ox + 28, oy + 12, ox + 28, oy + 6, GREEN)
    cv.line(ox + 28, oy + 6, ox + 38, oy + 10, GREEN)


# ---------------------------------------------------------------- content
HERO_KICKER = "SPAIN DECIDES"
HERO_HEAD = "SANCHEZ OUT AS SPAIN SWINGS RIGHT"
HERO_SUMMARY = ("PEOPLE'S PARTY WINS 132 SEATS. WITH VOX'S 52, THE RIGHT HOLDS "
                "184 SEATS, A MAJORITY. SANCHEZ CONCEDES AFTER EIGHT YEARS "
                "IN POWER AND CALLS FEIJOO TO CONGRATULATE HIM.")

CARDS = [
    ("EARTHQUAKE", RED, "M7.4 QUAKE SHAKES ALASKA",
     "TSUNAMI WARNING ISSUED, THEN LIFTED. NO WAVES SEEN.", icon_quake),
    ("FORMULA 1", GREEN, "ANTONELLI WINS IN QATAR",
     "DEBRIS COSTS RUSSELL THE LEAD. 10TH WIN OF 2026.", icon_racecar),
    ("MOTOGP", GREEN, "MARQUEZ BOWS OUT SECOND",
     "FERNANDEZ WINS VALENCIA FINALE. APRILIA TAKE TITLE.", icon_moto),
    ("SWITZERLAND", BLUE, "SWISS BACK EASIER ARMS SALES",
     "54.3% VOTE YES. VAT RISE REJECTED. FIREWORKS BANNED.", icon_swiss),
    ("DEFENCE", NAVY, "PAKISTAN SENDS TROOPS TO SAUDI",
     "DEFENCE PACT ACTIVATED AFTER HOUTHI ATTACKS.", icon_troops),
    ("RED SEA WAR", RED, "SAUDIS DOWN HOUTHI MISSILES",
     "THREE MISSILES INTERCEPTED. COALITION VOWS RESPONSE.", icon_missile),
    ("STRAIT OF HORMUZ", ORANGE, "TANKERS HIT MINES IN HORMUZ",
     "FIRE AFTER BLAST IN STRAIT AS US BLOCKADE BITES.", icon_tanker),
    ("ISRAEL", BLUE, "ISRAEL TALKS END WITH NO DEAL",
     "NETANYAHU AND EISENKOT FAIL TO AGREE ROTATION.", icon_podiums),
    ("GAZA", TEAL, "ISRAEL BACKS GAZA FORCE PILOT",
     "CARETAKER GOVERNMENT APPROVES TRIAL DEPLOYMENT.", icon_helmet),
]

BRIEFS = [
    "UN RAPPORTEUR ALBANESE REACHES MEXICO AFTER COSTA RICA DENIES HER ENTRY",
    "WSJ: SPACEX AND TESLA NEAR ALL-STOCK MERGER, THE BIGGEST DEAL EVER",
    "BANGLADESH CLASHES KILL AT LEAST ONE AS LOCKDOWN BEGINS OVER HASINA RETURN",
    "SEOUL SPY AGENCY DENIES OFFERING CHINA INTEL ON TAIWAN",
    "NEW ZEALAND IN CONTROL ON DAY 4 OF CHRISTCHURCH TEST",
    "13 KILLED AS SUV RAMS TRUCK IN JHARKHAND; DEVOTEES ON WAY TO TEMPLE",
    "FOUR KILLED IN DELHI FIRE AT E-RICKSHAW CHARGING POINT",
    "SINDAROV BEATS GUKESH IN GAME 5, LEADS WORLD CHESS TITLE 3-2",
    "GUNMEN KILL 11 COAL MINERS IN BALOCHISTAN AMBUSH",
    "IRAQ GIVES LIFE TERMS TO SEVEN FRENCHMEN WHO JOINED IS",
    "SPACEX CALLS REPORT IRAN USED STARLINK 'PATENTLY FALSE'",
    "PHILIPPINES SEEKS WORKERS 'TRICKED' INTO JOINING RUSSIAN ARMY",
    "INDIA BLOC MEETS STALIN IN CHENNAI OVER DELIMITATION BILL",
]


def draw_hero(cv):
    x0, y0, w, h = 16, 112, 992, 174
    cv.rect(x0, y0, w, h, CARD)
    cv.rect(x0, y0, w, 4, RED)
    cv.rect(x0, y0, w, h, BORDER)  # placeholder border overwritten below
    # border only: repaint interior
    cv.rect(x0 + 1, y0 + 1, w - 2, h - 2, CARD)
    cv.rect(x0, y0, w, 4, RED)
    # Spanish flag on a pole, left
    cv.vline(52, y0 + 22, 118, INK)
    cv.rect(56, y0 + 22, 96, 12, RED)
    cv.rect(56, y0 + 34, 96, 20, YELLOW)
    cv.rect(56, y0 + 54, 96, 12, RED)
    # ballot box
    cv.rect(56, y0 + 96, 110, 56, NAVY)
    cv.rect(56, y0 + 96, 110, 10, (10, 25, 48))
    cv.rect(96, y0 + 92, 30, 6, PAPER)
    cv.rect(100, y0 + 70, 22, 24, PAPER)
    cv.line(104, y0 + 82, 109, y0 + 88, RED)
    cv.line(109, y0 + 88, 118, y0 + 74, RED)
    cv.line(104, y0 + 83, 109, y0 + 89, RED)
    cv.line(109, y0 + 89, 118, y0 + 75, RED)
    # text
    tx = 196
    cv.text(tx, y0 + 16, HERO_KICKER, 2, RED)
    cv.text(tx, y0 + 44, HERO_HEAD, 3, INK)
    lines = wrap(HERO_SUMMARY, 1008 - tx - 16, 2)
    yy = y0 + 92
    for ln in lines[:3]:
        cv.text(tx, yy, ln, 2, MUTED)
        yy += 18


def draw_card(cv, x, y, w, h, kicker, kcolor, head, summary, icon):
    cv.rect(x, y, w, h, CARD)
    cv.rect(x, y, w, 4, kcolor)
    # thin border
    cv.hline(x, y + h - 1, w, BORDER)
    cv.vline(x, y, h, BORDER)
    cv.vline(x + w - 1, y, h, BORDER)
    # icon zone
    icon(cv, x + 12, y + 46)
    tx = x + 84
    tw = w - 84 - 12
    cv.text(tx, y + 12, kicker, 2, kcolor)
    hl = wrap(head, tw, 2)
    yy = y + 34
    for ln in hl[:2]:
        cv.text(tx, yy, ln, 2, INK)
        yy += 17
    sl = wrap(summary, tw, 2)
    yy = y + 34 + 2 * 17 + 6
    for ln in sl[:3]:
        cv.text(tx, yy, ln, 2, MUTED)
        yy += 16


def draw(cv):
    # header
    cv.rect(0, 0, W, 104, NAVY)
    cv.text_center(14, "THE WORLD IN ONE DAY", 5, PAPER)
    cv.text_center(60, "SUNDAY 29 NOVEMBER 2026", 2, (200, 210, 225))
    cv.rect(0, 100, W, 4, RED)
    draw_hero(cv)
    # grid of 9 cards
    cw, ch, gap, mx = 324, 149, 10, 16
    gy = 296
    for i, (kick, kc, head, summ, icon) in enumerate(CARDS):
        cx = mx + (i % 3) * (cw + gap)
        cy = gy + (i // 3) * (ch + gap)
        draw_card(cv, cx, cy, cw, ch, kick, kc, head, summ, icon)
    # briefs
    by = 776
    cv.text(16, by, "ALSO ON SUNDAY 29 NOVEMBER", 2, RED)
    cv.hline(16, by + 20, 992, BORDER)
    yy = by + 30
    for b in BRIEFS:
        cv.rect(18, yy + 4, 6, 6, RED)
        cv.text(34, yy, b, 2, INK)
        yy += 17


# -------------------------------------------------------------------- png
def png_bytes(rgb, w, h):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def output_dir():
    env = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env:
        return Path(env)
    if Path("/output").is_dir():
        return Path("/output")
    return Path(__file__).resolve().parent


def main():
    cv = Canvas(W, H, PAPER)
    draw(cv)
    data = png_bytes(cv.buf, W, H)
    out = output_dir()
    out.mkdir(parents=True, exist_ok=True)
    (out / "entry.png").write_bytes(data)
    print(f"wrote {out / 'entry.png'} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
