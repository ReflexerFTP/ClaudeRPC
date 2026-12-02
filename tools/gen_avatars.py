"""Рисует аватарки-эмоции для Discord RPC (512x512) и маленькие значки статуса (128x128).

Запуск: python tools/gen_avatars.py  -> assets/*.png и assets/preview.png
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
S = 4                      # суперсэмплинг
W = 512

CORAL = (217, 119, 87)
CORAL_D = (184, 92, 62)
CORAL_L = (236, 152, 122)
INK = (38, 24, 20)
WHITE = (250, 246, 240)
BLUSH = (240, 140, 140)

FONTS = "C:/Windows/Fonts/"


def font(name, size):
    return ImageFont.truetype(FONTS + name, size * S)


def P(*v):
    return [x * S for x in v]


class Pic:
    def __init__(self, glow=(217, 119, 87), bg=(30, 26, 24), squash=1.0):
        self.img = Image.new("RGBA", (W * S, W * S), bg + (255,))
        self.glow = glow
        self.squash = squash
        self._glow(glow)
        self.d = ImageDraw.Draw(self.img)

    def _glow(self, c):
        g = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(g)
        gd.ellipse(P(56, 96, 456, 496), fill=c + (90,))
        g = g.filter(ImageFilter.GaussianBlur(70 * S))
        self.img.alpha_composite(g)

    # --- тело ---
    def body(self, dy=0):
        sq = self.squash
        cx, top, bot = 256, 168 + dy, 440 + dy
        half = 150 * sq
        if sq != 1.0:
            top += int((1 / sq - 1) * 70 * -1) if sq < 1 else int((sq - 1) * 90)
        sh = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse(P(cx - half * 0.9, bot - 8, cx + half * 0.9, bot + 30), fill=(0, 0, 0, 110))
        sh = sh.filter(ImageFilter.GaussianBlur(10 * S))
        self.img.alpha_composite(sh)
        r = 118
        self.d.rounded_rectangle(P(cx - half, top, cx + half, bot), radius=r * S, fill=CORAL_D)
        self.d.rounded_rectangle(P(cx - half, top, cx + half, bot - 16), radius=r * S, fill=CORAL)
        hl = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        ImageDraw.Draw(hl).ellipse(P(cx - half + 34, top + 22, cx - half + 150, top + 92), fill=CORAL_L + (150,))
        hl = hl.filter(ImageFilter.GaussianBlur(14 * S))
        self.img.alpha_composite(hl)
        self.top, self.bot, self.dy = top, bot, dy

    # --- лицо ---
    def eye_pos(self):
        y = 282 + self.dy
        return (200, y), (312, y)

    def eyes(self, look=(0, 0), pupil=22, lid=0.0, size=1.0):
        for (x, y) in self.eye_pos():
            rx, ry = 40 * size, 48 * size
            self.d.ellipse(P(x - rx, y - ry, x + rx, y + ry), fill=WHITE)
            px, py = x + look[0], y + look[1]
            self.d.ellipse(P(px - pupil, py - pupil, px + pupil, py + pupil), fill=INK)
            self.d.ellipse(P(px - pupil * 0.2 + 7, py - pupil * 0.75, px + pupil * 0.35 + 7, py - pupil * 0.1), fill=WHITE)
            if lid > 0:
                a = math.degrees(math.asin(1 - 2 * lid))
                box = P(x - rx - 1, y - ry - 1, x + rx + 1, y + ry + 1)
                self.d.chord(box, 180 + a, 360 - a, fill=CORAL)
                ly = y - ry + 2 * ry * lid
                hw = rx * math.sqrt(max(0.0, 1 - ((ly - y) / ry) ** 2))
                self.d.line(P(x - hw, ly, x + hw, ly), fill=CORAL_D, width=6 * S)

    def happy_eyes(self):
        for (x, y) in self.eye_pos():
            self.d.arc(P(x - 34, y - 18, x + 34, y + 42), 200, 340, fill=INK, width=12 * S)

    def closed_eyes(self):
        for (x, y) in self.eye_pos():
            self.d.arc(P(x - 32, y - 30, x + 32, y + 18), 20, 160, fill=INK, width=11 * S)

    def x_eyes(self):
        for (x, y) in self.eye_pos():
            k = 24
            self.d.line(P(x - k, y - k, x + k, y + k), fill=INK, width=13 * S)
            self.d.line(P(x - k, y + k, x + k, y - k), fill=INK, width=13 * S)

    def squint_eyes(self):
        (lx, y), (rx, _) = self.eye_pos()
        self.d.line(P(lx - 26, y - 20, lx + 22, y, lx - 26, y + 20), fill=INK, width=12 * S, joint="curve")
        self.d.line(P(rx + 26, y - 20, rx - 22, y, rx + 26, y + 20), fill=INK, width=12 * S, joint="curve")

    def blush(self):
        for (x, y) in self.eye_pos():
            b = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
            ImageDraw.Draw(b).ellipse(P(x - 34 + (x - 256) * 0.35, y + 44, x + 34 + (x - 256) * 0.35, y + 70), fill=BLUSH + (150,))
            b = b.filter(ImageFilter.GaussianBlur(6 * S))
            self.img.alpha_composite(b)

    def mouth(self, kind="smile", dx=0):
        cx, y = 256 + dx, 360 + self.dy
        d = self.d
        if kind == "smile":
            d.arc(P(cx - 30, y - 30, cx + 30, y + 14), 20, 160, fill=INK, width=10 * S)
        elif kind == "grin":
            d.chord(P(cx - 40, y - 34, cx + 40, y + 28), 0, 180, fill=INK)
            d.chord(P(cx - 24, y + 2, cx + 24, y + 26), 0, 180, fill=(232, 98, 98))
        elif kind == "flat":
            d.line(P(cx - 22, y, cx + 22, y), fill=INK, width=10 * S)
        elif kind == "o":
            d.ellipse(P(cx - 14, y - 12, cx + 14, y + 16), fill=INK)
        elif kind == "small_o":
            d.ellipse(P(cx - 9, y - 6, cx + 9, y + 10), fill=INK)
        elif kind == "wavy":
            pts = [(cx - 36 + i * 6, y + 6 * math.sin(i * 1.2)) for i in range(13)]
            d.line([(a * S, b * S) for a, b in pts], fill=INK, width=9 * S, joint="curve")
        elif kind == "smirk":
            d.arc(P(cx - 10, y - 26, cx + 40, y + 10), 30, 140, fill=INK, width=10 * S)

    def hand(self, x, y, r=30):
        self.d.ellipse(P(x - r, y - r, x + r, y + r), fill=CORAL_D)
        self.d.ellipse(P(x - r + 4, y - r + 2, x + r - 4, y + r - 6), fill=CORAL)

    # --- общие штуки ---
    def text(self, xy, s, f, fill, anchor="mm", stroke=0, stroke_fill=None):
        self.d.text(P(*xy), s, font=f, fill=fill, anchor=anchor,
                    stroke_width=stroke * S, stroke_fill=stroke_fill)

    def bubble(self, box, fill=WHITE, tail=None):
        self.d.rounded_rectangle(P(*box), radius=28 * S, fill=fill)
        if tail:
            self.d.polygon([(a * S, b * S) for a, b in tail], fill=fill)

    def badge(self, cx, cy, r, fill, draw_fn):
        self.d.ellipse(P(cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6), fill=(30, 26, 24))
        self.d.ellipse(P(cx - r, cy - r, cx + r, cy + r), fill=fill)
        draw_fn(cx, cy, r)

    def sparkle(self, x, y, r, c=(255, 226, 140)):
        self.d.polygon([(x * S, (y - r) * S), ((x + r * 0.28) * S, (y - r * 0.28) * S), ((x + r) * S, y * S),
                        ((x + r * 0.28) * S, (y + r * 0.28) * S), (x * S, (y + r) * S), ((x - r * 0.28) * S, (y + r * 0.28) * S),
                        ((x - r) * S, y * S), ((x - r * 0.28) * S, (y - r * 0.28) * S)], fill=c)

    def save(self, name, size=W):
        out = self.img.resize((size, size), Image.LANCZOS).convert("RGB")
        out.save(os.path.join(OUT, name + ".png"), optimize=True)
        return out


# ---------------- эмоции ----------------

def a_thinking():
    p = Pic(glow=(150, 130, 230))
    p.body()
    p.eyes(look=(12, -18))
    p.mouth("small_o", dx=10)
    p.hand(330, 392, 26)
    for (x, y, r) in [(404, 170, 12), (432, 128, 18)]:
        p.d.ellipse(P(x - r, y - r, x + r, y + r), fill=WHITE)
    p.d.ellipse(P(368, 30, 496, 112), fill=WHITE)
    for i in range(3):
        x = 404 + i * 28
        p.d.ellipse(P(x - 9, 62, x + 9, 80), fill=(150, 130, 230))
    return p


def a_coding():
    p = Pic(glow=(90, 200, 140))
    p.body()
    p.eyes(look=(0, 10), lid=0.35)
    # очки
    for (x, y) in p.eye_pos():
        p.d.rounded_rectangle(P(x - 50, y - 44, x + 50, y + 44), radius=22 * S, outline=INK, width=10 * S)
    (lx, y), (rx, _) = p.eye_pos()
    p.d.line(P(lx + 50, y - 6, rx - 50, y - 6), fill=INK, width=10 * S)
    p.mouth("flat")
    p.bubble((300, 40, 488, 140), fill=(24, 34, 30))
    p.text((394, 90), "</>", font("consolab.ttf", 64), (110, 230, 160))
    return p


def a_writing():
    p = Pic(glow=(240, 200, 120))
    p.body()
    p.eyes(look=(-6, 14))
    p.mouth("smile")
    # листок
    p.d.rounded_rectangle(P(318, 30, 470, 196), radius=14 * S, fill=WHITE)
    for i in range(5):
        y = 66 + i * 24
        p.d.line(P(340, y, 448 - (i % 2) * 30, y), fill=(190, 180, 170), width=7 * S)
    # карандаш
    p.d.line(P(470, 120, 380, 210), fill=(250, 200, 70), width=22 * S)
    p.d.polygon([(374 * S, 216 * S), (368 * S, 236 * S), (388 * S, 228 * S)], fill=INK)
    return p


def a_reading():
    p = Pic(glow=(110, 160, 240))
    p.body(dy=-14)
    p.eyes(look=(0, 18))
    # книга
    cy = 408
    p.d.polygon([(256 * S, (cy - 30) * S), (120 * S, (cy - 52) * S), (120 * S, (cy + 40) * S), (256 * S, (cy + 60) * S)], fill=(70, 110, 200))
    p.d.polygon([(256 * S, (cy - 30) * S), (392 * S, (cy - 52) * S), (392 * S, (cy + 40) * S), (256 * S, (cy + 60) * S)], fill=(70, 110, 200))
    p.d.polygon([(256 * S, (cy - 36) * S), (132 * S, (cy - 56) * S), (132 * S, (cy + 28) * S), (256 * S, (cy + 48) * S)], fill=WHITE)
    p.d.polygon([(256 * S, (cy - 36) * S), (380 * S, (cy - 56) * S), (380 * S, (cy + 28) * S), (256 * S, (cy + 48) * S)], fill=(238, 232, 224))
    for i in range(3):
        o = i * 20
        p.d.line(P(150, cy - 34 + o, 238, cy - 20 + o), fill=(180, 170, 160), width=5 * S)
        p.d.line(P(274, cy - 20 + o, 362, cy - 34 + o), fill=(180, 170, 160), width=5 * S)
    return p


def a_searching():
    p = Pic(glow=(240, 190, 90))
    p.body()
    p.eyes(look=(6, 0))
    p.mouth("smirk")
    (x, y) = p.eye_pos()[1]
    # линза
    lens = Image.new("RGBA", p.img.size, (0, 0, 0, 0))
    ImageDraw.Draw(lens).ellipse(P(x - 66, y - 66, x + 66, y + 66), fill=(200, 230, 255, 70))
    p.img.alpha_composite(lens)
    p.d.ellipse(P(x - 26, y - 26, x + 26, y + 26), fill=INK)
    p.d.ellipse(P(x - 2, y - 20, x + 14, y - 4), fill=WHITE)
    p.d.line(P(x + 50, y + 50, x + 118, y + 118), fill=(90, 70, 60), width=26 * S)
    p.d.ellipse(P(x - 70, y - 70, x + 70, y + 70), outline=(60, 50, 46), width=16 * S)
    return p


def a_terminal():
    p = Pic(glow=(80, 210, 120))
    p.body(dy=14)
    p.eyes(look=(0, -16))
    p.mouth("smile")
    p.d.rounded_rectangle(P(140, 24, 372, 150), radius=18 * S, fill=(18, 20, 22), outline=(70, 80, 76), width=4 * S)
    for i, c in enumerate([(240, 96, 90), (240, 190, 80), (100, 200, 110)]):
        p.d.ellipse(P(160 + i * 22, 38, 174 + i * 22, 52), fill=c)
    p.text((166, 104), ">_", font("consolab.ttf", 58), (110, 235, 140), anchor="lm")
    return p


def a_web():
    p = Pic(glow=(90, 170, 240))
    p.body()
    p.eyes(look=(14, -14))
    p.mouth("o")
    cx, cy, r = 410, 102, 70
    p.d.ellipse(P(cx - r, cy - r, cx + r, cy + r), fill=(70, 150, 230))
    p.d.ellipse(P(cx - r, cy - r, cx + r, cy + r), outline=(220, 240, 255), width=7 * S)
    p.d.ellipse(P(cx - 30, cy - r, cx + 30, cy + r), outline=(220, 240, 255), width=6 * S)
    p.d.line(P(cx, cy - r, cx, cy + r), fill=(220, 240, 255), width=6 * S)
    p.d.line(P(cx - r, cy, cx + r, cy), fill=(220, 240, 255), width=6 * S)
    p.d.arc(P(cx - r + 8, cy - 60, cx + r - 8, cy - 10), 20, 160, fill=(220, 240, 255), width=5 * S)
    p.d.arc(P(cx - r + 8, cy + 10, cx + r - 8, cy + 60), 200, 340, fill=(220, 240, 255), width=5 * S)
    return p


def mini(p, x, y, s, look=(0, 0)):
    p.d.rounded_rectangle(P(x - 40 * s, y - 34 * s, x + 40 * s, y + 38 * s), radius=int(32 * s) * S, fill=CORAL_D)
    p.d.rounded_rectangle(P(x - 40 * s, y - 34 * s, x + 40 * s, y + 32 * s), radius=int(32 * s) * S, fill=CORAL)
    for ex in (-14, 14):
        e = (x + ex * s, y - 2 * s)
        p.d.ellipse(P(e[0] - 9 * s, e[1] - 11 * s, e[0] + 9 * s, e[1] + 11 * s), fill=WHITE)
        p.d.ellipse(P(e[0] - 5 * s + look[0], e[1] - 5 * s + look[1], e[0] + 5 * s + look[0], e[1] + 5 * s + look[1]), fill=INK)


def a_agents():
    p = Pic(glow=(240, 150, 100))
    p.body()
    p.eyes()
    p.mouth("grin")
    # корона
    p.d.polygon([(206 * S, 176 * S), (214 * S, 112 * S), (240 * S, 146 * S), (256 * S, 100 * S), (272 * S, 146 * S),
                 (298 * S, 112 * S), (306 * S, 176 * S)], fill=(250, 200, 70))
    for x, y in [(214, 112), (256, 100), (298, 112)]:
        p.d.ellipse(P(x - 8, y - 8, x + 8, y + 8), fill=(255, 230, 140))
    mini(p, 70, 120, 0.8, look=(4, 3))
    mini(p, 450, 120, 0.8, look=(-4, 3))
    mini(p, 452, 452, 0.62, look=(-3, -3))
    return p


def a_waiting():
    p = Pic(glow=(250, 190, 70))
    p.body()
    p.eyes(pupil=24, size=1.06)
    p.mouth("o")
    p.hand(118, 150, 34)
    p.d.line(P(118, 182, 136, 230), fill=CORAL, width=30 * S)
    p.bubble((330, 34, 470, 168), fill=(250, 200, 70), tail=[(350, 160), (334, 196), (384, 166)])
    p.text((400, 104), "?", font("segoeuib.ttf", 96), (40, 30, 20))
    return p


def a_question():
    p = Pic(glow=(110, 200, 230))
    p.body()
    p.eyes(look=(-8, -4))
    p.mouth("smile")
    p.bubble((314, 30, 482, 150), fill=WHITE, tail=[(340, 144), (320, 186), (376, 148)])
    p.text((398, 90), "?!", font("segoeuib.ttf", 76), (70, 150, 220))
    return p


def a_done():
    p = Pic(glow=(110, 220, 140))
    p.body()
    p.happy_eyes()
    p.blush()
    p.mouth("grin")

    def check(cx, cy, r):
        p.d.line(P(cx - r * 0.45, cy + 2, cx - r * 0.1, cy + r * 0.38, cx + r * 0.5, cy - r * 0.35), fill=WHITE, width=16 * S, joint="curve")
    p.badge(410, 108, 62, (70, 190, 110), check)
    p.sparkle(96, 110, 30)
    p.sparkle(150, 60, 16)
    p.sparkle(470, 230, 18)
    return p


def a_idle():
    p = Pic(glow=(200, 150, 120))
    p.body()
    p.eyes(look=(-4, 4))
    p.mouth("smile")
    p.blush()
    p.bubble((322, 52, 470, 132), fill=WHITE, tail=[(344, 126), (330, 162), (378, 130)])
    for i in range(3):
        x = 360 + i * 36
        p.d.ellipse(P(x - 10, 82, x + 10, 102), fill=(200, 150, 120))
    return p


def a_sleeping():
    p = Pic(glow=(110, 110, 200), bg=(22, 22, 32))
    p.body(dy=10)
    p.closed_eyes()
    p.mouth("small_o")
    p.blush()
    # колпак
    p.d.polygon([(170 * S, 196 * S), (300 * S, 150 * S), (380 * S, 90 * S), (330 * S, 196 * S)], fill=(80, 90, 190))
    p.d.ellipse(P(366, 70, 402, 106), fill=WHITE)
    p.d.rounded_rectangle(P(160, 182, 340, 208), radius=12 * S, fill=WHITE)
    for (x, y, s) in [(420, 200, 44), (452, 140, 58), (420, 70, 74)]:
        p.text((x, y), "Z", font("segoeuib.ttf", s), (190, 190, 255))
    return p


def a_error():
    p = Pic(glow=(240, 80, 80))
    p.body()
    p.x_eyes()
    p.mouth("wavy")
    # капля пота
    p.d.polygon([(130 * S, 196 * S), (116 * S, 232 * S), (144 * S, 232 * S)], fill=(140, 200, 250))
    p.d.ellipse(P(114, 214, 146, 246), fill=(140, 200, 250))

    def bang(cx, cy, r):
        p.text((cx, cy + 4), "!", font("segoeuib.ttf", 92), WHITE)
    p.badge(408, 106, 64, (225, 70, 70), bang)
    return p


def a_planning():
    p = Pic(glow=(170, 140, 240))
    p.body(dy=-10)
    p.eyes(look=(0, 16))
    # планшет
    p.d.rounded_rectangle(P(150, 330, 362, 500), radius=16 * S, fill=(150, 100, 60))
    p.d.rounded_rectangle(P(164, 346, 348, 494), radius=10 * S, fill=WHITE)
    p.d.rounded_rectangle(P(220, 320, 292, 352), radius=8 * S, fill=(120, 120, 130))
    for i in range(3):
        y = 384 + i * 36
        p.d.rounded_rectangle(P(180, y - 12, 204, y + 12), radius=5 * S, outline=(120, 110, 100), width=4 * S)
        if i < 2:
            p.d.line(P(184, y, 191, y + 7, 202, y - 8), fill=(60, 170, 90), width=6 * S, joint="curve")
        p.d.line(P(216, y, 330 - i * 20, y), fill=(190, 180, 170), width=8 * S)
    return p


def a_compact():
    p = Pic(glow=(120, 200, 220), squash=1.22)
    p.body(dy=40)
    p.squint_eyes()
    p.mouth("flat")
    for side in (-1, 1):
        x = 256 + side * 228
        p.d.polygon([((x) * S, 330 * S), ((x - side * 40) * S, 300 * S), ((x - side * 40) * S, 360 * S)], fill=(120, 200, 220))
        p.d.line(P(x + side * 10, 330, x + side * 34, 330), fill=(120, 200, 220), width=12 * S)
    p.text((256, 96), "{ }", font("consolab.ttf", 92), (120, 200, 220))
    return p


def a_build():
    p = Pic(glow=(250, 180, 60))
    p.body()
    p.eyes(look=(0, -4), lid=0.2)
    p.mouth("flat")
    # каска
    p.d.chord(P(140, 108, 372, 300), 180, 360, fill=(250, 196, 50))
    p.d.rounded_rectangle(P(120, 196, 392, 218), radius=10 * S, fill=(230, 170, 30))
    p.d.rounded_rectangle(P(244, 112, 268, 200), radius=8 * S, fill=(230, 170, 30))
    # гаечный ключ
    p.d.line(P(380, 470, 470, 380), fill=(170, 180, 190), width=24 * S)
    p.d.ellipse(P(440, 336, 500, 396), fill=(170, 180, 190))
    p.d.ellipse(P(460, 340, 486, 366), fill=(30, 26, 24))
    return p


def a_test():
    p = Pic(glow=(140, 230, 120))
    p.body()
    p.eyes(look=(14, -10), pupil=20)
    p.mouth("o", dx=6)
    # колба
    p.d.rounded_rectangle(P(388, 24, 438, 60), radius=6 * S, fill=(200, 220, 230))
    p.d.polygon([(396 * S, 56 * S), (430 * S, 56 * S), (480 * S, 180 * S), (346 * S, 180 * S)], fill=(200, 220, 230))
    p.d.polygon([(372 * S, 120 * S), (454 * S, 120 * S), (480 * S, 180 * S), (346 * S, 180 * S)], fill=(110, 220, 110))
    for (x, y, r) in [(400, 140, 8), (424, 156, 6), (414, 96, 7), (430, 70, 5)]:
        p.d.ellipse(P(x - r, y - r, x + r, y + r), fill=(220, 255, 220))
    return p


def a_git():
    p = Pic(glow=(240, 120, 70))
    p.body()
    p.eyes(look=(10, -10))
    p.mouth("smirk")
    c = (250, 150, 90)
    p.d.line(P(390, 186, 390, 44), fill=c, width=14 * S)
    p.d.line(P(460, 60, 460, 96, 390, 150), fill=c, width=14 * S, joint="curve")
    for (x, y) in [(390, 186), (390, 44), (460, 56)]:
        p.d.ellipse(P(x - 20, y - 20, x + 20, y + 20), fill=(30, 26, 24), outline=c, width=10 * S)
    return p


def a_install():
    p = Pic(glow=(200, 150, 90))
    p.body()
    p.eyes(look=(10, -12))
    p.mouth("smile")
    # коробка
    p.d.polygon([(360 * S, 80 * S), (430 * S, 50 * S), (500 * S, 80 * S), (430 * S, 110 * S)], fill=(220, 170, 110))
    p.d.polygon([(360 * S, 80 * S), (430 * S, 110 * S), (430 * S, 196 * S), (360 * S, 166 * S)], fill=(190, 140, 80))
    p.d.polygon([(500 * S, 80 * S), (430 * S, 110 * S), (430 * S, 196 * S), (500 * S, 166 * S)], fill=(160, 110, 60))
    p.d.line(P(395, 65, 465, 95), fill=(240, 220, 180), width=8 * S)
    return p


def a_server():
    p = Pic(glow=(120, 160, 250))
    p.body()
    p.eyes(look=(12, -12))
    p.mouth("smile")
    # облако
    for (x, y, r) in [(380, 100, 44), (430, 80, 54), (476, 108, 36), (420, 120, 40)]:
        p.d.ellipse(P(x - r, y - r, x + r, y + r), fill=(220, 230, 255))
    p.d.rounded_rectangle(P(340, 104, 506, 150), radius=22 * S, fill=(220, 230, 255))
    p.d.line(P(400, 160, 400, 210), fill=(220, 230, 255), width=8 * S)
    p.d.line(P(440, 160, 440, 196), fill=(220, 230, 255), width=8 * S)
    return p


def a_tools():
    p = Pic(glow=(170, 180, 200))
    p.body()
    p.eyes(look=(-10, -10))
    p.mouth("smile")
    # шестерёнка
    cx, cy = 412, 104
    teeth = 8
    pts = []
    for i in range(teeth * 2):
        a = math.pi * 2 * i / (teeth * 2)
        r = 70 if i % 2 == 0 else 54
        for da in (-0.13, 0.13):
            pts.append(((cx + r * math.cos(a + da)) * S, (cy + r * math.sin(a + da)) * S))
    p.d.polygon(pts, fill=(170, 180, 200))
    p.d.ellipse(P(cx - 22, cy - 22, cx + 22, cy + 22), fill=(30, 26, 24))
    return p


def a_fire():
    p = Pic(glow=(250, 110, 50))
    # пламя сзади
    fl = Image.new("RGBA", p.img.size, (0, 0, 0, 0))
    fd = ImageDraw.Draw(fl)
    for (x, h, c) in [(150, 140, (250, 120, 40)), (256, 190, (250, 120, 40)), (362, 140, (250, 120, 40)),
                      (196, 110, (255, 190, 60)), (316, 110, (255, 190, 60))]:
        fd.polygon([((x - 60) * S, 260 * S), (x * S, (260 - h) * S), ((x + 60) * S, 260 * S)], fill=c + (255,))
        fd.ellipse(P(x - 60, 210, x + 60, 310), fill=c + (255,))
    p.img.alpha_composite(fl.filter(ImageFilter.GaussianBlur(3 * S)))
    p.d = ImageDraw.Draw(p.img)
    p.body()
    p.eyes(look=(0, 0), lid=0.3)
    # очки-капли
    for (x, y) in p.eye_pos():
        p.d.chord(P(x - 54, y - 40, x + 54, y + 52), 0, 180, fill=(20, 20, 24))
        p.d.rectangle(P(x - 54, y - 26, x + 54, y + 6), fill=(20, 20, 24))
        p.d.line(P(x - 34, y - 10, x - 10, y - 10), fill=(90, 90, 110), width=6 * S)
    (lx, y), (rx, _) = p.eye_pos()
    p.d.line(P(lx + 50, y - 20, rx - 50, y - 20), fill=(20, 20, 24), width=10 * S)
    p.mouth("smirk")
    return p


def a_night():
    p = Pic(glow=(90, 90, 170), bg=(18, 18, 30))
    p.body()
    p.eyes(look=(0, 6), lid=0.5)
    p.mouth("flat")
    # луна
    p.d.ellipse(P(360, 30, 480, 150), fill=(250, 230, 160))
    p.d.ellipse(P(390, 14, 500, 124), fill=(18, 18, 30))
    for (x, y, r) in [(330, 50, 6), (470, 190, 5), (90, 80, 7), (140, 40, 4)]:
        p.sparkle(x, y, r * 2, (230, 230, 255))
    # кружка
    p.d.rounded_rectangle(P(60, 370, 150, 470), radius=14 * S, fill=WHITE)
    p.d.arc(P(130, 390, 180, 450), 270, 90, fill=WHITE, width=12 * S)
    p.d.rectangle(P(70, 380, 140, 396), fill=(110, 70, 40))
    for i in range(2):
        x = 88 + i * 30
        p.d.arc(P(x - 10, 320, x + 10, 360), 90, 270, fill=(200, 200, 220), width=5 * S)
    return p


def a_hello():
    p = Pic(glow=(240, 160, 110))
    p.body()
    p.eyes(look=(-6, 0))
    p.blush()
    p.mouth("grin")
    p.d.line(P(420, 300, 450, 220), fill=CORAL, width=30 * S)
    p.hand(452, 196, 36)
    for i, a in enumerate((-50, -20, 10)):
        r = math.radians(a)
        x1, y1 = 452 + 56 * math.sin(r), 196 - 56 * math.cos(r)
        x2, y2 = 452 + 80 * math.sin(r), 196 - 80 * math.cos(r)
        p.d.line(P(x1, y1, x2, y2), fill=(255, 226, 140), width=8 * S)
    p.sparkle(90, 120, 28)
    return p


AVATARS = {
    "thinking": a_thinking, "coding": a_coding, "writing": a_writing, "reading": a_reading,
    "searching": a_searching, "terminal": a_terminal, "web": a_web, "agents": a_agents,
    "waiting": a_waiting, "question": a_question, "done": a_done, "idle": a_idle,
    "sleeping": a_sleeping, "error": a_error, "planning": a_planning, "compact": a_compact,
    "build": a_build, "test": a_test, "git": a_git, "install": a_install, "server": a_server,
    "tools": a_tools, "fire": a_fire, "night": a_night, "hello": a_hello,
}


# ---------------- значки статуса ----------------

def status_icon(name, color, draw):
    n = 128 * S
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((0, 0, n, n), fill=color)
    draw(d, n)
    img.resize((128, 128), Image.LANCZOS).save(os.path.join(OUT, "st_" + name + ".png"), optimize=True)


def make_status():
    def bolt(d, n):
        k = n / 128
        d.polygon([(70 * k, 18 * k), (34 * k, 72 * k), (60 * k, 72 * k), (52 * k, 110 * k), (94 * k, 52 * k), (66 * k, 52 * k)], fill=WHITE)

    def pause_dots(d, n):
        k = n / 128
        for x in (40, 64, 88):
            d.ellipse((x * k - 9 * k, 55 * k, x * k + 9 * k, 73 * k), fill=WHITE)

    def bang(d, n):
        k = n / 128
        d.rounded_rectangle((56 * k, 24 * k, 72 * k, 80 * k), radius=8 * k, fill=WHITE)
        d.ellipse((55 * k, 88 * k, 73 * k, 106 * k), fill=WHITE)

    def check(d, n):
        k = n / 128
        d.line([(34 * k, 66 * k), (56 * k, 88 * k), (96 * k, 42 * k)], fill=WHITE, width=int(16 * k), joint="curve")

    def moon(d, n):
        k = n / 128
        d.ellipse((30 * k, 26 * k, 98 * k, 94 * k), fill=WHITE)
        d.ellipse((50 * k, 14 * k, 112 * k, 76 * k), fill=(110, 110, 190))

    def hand(d, n):
        k = n / 128
        d.text((64 * k, 66 * k), "?", font=ImageFont.truetype(FONTS + "segoeuib.ttf", int(84 * k)), fill=(60, 40, 10), anchor="mm")

    status_icon("work", (88, 200, 120), bolt)
    status_icon("think", (150, 130, 230), pause_dots)
    status_icon("wait", (250, 190, 70), hand)
    status_icon("error", (225, 70, 70), bang)
    status_icon("done", (70, 190, 110), check)
    status_icon("sleep", (110, 110, 190), moon)


def main():
    os.makedirs(OUT, exist_ok=True)
    thumbs = []
    for name, fn in AVATARS.items():
        thumbs.append((name, fn().save(name)))
    make_status()
    cols = 5
    rows = math.ceil(len(thumbs) / cols)
    t = 200
    sheet = Image.new("RGB", (cols * t, rows * (t + 26)), (14, 14, 16))
    sd = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(FONTS + "segoeui.ttf", 16)
    for i, (name, im) in enumerate(thumbs):
        x, y = (i % cols) * t, (i // cols) * (t + 26)
        sheet.paste(im.resize((t - 12, t - 12), Image.LANCZOS), (x + 6, y + 6))
        sd.text((x + t // 2, y + t + 8), name, fill=(220, 220, 220), font=f, anchor="mm")
    sheet.save(os.path.join(OUT, "preview.png"))
    print("ok", len(thumbs))


if __name__ == "__main__":
    main()
