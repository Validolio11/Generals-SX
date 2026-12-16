# Contra SX: pictures of the lobby in the look of the launcher: what is in a slot, who is ready, the hidden random map,
# and the emblem of the main menu. One colour per meaning, no shine, no shadows.
#   python Contra_S\Tools\build_slot_icons.py
import os
import struct
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
TEXTURES = os.path.join(MOD, 'Gameplay', 'Art', 'Textures')
INI_DIR = os.path.join(MOD, 'Gameplay', 'Data', 'INI', 'MappedImages', 'HandCreated')

RAIL, FIELD, LINE, STRONG = (26, 30, 31), (47, 54, 55), (54, 62, 63), (97, 108, 108)
INK, MUTED, DIM, ACCENT = (233, 235, 230), (165, 173, 168), (110, 119, 115), (163, 184, 122)
WARNING, BAD = (216, 171, 88), (224, 128, 104)
K = 8           # drawn 8 times larger, 64 units wide


def glyph(draw_it, colour):
    mask = Image.new('L', (64 * K, 64 * K), 0)
    draw_it(Pen(mask))
    mask = mask.resize((64, 64), Image.LANCZOS)
    img = Image.new('RGBA', (64, 64), colour + (0,))
    img.putalpha(mask)
    return img


class Pen:
    def __init__(self, mask):
        self.d = ImageDraw.Draw(mask)

    def box(self, x0, y0, x1, y1, on=255):
        self.d.rectangle([x0 * K, y0 * K, x1 * K - 1, y1 * K - 1], fill=on)

    def ring(self, x0, y0, x1, y1, w, on=255):
        self.box(x0, y0, x1, y1, on)
        self.box(x0 + w, y0 + w, x1 - w, y1 - w, 0)

    def disc(self, cx, cy, r, on=255):
        self.d.ellipse([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], fill=on)

    def line(self, points, w):
        self.d.line([(x * K, y * K) for x, y in points], fill=255, width=w * K, joint='curve')


def free(p):            # an open place: a plus
    p.box(29, 16, 35, 48)
    p.box(16, 29, 48, 35)


def closed(p):          # a closed place: a cross bar
    p.box(16, 29, 48, 35)


def bot(level):
    def f(p):
        # head with two eyes; the bars under it are the level
        p.box(14, 12, 50, 38)
        p.box(22, 21, 28, 29, 0)
        p.box(36, 21, 42, 29, 0)
        p.box(29, 6, 35, 12)
        for i in range(3):
            x = 14 + 13 * i
            p.ring(x, 44, x + 10, 54, 2) if i >= level else p.box(x, 44, x + 10, 54)
    return f


def player(p):
    p.disc(32, 22, 11)
    p.disc(32, 56, 20)
    p.box(0, 53, 64, 64, 0)


def ready(p):
    p.line([(15, 33), (27, 45), (50, 19)], 7)


def waiting(p):
    for x in (18, 32, 46):
        p.box(x - 4, 28, x + 4, 36)


ICONS = [
    ('ContraSXSlotOpen', free, DIM), ('ContraSXSlotClosed', closed, STRONG), ('ContraSXSlotBotEasy', bot(1), MUTED),
    ('ContraSXSlotBotMed', bot(2), WARNING), ('ContraSXSlotBotHard', bot(3), BAD), ('ContraSXSlotPlayer', player, INK),
    ('ContraSXReadyOn', ready, ACCENT), ('ContraSXReadyOff', waiting, DIM),
]


def random_map():
    img = Image.new('RGB', (1024, 1024), RAIL)
    d = ImageDraw.Draw(img)
    for i in range(1, 8):
        d.line([(i * 128, 0), (i * 128, 1024)], fill=LINE, width=4)
        d.line([(0, i * 128), (1024, i * 128)], fill=LINE, width=4)
    font = ImageFont.truetype(r'C:\Windows\Fonts\bahnschrift.ttf', 520)
    box = d.textbbox((0, 0), '?', font=font)
    x, y = (1024 - box[2] - box[0]) // 2, (1024 - box[3] - box[1]) // 2
    d.rectangle([340, 260, 684, 764], fill=RAIL)
    d.text((x, y), '?', fill=MUTED, font=font)
    return img.resize((256, 256), Image.LANCZOS)


def write_tga(name, img):
    """Uncompressed 32-bit TGA, bottom row first: what the game's loader takes."""
    img = img.convert('RGBA')
    w, h = img.size
    r, g, b, a = img.transpose(Image.FLIP_TOP_BOTTOM).split()
    data = struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, w, h, 32, 8) + Image.merge('RGBA', (b, g, r, a)).tobytes()
    with open(os.path.join(TEXTURES, name), 'wb') as f:
        f.write(data)


def write_ini(name, comment, entries):
    out = ['; Contra SX: ' + comment]
    for image, texture, tw, th, x, y, w, h in entries:
        out += ['MappedImage ' + image, '  Texture = ' + texture, '  TextureWidth = %d' % tw, '  TextureHeight = %d' % th,
                '  Coords = Left:%d Top:%d Right:%d Bottom:%d' % (x, y, x + w, y + h), '  Status = NONE', 'End', '']
    with open(os.path.join(INI_DIR, name), 'wb') as f:
        f.write('\r\n'.join(out).encode('ascii'))


def main():
    atlas, entries = Image.new('RGBA', (256, 128), (0, 0, 0, 0)), []
    for i, (name, draw_it, colour) in enumerate(ICONS):
        x, y = 64 * (i % 4), 64 * (i // 4)
        atlas.paste(glyph(draw_it, colour), (x, y))
        entries.append((name, 'ContraSX_SlotIcons.tga', 256, 128, x, y, 64, 64))
    write_tga('ContraSX_SlotIcons.tga', atlas)
    write_tga('ContraSX_RandomMap.tga', random_map())
    entries.append(('ContraSXRandomMapPreview', 'ContraSX_RandomMap.tga', 256, 256, 0, 0, 256, 256))
    write_ini('ContraSX_SlotIcons.ini', 'pictures of the lobby (Contra_S\\Tools\\build_slot_icons.py)', entries)
    emblem = Image.open(os.path.join(MOD, 'Launcher', 'GeneralsSX_256.png')).convert('RGBA').resize((128, 128), Image.LANCZOS)
    write_tga('ContraSX_Emblem.tga', emblem)
    write_ini('ContraSX_Emblem.ini', "the launcher's emblem in the main menu (Contra_S\\Tools\\build_slot_icons.py)",
              [('ContraSXEmblem', 'ContraSX_Emblem.tga', 128, 128, 0, 0, 128, 128)])
    return atlas


if __name__ == '__main__':
    main()
