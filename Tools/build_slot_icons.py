# Contra SX: generate lobby slot icons (Open, Closed, Easy/Med/Hard Bot) as a 256x128 RGBA TGA atlas
# and its MappedImages INI definition.
#   python Contra_S\Tools\build_slot_icons.py
import math
import os
import struct
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
GAMEPLAY = os.path.join(os.path.dirname(HERE), 'Gameplay')
TGA_OUT = os.path.join(GAMEPLAY, 'Art', 'Textures', 'ContraSX_SlotIcons.tga')
RANDOM_MAP_TGA = os.path.join(GAMEPLAY, 'Art', 'Textures', 'ContraSX_RandomMap.tga')
INI_OUT = os.path.join(GAMEPLAY, 'Data', 'INI', 'MappedImages', 'HandCreated', 'ContraSX_SlotIcons.ini')

S = 256  # supersampled icon size (4x of 64x64)


def lerp(a, b, t):
    return int(round(a + (b - a) * max(0.0, min(1.0, t))))


def lerp_rgb(c1, c2, t):
    return (lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t))


def vertical_gradient_mask(mask_img, top_rgb, mid_rgb, bot_rgb, y0, y1):
    """Fill an L-mode mask with a 3-stop vertical metallic gradient."""
    w, h = mask_img.size
    grad = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    px = grad.load()
    mpx = mask_img.load()
    span = max(1, y1 - y0)
    for y in range(h):
        t = max(0.0, min(1.0, (y - y0) / span))
        rgb = lerp_rgb(top_rgb, mid_rgb, t * 2.0) if t < 0.5 else lerp_rgb(mid_rgb, bot_rgb, (t - 0.5) * 2.0)
        for x in range(w):
            a = mpx[x, y]
            if a:
                px[x, y] = (rgb[0], rgb[1], rgb[2], a)
    return grad


def add_shadow(img, offset=(0, 6), blur=8, alpha=150):
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    a = img.split()[3].point(lambda v: int(v * alpha / 255))
    sh.paste((0, 0, 0, 255), offset, a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    return Image.alpha_composite(sh, img)


def draw_padlock(is_open):
    canvas = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    if is_open:
        # Bright sky-cyan / turquoise open padlock
        body_top = (145, 245, 255)
        body_mid = (52, 198, 232)
        body_bot = (20, 118, 158)
        shackle_col = (195, 245, 255)
        outline_col = (8, 36, 50, 255)
        key_col = (12, 54, 74, 255)
    else:
        # Armored cool steel-grey closed padlock (distinct from red Hard Bot)
        body_top = (214, 222, 230)
        body_mid = (142, 152, 164)
        body_bot = (78, 86, 96)
        shackle_col = (200, 208, 218)
        outline_col = (20, 24, 30, 255)
        key_col = (26, 30, 36, 255)

    # Shackle geometry
    sh_thick = 22
    if is_open:
        # Right leg seated firmly inside right half of lock body, left leg lifted open above body
        sx0, sy0, sx1, sy1 = 104, 22, 194, 118
        # Outer outline of shackle
        d.arc((sx0 - 7, sy0 - 7, sx1 + 7, sy1 + 7), 180, 360, fill=outline_col, width=sh_thick + 14)
        d.rectangle((sx1 - sh_thick - 7, (sy0 + sy1) // 2 - 4, sx1 + 7, 134), fill=outline_col)
        d.rectangle((sx0 - 7, (sy0 + sy1) // 2 - 4, sx0 + sh_thick + 7, 94), fill=outline_col)
        # Shackle fill
        d.arc((sx0, sy0, sx1, sy1), 180, 360, fill=shackle_col + (255,), width=sh_thick)
        d.rectangle((sx1 - sh_thick, (sy0 + sy1) // 2 - 2, sx1, 132), fill=shackle_col + (255,))
        d.rectangle((sx0, (sy0 + sy1) // 2 - 2, sx0 + sh_thick, 88), fill=shackle_col + (255,))
        # Rounded tip on lifted left leg
        r = sh_thick // 2
        cx = sx0 + r
        d.ellipse((cx - r, 88 - r, cx + r, 88 + r), fill=shackle_col + (255,))
    else:
        sx0, sy0, sx1, sy1 = 76, 32, 180, 140
        d.arc((sx0 - 7, sy0 - 7, sx1 + 7, sy1 + 7), 180, 360, fill=outline_col, width=sh_thick + 14)
        d.rectangle((sx0 - 7, (sy0 + sy1) // 2 - 4, sx0 + sh_thick + 7, 136), fill=outline_col)
        d.rectangle((sx1 - sh_thick - 7, (sy0 + sy1) // 2 - 4, sx1 + 7, 136), fill=outline_col)
        d.arc((sx0, sy0, sx1, sy1), 180, 360, fill=shackle_col + (255,), width=sh_thick)
        d.rectangle((sx0, (sy0 + sy1) // 2 - 2, sx0 + sh_thick, 134), fill=shackle_col + (255,))
        d.rectangle((sx1 - sh_thick, (sy0 + sy1) // 2 - 2, sx1, 134), fill=shackle_col + (255,))

    # Lock body
    bx0, by0, bx1, by1 = (44, 118, 200, 232) if is_open else (50, 114, 206, 232)
    # Dark outer border
    d.rounded_rectangle((bx0 - 8, by0 - 8, bx1 + 8, by1 + 8), radius=26, fill=outline_col)
    # Metallic body gradient
    mask = Image.new('L', (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((bx0, by0, bx1, by1), radius=20, fill=255)
    body = vertical_gradient_mask(mask, body_top, body_mid, body_bot, by0, by1)
    canvas = Image.alpha_composite(canvas, body)
    d = ImageDraw.Draw(canvas)

    # Top glossy bevel highlight (alpha-composited properly)
    hi = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(hi).rounded_rectangle((bx0 + 12, by0 + 8, bx1 - 12, by0 + 24), radius=8, fill=(255, 255, 255, 115))
    canvas = Image.alpha_composite(canvas, hi)
    d = ImageDraw.Draw(canvas)

    # Keyhole
    cx = (bx0 + bx1) // 2
    cy = (by0 + by1) // 2 - 4
    d.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=key_col)
    d.polygon([(cx - 11, cy + 8), (cx + 11, cy + 8), (cx + 15, cy + 38), (cx - 15, cy + 38)], fill=key_col)
    if is_open:
        # Subtle bright inner dot to emphasize open/available state
        d.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), fill=(190, 252, 255, 230))

    canvas = add_shadow(canvas, offset=(0, 6), blur=7, alpha=150)
    return canvas.resize((64, 64), Image.LANCZOS)


def draw_bot(top_rgb, mid_rgb, bot_rgb, outline_rgb, eye_rgb, fierce=False):
    canvas = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    outline = outline_rgb + (255,)

    # Antenna (rod + glowing tip)
    d.rectangle((116, 44, 140, 88), fill=outline)
    d.ellipse((100, 14, 156, 70), fill=outline)
    d.rectangle((122, 48, 134, 86), fill=mid_rgb + (255,))
    # Antenna tip gradient
    tip_mask = Image.new('L', (S, S), 0)
    ImageDraw.Draw(tip_mask).ellipse((108, 22, 148, 62), fill=255)
    canvas = Image.alpha_composite(canvas, vertical_gradient_mask(tip_mask, (255, 255, 255), top_rgb, mid_rgb, 22, 62))
    d = ImageDraw.Draw(canvas)

    # Side ear-pods
    d.rounded_rectangle((18, 118, 56, 188), radius=14, fill=outline)
    d.rounded_rectangle((200, 118, 238, 188), radius=14, fill=outline)
    ear_mask = Image.new('L', (S, S), 0)
    ed = ImageDraw.Draw(ear_mask)
    ed.rounded_rectangle((26, 126, 52, 180), radius=10, fill=255)
    ed.rounded_rectangle((204, 126, 230, 180), radius=10, fill=255)
    canvas = Image.alpha_composite(canvas, vertical_gradient_mask(ear_mask, top_rgb, mid_rgb, bot_rgb, 126, 180))
    d = ImageDraw.Draw(canvas)

    # Main robot head shell
    hx0, hy0, hx1, hy1 = 42, 76, 214, 226
    d.rounded_rectangle((hx0 - 8, hy0 - 8, hx1 + 8, hy1 + 8), radius=38, fill=outline)
    head_mask = Image.new('L', (S, S), 0)
    ImageDraw.Draw(head_mask).rounded_rectangle((hx0, hy0, hx1, hy1), radius=30, fill=255)
    canvas = Image.alpha_composite(canvas, vertical_gradient_mask(head_mask, top_rgb, mid_rgb, bot_rgb, hy0, hy1))
    d = ImageDraw.Draw(canvas)

    # Top forehead specular shine (alpha-composited properly)
    hi = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(hi).rounded_rectangle((hx0 + 20, hy0 + 10, hx1 - 20, hy0 + 26), radius=8, fill=(255, 255, 255, 120))
    canvas = Image.alpha_composite(canvas, hi)
    d = ImageDraw.Draw(canvas)

    # Dark visor recess
    vx0, vy0, vx1, vy1 = 62, 114, 194, 174
    d.rounded_rectangle((vx0, vy0, vx1, vy1), radius=18, fill=(14, 18, 22, 245))

    # Glowing eyes inside visor
    if fierce:
        # Angled aggressive combat eyes for Hard/Brutal bot
        d.polygon([(74, 128), (118, 140), (114, 160), (74, 156)], fill=eye_rgb + (255,))
        d.polygon([(182, 128), (138, 140), (142, 160), (182, 156)], fill=eye_rgb + (255,))
    else:
        d.rounded_rectangle((76, 128, 116, 160), radius=12, fill=eye_rgb + (255,))
        d.rounded_rectangle((140, 128, 180, 160), radius=12, fill=eye_rgb + (255,))
        # Bright specular centers in eyes
        d.ellipse((86, 134, 102, 148), fill=(255, 255, 255, 220))
        d.ellipse((150, 134, 166, 148), fill=(255, 255, 255, 220))

    # Mouth speaker grille
    gx0, gy0, gx1, gy1 = 86, 190, 170, 210
    d.rounded_rectangle((gx0, gy0, gx1, gy1), radius=7, fill=(16, 20, 24, 225))
    for sx in (106, 128, 150):
        d.rectangle((sx - 3, gy0 + 2, sx + 3, gy1 - 2), fill=mid_rgb + (255,))

    canvas = add_shadow(canvas, offset=(0, 6), blur=7, alpha=155)
    return canvas.resize((64, 64), Image.LANCZOS)


def write_tga_32(path, img):
    """Write uncompressed 32-bit BGRA TGA (bottom-up, descriptor=8) matching Zero Hour's loader."""
    img = img.convert('RGBA')
    w, h = img.size
    header = struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, w, h, 32, 8)
    raw = img.tobytes()
    out = bytearray(header)
    stride = w * 4
    for y in range(h - 1, -1, -1):
        row = raw[y * stride:(y + 1) * stride]
        for i in range(0, stride, 4):
            r, g, b, a = row[i], row[i + 1], row[i + 2], row[i + 3]
            out.extend((b, g, r, a))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(out)


def draw_random_map_preview():
    """Draw a 256x256 tactical dark radar mystery map preview with a glowing amber-gold '?'."""
    W = 512  # 2x supersampled -> 256x256
    img = Image.new('RGBA', (W, W), (10, 13, 17, 255))
    px = img.load()
    cx = cy = W / 2.0
    max_r = W * 0.72
    for y in range(W):
        dy = y - cy
        for x in range(W):
            dx = x - cx
            t = min(1.0, math.hypot(dx, dy) / max_r)
            # Subtle warm-dark radar vignette
            r = lerp(28, 7, t)
            g = lerp(30, 9, t)
            b = lerp(24, 12, t)
            px[x, y] = (r, g, b, 255)

    # Tactical radar grid + concentric circles
    grid = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    step = 48
    for pos in range(step, W, step):
        gd.line([(pos, 0), (pos, W)], fill=(180, 145, 55, 28), width=2)
        gd.line([(0, pos), (W, pos)], fill=(180, 145, 55, 28), width=2)
    # Center crosshair
    gd.line([(W // 2, 20), (W // 2, W - 20)], fill=(219, 162, 43, 46), width=2)
    gd.line([(20, W // 2), (W - 20, W // 2)], fill=(219, 162, 43, 46), width=2)
    # Concentric radar rings
    for rad, alpha in ((110, 55), (175, 42), (230, 28)):
        gd.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=(219, 162, 43, alpha), width=2)
    # Corner tactical brackets
    m, bl = 22, 34
    bc = (219, 162, 43, 140)
    for (x0, y0, sx, sy) in ((m, m, 1, 1), (W - m, m, -1, 1), (m, W - m, 1, -1), (W - m, W - m, -1, -1)):
        gd.line([(x0, y0), (x0 + sx * bl, y0)], fill=bc, width=4)
        gd.line([(x0, y0), (x0, y0 + sy * bl)], fill=bc, width=4)
    img = Image.alpha_composite(img, grid)

    # Draw a bold, razor-smooth typographic '?' using system bold font
    from PIL import ImageFont
    q_mask = Image.new('L', (W, W), 0)
    qd = ImageDraw.Draw(q_mask)
    font = None
    for fpath in (r'C:\Windows\Fonts\arialbd.ttf', r'C:\Windows\Fonts\segoeuib.ttf', r'C:\Windows\Fonts\calibrib.ttf'):
        if os.path.exists(fpath):
            font = ImageFont.truetype(fpath, 390)
            break
    bbox = qd.textbbox((0, 0), '?', font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (W - tw) // 2 - bbox[0]
    ty = (W - th) // 2 - bbox[1] - 4
    qd.text((tx, ty), '?', fill=255, font=font)

    # Outer warm golden glow behind '?'
    glow = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    glow.paste((240, 175, 45, 255), (0, 0), q_mask.point(lambda v: int(v * 0.55)))
    glow = glow.filter(ImageFilter.GaussianBlur(22))
    img = Image.alpha_composite(img, glow)

    # Crisp dark drop shadow + outline
    out_mask = q_mask.filter(ImageFilter.MaxFilter(13))
    shadow = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 230), (0, 8), out_mask)
    shadow = shadow.filter(ImageFilter.GaussianBlur(8))
    img = Image.alpha_composite(img, shadow)

    outline_layer = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    outline_layer.paste((36, 22, 4, 255), (0, 0), out_mask)
    img = Image.alpha_composite(img, outline_layer)

    # Glossy amber-gold vertical gradient fill
    q_fill = vertical_gradient_mask(q_mask, (255, 245, 155), (242, 186, 48), (168, 102, 12), 95, 435)
    img = Image.alpha_composite(img, q_fill)

    return img.resize((256, 256), Image.LANCZOS)


def main():
    atlas = Image.new('RGBA', (256, 128), (0, 0, 0, 0))
    icons = [
        ('ContraSXSlotOpen', 0, 0, draw_padlock(True)),
        ('ContraSXSlotClosed', 64, 0, draw_padlock(False)),
        ('ContraSXSlotBotEasy', 128, 0, draw_bot(
            (130, 255, 138), (44, 205, 62), (16, 112, 28), (8, 34, 12), (220, 255, 224), fierce=False)),
        ('ContraSXSlotBotMed', 192, 0, draw_bot(
            (255, 244, 115), (242, 188, 22), (160, 102, 8), (42, 26, 4), (255, 252, 214), fierce=False)),
        ('ContraSXSlotBotHard', 0, 64, draw_bot(
            (255, 128, 118), (232, 42, 34), (138, 14, 14), (40, 6, 6), (255, 228, 222), fierce=True)),
    ]
    for _, x, y, ic in icons:
        atlas.paste(ic, (x, y))

    write_tga_32(TGA_OUT, atlas)
    print('wrote', TGA_OUT)

    rmap = draw_random_map_preview()
    write_tga_32(RANDOM_MAP_TGA, rmap)
    print('wrote', RANDOM_MAP_TGA)

    lines = ['; Contra SX: lobby slot icons + random map preview (generated by Contra_S\\Tools\\build_slot_icons.py)']
    for name, x, y, _ in icons:
        lines += [
            'MappedImage ' + name,
            '  Texture = ContraSX_SlotIcons.tga',
            '  TextureWidth = 256',
            '  TextureHeight = 128',
            '  Coords = Left:%d Top:%d Right:%d Bottom:%d' % (x, y, x + 63, y + 63),
            '  Status = NONE',
            'End',
            '',
        ]
    lines += [
        'MappedImage ContraSXRandomMapPreview',
        '  Texture = ContraSX_RandomMap.tga',
        '  TextureWidth = 256',
        '  TextureHeight = 256',
        '  Coords = Left:0 Top:0 Right:255 Bottom:255',
        '  Status = NONE',
        'End',
        '',
    ]
    os.makedirs(os.path.dirname(INI_OUT), exist_ok=True)
    with open(INI_OUT, 'wb') as f:
        f.write('\r\n'.join(lines).encode('ascii'))
    print('wrote', INI_OUT)


if __name__ == '__main__':
    main()
