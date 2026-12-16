# Contra SX: sidebar navigation icons for MainMenu.wnd (white RGBA glyphs, tinted by ContraSXTheme.cpp).
#   python Contra_S\Tools\build_nav_icons.py
import math
import os
import struct
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
TEXTURES = os.path.join(MOD, 'Gameplay', 'Art', 'Textures')
INI_DIR = os.path.join(MOD, 'Gameplay', 'Data', 'INI', 'MappedImages', 'HandCreated')

K = 8  # 8x supersampling: 64 -> 512 -> LANCZOS 64


class Pen:
    def __init__(self, mask):
        self.d = ImageDraw.Draw(mask)

    def box(self, x0, y0, x1, y1, on=255):
        self.d.rectangle([x0 * K, y0 * K, x1 * K - 1, y1 * K - 1], fill=on)

    def rbox(self, x0, y0, x1, y1, r, on=255):
        self.d.rounded_rectangle([x0 * K, y0 * K, x1 * K - 1, y1 * K - 1], radius=r * K, fill=on)

    def disc(self, cx, cy, r, on=255):
        self.d.ellipse([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], fill=on)

    def ring(self, cx, cy, r_out, r_in, on=255):
        self.disc(cx, cy, r_out, on)
        self.disc(cx, cy, r_in, 0)

    def poly(self, pts, on=255):
        self.d.polygon([(x * K, y * K) for x, y in pts], fill=on)

    def line(self, pts, w, on=255):
        self.d.line([(x * K, y * K) for x, y in pts], fill=on, width=int(round(w * K)), joint='curve')
        r = w / 2.0
        for x, y in pts:
            self.disc(x, y, r, on)


def icon_single(p):
    p.disc(32, 20, 9.5)
    p.disc(32, 55, 20)
    p.box(0, 52, 64, 64, 0)


def icon_multi(p):
    # Back-right person
    p.disc(43, 22, 7.5)
    p.disc(43, 52, 15.5)
    p.box(0, 50, 64, 64, 0)
    # Cutout halo for front-left person
    p.disc(24, 20, 11.5, 0)
    p.disc(24, 55, 20.5, 0)
    # Front-left person
    p.disc(24, 20, 8.5)
    p.disc(24, 55, 17.5)
    p.box(0, 52, 64, 64, 0)


def icon_load(p):
    # Clean folder silhouette
    p.rbox(10, 15, 29, 25, 3)
    p.rbox(10, 21, 54, 49, 4)
    # Subtle inner top groove
    p.box(15, 26, 49, 29.5, 0)


def icon_options(p):
    # 8-tooth gear cog
    cx, cy = 32, 32
    for i in range(8):
        ang = i * math.pi / 4.0
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = -sa, ca
        r0, r1, hw = 14.0, 23.5, 4.2
        pts = [
            (cx + ca * r0 - px * hw, cy + sa * r0 - py * hw),
            (cx + ca * r1 - px * (hw * 0.8), cy + sa * r1 - py * (hw * 0.8)),
            (cx + ca * r1 + px * (hw * 0.8), cy + sa * r1 + py * (hw * 0.8)),
            (cx + ca * r0 + px * hw, cy + sa * r0 + py * hw),
        ]
        p.poly(pts)
    p.ring(cx, cy, 17.5, 8.2)


def icon_map(p):
    # 3-panel folded map
    p.poly([(10, 17), (23, 13), (23, 47), (10, 51)])
    p.poly([(26, 13), (38, 17), (38, 51), (26, 47)])
    p.poly([(41, 17), (54, 13), (54, 47), (41, 51)])


def icon_credits(p):
    # 5-point star
    cx, cy = 32, 33
    pts = []
    for i in range(10):
        ang = -math.pi / 2.0 + i * math.pi / 5.0
        r = 23.5 if i % 2 == 0 else 10.2
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    p.poly(pts)


def icon_exit(p):
    # Door frame on left + arrow pointing right
    p.rbox(11, 12, 34, 52, 3)
    p.box(17, 18, 36, 46, 0)
    p.line([(26, 32), (51, 32)], 5.5)
    p.line([(41, 21), (52, 32), (41, 43)], 5.5)


def icon_back(p):
    # Clean left arrow
    p.line([(50, 32), (16, 32)], 6)
    p.line([(28, 19), (15, 32), (28, 45)], 6)


def icon_skirmish(p):
    # Military crosshair / reticle
    p.ring(32, 32, 18, 12.5)
    p.disc(32, 32, 4.5)
    p.rbox(29.5, 8, 34.5, 20, 2)
    p.rbox(29.5, 44, 34.5, 56, 2)
    p.rbox(8, 29.5, 20, 34.5, 2)
    p.rbox(44, 29.5, 56, 34.5, 2)


def icon_challenge(p):
    # Trophy cup
    p.rbox(19, 12, 45, 34, 6)
    p.box(19, 12, 45, 20)
    # Handles
    p.ring(19, 22, 9.5, 5)
    p.ring(45, 22, 9.5, 5)
    p.rbox(19, 12, 45, 34, 6)
    p.box(19, 12, 45, 20)
    # Stem & base
    p.box(29, 33, 35, 46)
    p.rbox(20, 45, 44, 52, 2.5)


def icon_lan(p):
    # LAN topology: 1 top node connected to 2 bottom nodes
    p.rbox(23, 10, 41, 24, 2.5)
    p.box(27, 14, 37, 20, 0)
    p.rbox(10, 40, 28, 54, 2.5)
    p.box(14, 44, 24, 50, 0)
    p.rbox(36, 40, 54, 54, 2.5)
    p.box(40, 44, 50, 50, 0)
    # Bus lines
    p.box(30, 24, 34, 33)
    p.box(17, 30, 47, 34)
    p.box(17, 30, 21, 40)
    p.box(43, 30, 47, 40)


def icon_online(p):
    # Globe with meridian and equator
    cx, cy = 32, 32
    p.ring(cx, cy, 22, 17)
    # Vertical meridian oval
    p.d.ellipse([(cx - 11) * K, (cy - 20) * K, (cx + 11) * K, (cy + 20) * K], outline=255, width=int(4.5 * K))
    # Equator & center vertical
    p.box(12, 30, 52, 34)
    p.box(30, 12, 34, 52)
    # Trim outside outer circle
    mask = Image.new('L', (64 * K, 64 * K), 0)
    ImageDraw.Draw(mask).ellipse([(cx - 22) * K, (cy - 22) * K, (cx + 22) * K, (cy + 22) * K], fill=255)


def icon_replay(p):
    # Circle with play triangle
    p.ring(32, 32, 22, 17)
    p.poly([(26, 21), (45, 32), (26, 43)])


def chevrons(count):
    def f(p):
        step = 13
        top = 32 - (count - 1) * step / 2.0
        for i in range(count):
            y = top + i * step
            p.line([(16, y + 6), (32, y - 6), (48, y + 6)], 5.5)
    return f


ICONS = [
    ('ContraSXNavSingle', icon_single),
    ('ContraSXNavMulti', icon_multi),
    ('ContraSXNavLoad', icon_load),
    ('ContraSXNavOptions', icon_options),
    ('ContraSXNavMap', icon_map),
    ('ContraSXNavCredits', icon_credits),
    ('ContraSXNavExit', icon_exit),
    ('ContraSXNavBack', icon_back),
    ('ContraSXNavSkirmish', icon_skirmish),
    ('ContraSXNavChallenge', icon_challenge),
    ('ContraSXNavLan', icon_lan),
    ('ContraSXNavOnline', icon_online),
    ('ContraSXNavReplay', icon_replay),
    ('ContraSXNavEasy', chevrons(1)),
    ('ContraSXNavMedium', chevrons(2)),
    ('ContraSXNavHard', chevrons(3)),
]


def render_glyph(fn):
    mask = Image.new('L', (64 * K, 64 * K), 0)
    fn(Pen(mask))
    mask = mask.resize((64, 64), Image.LANCZOS)
    img = Image.new('RGBA', (64, 64), (255, 255, 255, 0))
    img.putalpha(mask)
    return img


def write_tga(path, img):
    img = img.convert('RGBA')
    w, h = img.size
    r, g, b, a = img.transpose(Image.FLIP_TOP_BOTTOM).split()
    data = struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, w, h, 32, 8) + Image.merge('RGBA', (b, g, r, a)).tobytes()
    with open(path, 'wb') as f:
        f.write(data)


def main():
    os.makedirs(TEXTURES, exist_ok=True)
    os.makedirs(INI_DIR, exist_ok=True)
    sheet = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    lines = ['; Contra SX: main menu sidebar icons (Contra_S\\Tools\\build_nav_icons.py)']
    for idx, (name, fn) in enumerate(ICONS):
        x, y = (idx % 4) * 64, (idx // 4) * 64
        sheet.paste(render_glyph(fn), (x, y))
        lines += [
            'MappedImage ' + name,
            '  Texture = ContraSX_NavIcons.tga',
            '  TextureWidth = 256',
            '  TextureHeight = 256',
            '  Coords = Left:%d Top:%d Right:%d Bottom:%d' % (x, y, x + 64, y + 64),
            '  Status = NONE',
            'End',
            '',
        ]
    tga_path = os.path.join(TEXTURES, 'ContraSX_NavIcons.tga')
    ini_path = os.path.join(INI_DIR, 'ContraSX_NavIcons.ini')
    write_tga(tga_path, sheet)
    with open(ini_path, 'wb') as f:
        f.write('\r\n'.join(lines).encode('ascii'))
    print('wrote %s (%d icons) and %s' % (tga_path, len(ICONS), ini_path))


if __name__ == '__main__':
    main()
