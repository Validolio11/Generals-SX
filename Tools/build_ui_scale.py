# Bigger rank chevrons and ammo/passenger pips above units for high screen resolutions (4K).
#
# How the engine sizes them (GeneralsMD Drawable.cpp drawVeterancy/drawAmmo/drawContained, Image.cpp):
#   on-screen size = MappedImage "Coords" size in pixels (Right-Left, Bottom-Top), texture UV = Coords / TextureWidth.
# So multiplying both Coords and TextureWidth/Height by k keeps the same picture and draws it k times bigger.
# Health bars are not MappedImages: see HP_Bars\HP_Bars.cs (patches the running game, scale from the resolution).
#
# Output: Contra_S\UI_Scale\base.txt - Contra's original definitions of these images (scale 1).
# On every ZAPUSK the launcher hook takes the game resolution from Options.ini, scale = height / 1080,
# multiplies TextureWidth/TextureHeight/Coords in base.txt and writes
# Contra_S\UI_Scale\current\Data\INI\MappedImages\HandCreated\ContraS_UIScale.ini -> !!!Contra_S_UIScale.big.
# The engine loads MappedImages\HandCreated last and a repeated MappedImage re-parses the existing image,
# so this small file overrides Contra's definitions without replacing Contra's file.
# Mapped images are client-side only (not part of the online CRC), so each player may use a different scale.
#
#   python Contra_S\Tools\build_ui_scale.py      (rerun after a Contra update)

import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_worker_marker import effective_ini, read  # noqa: E402

SOURCE = r'data\ini\mappedimages\texturesize_512\scgameuserinterface512.ini'
IMAGES = ['SCVETER1', 'SCVETER2', 'SCVETER3', 'SCPAmmoFull', 'SCPAmmoEmpty', 'SCPPipFull', 'SCPPipEmpty']
OUT = os.path.join(os.path.dirname(HERE), 'UI_Scale')

BLOCK = re.compile(r'^MappedImage[ \t]+(\S+)[ \t]*\r?\n(.*?)^End', re.M | re.S | re.I)
FIELD = re.compile(r'^\s*(\w+)\s*=\s*(.*?)\s*$', re.M)
COORDS = re.compile(r'Left:\s*(\d+)\s+Top:\s*(\d+)\s+Right:\s*(\d+)\s+Bottom:\s*(\d+)', re.I)


def load_images():
    rec = effective_ini()[SOURCE]
    text = read(rec)
    found = {}
    for m in BLOCK.finditer(text):
        name = m.group(1)
        if name.upper() in (n.upper() for n in IMAGES):
            fields = dict((k.lower(), v) for k, v in FIELD.findall(m.group(2)))
            found[name.upper()] = (name, fields)
    missing = [n for n in IMAGES if n.upper() not in found]
    if missing:
        sys.exit('not found in %s: %s' % (rec[1], missing))
    return [found[n.upper()] for n in IMAGES], rec


def block(name, f):
    l, t, r, b = (int(x) for x in COORDS.search(f['coords']).groups())
    return ('MappedImage %s\n'
            '  Texture = %s\n'
            '  TextureWidth = %d\n'
            '  TextureHeight = %d\n'
            '  Coords = Left:%d Top:%d Right:%d Bottom:%d\n'
            '  Status = %s\n'
            'End\n' % (name, f['texture'], int(f['texturewidth']), int(f['textureheight']), l, t, r, b,
                       f.get('status', 'NONE')))


def main():
    images, rec = load_images()
    body = ('; Contra_S: original definitions of the rank chevrons and pips (scale 1), taken by\n'
            '; Contra_S\\Tools\\build_ui_scale.py from %s in %s.\n'
            '; The launcher multiplies TextureWidth, TextureHeight and Coords by height/1080. Do not edit by hand.\n\n'
            % (rec[1], os.path.basename(rec[0])))
    body += '\n'.join(block(n, f) for n, f in images)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, 'base.txt')
    with open(path, 'w', encoding='ascii', newline='\r\n') as h:
        h.write(body)
    print('wrote', os.path.relpath(path, os.path.dirname(OUT)))


if __name__ == '__main__':
    main()
