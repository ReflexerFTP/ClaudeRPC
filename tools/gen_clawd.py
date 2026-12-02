"""Аватарки для Discord RPC на основе Clawd — пиксельного маскота Claude Code.

Clawd взят пиксель в пиксель (12x8 клеток, цвет терминала rgb(215,119,87)),
эмоции и предметы дорисованы в том же пиксельном стиле. Значки статуса —
настоящая звёздочка Claude (tools/src/claude-spark-white.png, отрисована из SVG).

Запуск: python tools/gen_clawd.py  -> assets/*.png и assets/preview.png
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
SPARK = os.path.join(ROOT, "tools", "src", "claude-spark-white.png")
N = 32          # холст 32x32 пикселя
SIZE = 512      # итог 512x512 (каждый пиксель = 16x16)

PAL = {
    "O": (215, 119, 87),   # Clawd
    "K": (16, 16, 16),
    "W": (246, 242, 234),
    "C": (230, 214, 186),
    "g": (88, 88, 98),
    "G": (160, 164, 176),
    "Y": (250, 200, 60),
    "y": (214, 150, 30),
    "B": (74, 140, 228),
    "b": (40, 78, 160),
    "L": (184, 220, 255),
    "N": (96, 214, 122),
    "n": (40, 140, 70),
    "R": (226, 72, 66),
    "F": (246, 128, 40),
    "P": (170, 150, 246),
    "M": (150, 96, 54),
    "m": (110, 68, 36),
    "D": (22, 24, 26),
}

# Clawd: 12x8 клеток
CLAWD = [
    "..OOOOOOOO..",
    "..OOOOOOOO..",
    "OOOOOOOOOOOO",
    "OOOOOOOOOOOO",
    "..OOOOOOOO..",
    "..OOOOOOOO..",
    "..O.O..O.O..",
    "..O.O..O.O..",
]

GLYPHS = {
    "<": ["..#", ".#.", "#..", ".#.", "..#"],
    ">": ["#..", ".#.", "..#", ".#.", "#.."],
    "/": ["...#", "..#.", ".##.", ".#..", "#..."],
    "?": [".##.", "#..#", "...#", "..#.", ".#..", "....", ".#.."],
    "!": ["#", "#", "#", "#", ".", "#"],
    "Z": ["#####", "...#.", "..#..", ".#...", "#####"],
    "z": ["####", "..#.", ".#..", "####"],
    "{": [".##", ".#.", "#..", ".#.", ".##"],
    "}": ["##.", ".#.", "..#", ".#.", "##."],
    "_": ["....", "....", "....", "....", "####"],
}


class Pix:
    def __init__(self, glow, bg=(26, 23, 22)):
        self.img = Image.new("RGBA", (N, N), bg + (255,))
        self.bg = bg
        cx, cy = 16, 19
        for y in range(N):
            for x in range(N):
                t = max(0.0, 1 - math.hypot(x + 0.5 - cx, y + 0.5 - cy) / 17)
                lv = round(t * 4) / 4 * 0.30
                self.img.putpixel((x, y), tuple(int(bg[i] + (glow[i] - bg[i]) * lv) for i in range(3)) + (255,))
        # тень под Clawd
        for x in range(7, 25):
            self.px(x, 30, tuple(int(c * 0.6) for c in self.get(x, 30)))

    def get(self, x, y):
        return self.img.getpixel((x, y))[:3]

    def px(self, x, y, c):
        if 0 <= x < N and 0 <= y < N:
            if isinstance(c, str):
                c = PAL[c]
            self.img.putpixel((int(x), int(y)), c + (255,))

    def rect(self, x, y, w, h, c):
        for j in range(h):
            for i in range(w):
                self.px(x + i, y + j, c)

    def sprite(self, x, y, rows, color=None):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch == ".":
                    continue
                self.px(x + i, y + j, color if ch == "#" and color else ch)

    def glyph(self, x, y, ch, color):
        self.sprite(x, y, GLYPHS[ch], color)

    def disc(self, cx, cy, r, c, r_in=-1.0):
        for y in range(N):
            for x in range(N):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if r_in <= d <= r:
                    self.px(x, y, c)

    # --- Clawd ---
    def clawd(self, ox=4, oy=14, s=2, arms="", eyes="normal", look=None):
        cells = [list(r) for r in CLAWD]
        # поднятая рука: плечо остаётся, кисть уходит вверх по краю
        if arms in ("right", "both"):
            cells[3][10] = cells[3][11] = "."
            cells[1][11] = cells[0][11] = "O"
        if arms in ("left", "both"):
            cells[3][0] = cells[3][1] = "."
            cells[1][0] = cells[0][0] = "O"
        for r, row in enumerate(cells):
            for c, ch in enumerate(row):
                if ch == "O":
                    self.rect(ox + c * s, oy + r * s, s, s, "O")
        if s == 1:
            lx, ly = look or (0, 0)
            self.px(ox + 3 + lx, oy + 1 + ly, "K")
            self.px(ox + 8 + lx, oy + 1 + ly, "K")
            return
        self.ex = [(ox + 3 * s, oy + s), (ox + 8 * s, oy + s)]
        if eyes:
            self.eyes(eyes)

    def eyes(self, kind):
        for n, (x, y) in enumerate(self.ex):
            pts = {
                "normal": [(0, 0), (1, 0), (0, 1), (1, 1)],
                "up": [(0, -1), (1, -1), (0, 0), (1, 0)],
                "upright": [(1, -1), (2, -1), (1, 0), (2, 0)],
                "upleft": [(-1, -1), (0, -1), (-1, 0), (0, 0)],
                "down": [(0, 1), (1, 1), (0, 2), (1, 2)],
                "right": [(1, 0), (2, 0), (1, 1), (2, 1)],
                "half": [(0, 1), (1, 1)],
                "wide": [(0, -1), (1, -1), (0, 0), (1, 0), (0, 1), (1, 1)],
                "happy": [(-1, 1), (0, 0), (1, 0), (2, 1)],
                "closed": [(-1, 0), (0, 1), (1, 1), (2, 0)],
                "x": [(-1, -1), (2, -1), (0, 0), (1, 0), (0, 1), (1, 1), (-1, 2), (2, 2)],
                "squint": [(-1, -1), (0, 0), (1, 0), (0, 1), (1, 1), (-1, 2)],
            }[kind]
            for dx, dy in pts:
                if kind == "squint" and n == 1:
                    dx = 1 - dx
                self.px(x + dx, y + dy, "K")

    def save(self, name):
        out = self.img.resize((SIZE, SIZE), Image.NEAREST).convert("RGB")
        out.save(os.path.join(OUT, name + ".png"), optimize=True)
        return out


def sparkle(p, x, y, c="Y"):
    p.sprite(x, y, ["..#..", "..#..", "##.##", "..#..", "..#.."], c)


def small_sparkle(p, x, y, c="Y"):
    p.sprite(x, y, [".#.", "#.#", ".#."], c)


def bubble(p, x, y, w, h, c="W", tail=None):
    p.rect(x + 1, y, w - 2, h, c)
    p.rect(x, y + 1, w, h - 2, c)
    for (tx, ty) in tail or []:
        p.px(tx, ty, c)


# ---------------- сцены ----------------

def s_hello():
    p = Pix((240, 160, 110))
    p.clawd(arms="right", eyes="happy")
    p.sprite(27, 9, ["#..", ".#.", "..."], "Y")
    p.sprite(29, 11, ["##"], "Y")
    p.sprite(24, 9, ["#", "#"], "Y")
    sparkle(p, 2, 4)
    small_sparkle(p, 8, 9)
    return p


def s_thinking():
    p = Pix((150, 130, 230))
    p.clawd(eyes="upright")
    p.sprite(15, 1, [
        "......WWWW......",
        "...WWWWWWWWWW...",
        ".WWWWWWWWWWWWWW.",
        "WWWWWWWWWWWWWWWW",
        "WWWWWWWWWWWWWWWW",
        ".WWWWWWWWWWWWWW.",
        "...WWWWWWWWWW...",
        "......WWWW......",
    ])
    for x in (18, 22, 26):
        p.rect(x, 4, 2, 2, "P")
    p.rect(19, 10, 2, 2, "W")
    p.px(18, 12, "W")
    return p


def s_coding():
    p = Pix((90, 200, 140))
    p.clawd(eyes="half")
    for (x, y) in p.ex:
        p.sprite(x - 1, y - 1, ["####", "#..#", "#..#", "####"], "K")
    p.rect(13, 16, 6, 1, "K")
    p.rect(1, 1, 16, 10, "g")
    p.rect(2, 2, 14, 8, "D")
    p.glyph(3, 4, "<", "N")
    p.glyph(7, 4, "/", "N")
    p.glyph(12, 4, ">", "N")
    return p


def s_writing():
    p = Pix((240, 200, 120))
    p.clawd(eyes="upright")
    p.rect(20, 1, 10, 12, "W")
    for i, y in enumerate((3, 5, 7, 9)):
        p.rect(22, y, 6 - (i % 2) * 2, 1, "G")
    for i in range(7):
        p.px(30 - i, 5 + i, "Y")
        p.px(31 - i, 5 + i, "y")
    p.px(23, 12, "C")
    p.px(22, 13, "K")
    return p


def s_reading():
    p = Pix((110, 160, 240))
    p.clawd(eyes="down")
    p.rect(5, 21, 22, 8, "b")
    p.rect(6, 21, 9, 7, "W")
    p.rect(17, 21, 9, 7, "C")
    p.rect(15, 21, 2, 8, "B")
    for y in (23, 25):
        p.rect(7, y, 7, 1, "G")
        p.rect(18, y, 7, 1, "G")
    return p


def s_searching():
    p = Pix((240, 190, 90))
    p.clawd(eyes=None)
    (lx, ly), (rx, ry) = p.ex
    p.rect(lx, ly, 2, 2, "K")
    cx, cy = rx + 1, ry + 1
    p.disc(cx, cy, 4.2, "L")
    p.disc(cx, cy, 5.3, "g", 4.2)
    p.rect(rx - 1, ry - 1, 4, 4, "K")
    p.px(rx, ry - 1, "W")
    for i in range(5):
        p.rect(cx + 3 + i, cy + 3 + i, 2, 2, "M")
    return p


def s_terminal():
    p = Pix((80, 210, 120))
    p.clawd(eyes="up")
    p.rect(6, 1, 20, 11, "g")
    p.rect(7, 3, 18, 8, "D")
    for i, c in enumerate("RYN"):
        p.px(8 + i * 2, 2, c)
    p.glyph(9, 5, ">", "N")
    p.glyph(13, 5, "_", "N")
    return p


def s_web():
    p = Pix((90, 170, 240))
    p.clawd(eyes="upright")
    cx, cy, r = 25.5, 6.5, 5.6
    p.disc(cx, cy, r, "B")
    for y in range(N):
        for x in range(N):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            if math.hypot(dx, dy) <= r and (abs(dx) < 0.6 or abs(dy) < 0.6 or abs(math.hypot(dx * 2.2, dy) - r) < 0.9):
                p.px(x, y, "L")
    return p


def s_agents():
    p = Pix((240, 150, 100))
    p.clawd(eyes="normal")
    p.sprite(12, 10, ["Y..YY..Y", "YY.YY.YY", "YYYYYYYY", "yyyyyyyy"])
    p.clawd(ox=1, oy=2, s=1, look=(1, 0))
    p.clawd(ox=19, oy=2, s=1, look=(-1, 0))
    return p


def s_waiting():
    p = Pix((250, 190, 70))
    p.clawd(arms="right", eyes="wide")
    bubble(p, 2, 1, 10, 11, "Y", tail=[(10, 12), (11, 13)])
    p.glyph(5, 3, "?", "K")
    return p


def s_question():
    p = Pix((110, 200, 230))
    p.clawd(eyes="upleft")
    bubble(p, 1, 1, 13, 10, "W", tail=[(10, 11), (11, 12)])
    p.sprite(3, 2, [".##.", "#..#", "...#", "..#.", ".#..", "....", ".#.."], "B")
    p.glyph(9, 2, "!", "B")
    return p


def s_done():
    p = Pix((110, 220, 140))
    p.clawd(arms="both", eyes="happy")
    p.disc(26, 6, 4.8, "n")
    p.disc(26, 6, 4.0, "N")
    p.sprite(23, 4, ["....#", "...#.", "#.#..", ".#..."], "W")
    sparkle(p, 2, 3)
    small_sparkle(p, 8, 9)
    small_sparkle(p, 17, 3)
    return p


def s_idle():
    p = Pix((200, 150, 120))
    p.clawd(eyes="normal")
    bubble(p, 18, 3, 12, 7, "W", tail=[(19, 10), (18, 11)])
    for x in (20, 23, 26):
        p.rect(x, 6, 2, 2, "G")
    return p


def s_sleeping():
    p = Pix((110, 110, 200), bg=(18, 18, 30))
    p.clawd(eyes="closed")
    p.sprite(7, 6, [
        "..........W",
        ".........WW",
        "........BB.",
        "......BBBB.",
        "....BBBBBB.",
        "..BBBBBBBB.",
        ".BBBBBBBBB.",
        "WWWWWWWWWW.",
    ])
    p.glyph(25, 2, "Z", "P")
    p.glyph(21, 8, "z", "P")
    p.px(19, 12, "P")
    return p


def s_error():
    p = Pix((240, 80, 80))
    p.clawd(eyes="x")
    p.sprite(5, 9, [".L.", ".L.", "LLL", "LLL", ".L."])
    p.disc(26, 6, 5.2, "R")
    p.glyph(26, 3, "!", "W")
    return p


def s_planning():
    p = Pix((170, 140, 240))
    p.clawd(eyes="down")
    p.rect(7, 19, 18, 12, "M")
    p.rect(8, 20, 16, 10, "W")
    p.rect(13, 18, 6, 2, "G")
    for i, y in enumerate((22, 25, 28)):
        p.sprite(9, y - 1, ["###", "#.#", "###"], "G")
        if i < 2:
            p.px(10, y, "n")
            p.px(11, y - 1, "n")
        p.rect(13, y, 9 - i * 2, 1, "G")
    return p


def s_compact():
    p = Pix((120, 200, 220))
    p.clawd(eyes="squint")
    for side, x in ((1, 0), (-1, 31)):
        for i in range(3):
            p.px(x + side * i, 20, "L")
        p.px(x + side * 2, 19, "L")
        p.px(x + side * 2, 21, "L")
        p.px(x + side * 1, 18, "L")
        p.px(x + side * 1, 22, "L")
    p.glyph(11, 4, "{", "L")
    p.glyph(18, 4, "}", "L")
    return p


def s_build():
    p = Pix((250, 180, 60))
    p.clawd(eyes="half")
    p.sprite(9, 8, [
        "....yyyyyy....",
        "..YYYYyyYYYY..",
        ".YYYYYyyYYYYY.",
        ".YYYYYyyYYYYY.",
        "YYYYYYyyYYYYYY",
        "yyyyyyyyyyyyyy",
    ])
    p.sprite(25, 20, ["G.G", "GGG", ".G.", ".G.", ".G.", ".G.", ".G."])
    return p


def s_test():
    p = Pix((140, 230, 120))
    p.clawd(eyes="upright")
    p.sprite(20, 0, [
        "....GGG....",
        "....G.G....",
        "....G.G....",
        "...G...G...",
        "..G.....G..",
        ".GNNNNNNNG.",
        ".GNNWNNNNG.",
        "GNNNNNWNNNG",
        "GNWNNNNNNNG",
        "GGGGGGGGGGG",
    ])
    p.px(25, 2, "W")
    return p


def s_git():
    p = Pix((240, 120, 70))
    p.clawd(eyes="upright")
    c = (240, 90, 50)
    p.rect(16, 6, 16, 2, c)
    p.disc(24, 7, 4.2, c)
    p.disc(24, 7, 2.0, p.get(24, 2))
    return p


def s_install():
    p = Pix((200, 150, 90))
    p.clawd(eyes="upright")
    p.sprite(19, 1, [
        "....CCCCC....",
        "..CCCCYCCCC..",
        "CCCCCCYCCCCCC",
        "MMMMMMMmmmmmm",
        "MMMMMMMmmmmmm",
        "MMMMMMMmmmmmm",
        "MMMMMMMmmmmmm",
        "MMMMMMMmmmmmm",
        "..MMMMMmmmm..",
    ])
    p.rect(25, 4, 1, 6, "Y")
    return p


def s_server():
    p = Pix((120, 160, 250))
    p.clawd(eyes="upright")
    p.sprite(17, 1, [
        "......LLLL....",
        "....LLLLLLLL..",
        "..LLLLLLLLLLL.",
        ".LLLLLLLLLLLLL",
        "LLLLLLLLLLLLLL",
        ".LLLLLLLLLLLL.",
    ])
    for x in (20, 24, 28):
        p.rect(x, 8, 1, 2, "L")
    return p


def s_tools():
    p = Pix((170, 180, 200))
    p.clawd(eyes="upleft")
    cx, cy = 25.5, 6.5
    for y in range(N):
        for x in range(N):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d = math.hypot(dx, dy)
            a = math.degrees(math.atan2(dy, dx)) % 45
            if d <= 3.8 or (d <= 5.6 and (a < 12 or a > 33)):
                p.px(x, y, "G")
    p.disc(cx, cy, 1.6, p.bg)
    return p


def s_fire():
    p = Pix((250, 110, 50))
    heights = [3, 5, 4, 7, 5, 9, 6, 8, 10, 7, 9, 11, 8, 10, 9, 7, 9, 6, 8, 5, 7, 4, 5, 3]
    for i, h in enumerate(heights):
        x = 4 + i
        for j in range(h):
            p.px(x, 21 - j - 4, "R" if j > h * 0.55 else "F")
        if h > 5:
            for j in range(h // 2):
                p.px(x, 16 - j - 1, "Y")
    p.clawd(eyes=None)
    p.rect(8, 15, 16, 1, "K")
    for (x, y) in p.ex:
        p.rect(x - 1, y - 1, 5, 3, "K")
        p.px(x, y - 1, "g")
    return p


def s_night():
    p = Pix((90, 90, 170), bg=(16, 16, 28))
    p.clawd(eyes="half")
    p.disc(25, 6, 4.6, "Y")
    p.disc(27, 4.6, 4.2, (16, 16, 28))
    for (x, y) in ((3, 3), (12, 2), (18, 7), (30, 13), (8, 10)):
        p.px(x, y, "W")
    p.rect(0, 22, 4, 6, "W")
    p.rect(0, 22, 4, 1, "M")
    p.sprite(4, 23, ["#.", ".#", ".#", "#."], "W")
    p.sprite(1, 18, ["#.", ".#", "#.", ".#"], "G")
    return p


SCENES = {
    "hello": s_hello, "thinking": s_thinking, "coding": s_coding, "writing": s_writing,
    "reading": s_reading, "searching": s_searching, "terminal": s_terminal, "web": s_web,
    "agents": s_agents, "waiting": s_waiting, "question": s_question, "done": s_done,
    "idle": s_idle, "sleeping": s_sleeping, "error": s_error, "planning": s_planning,
    "compact": s_compact, "build": s_build, "test": s_test, "git": s_git,
    "install": s_install, "server": s_server, "tools": s_tools, "fire": s_fire, "night": s_night,
}

STATUS = {
    "work": (88, 200, 120), "think": (150, 130, 230), "wait": (240, 180, 50),
    "error": (225, 70, 70), "done": (70, 190, 110), "sleep": (110, 110, 190),
}


def make_status():
    spark = Image.open(SPARK).convert("RGBA")
    n = 512
    for name, color in STATUS.items():
        img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        ImageDraw.Draw(img).ellipse((0, 0, n - 1, n - 1), fill=(217, 119, 87, 255))
        ImageDraw.Draw(img).ellipse((28, 28, n - 29, n - 29), fill=color + (255,))
        sp = spark.resize((300, 300), Image.LANCZOS)
        img.alpha_composite(sp, (106, 106))
        img.resize((128, 128), Image.LANCZOS).save(os.path.join(OUT, "st_" + name + ".png"), optimize=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    thumbs = [(name, fn().save(name)) for name, fn in SCENES.items()]
    make_status()
    cols, t = 5, 200
    rows = math.ceil(len(thumbs) / cols)
    sheet = Image.new("RGB", (cols * t, rows * (t + 26)), (14, 14, 16))
    sd = ImageDraw.Draw(sheet)
    f = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
    for i, (name, im) in enumerate(thumbs):
        x, y = (i % cols) * t, (i // cols) * (t + 26)
        sheet.paste(im.resize((t - 12, t - 12), Image.NEAREST), (x + 6, y + 6))
        sd.text((x + t // 2, y + t + 8), name, fill=(220, 220, 220), font=f, anchor="mm")
    sheet.save(os.path.join(OUT, "preview.png"))
    print("ok", len(thumbs))


if __name__ == "__main__":
    main()
