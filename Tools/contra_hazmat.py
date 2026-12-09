# Contra SX: "protective gear" upgrade in the Propaganda Center of the China Infantry General only (user 2026-12-03:
# "Додай в центр пропаганди для війська китай - солдати вміння опір 25% вогню і хімікатів ціна 3000$", then "це тільки
# для військ Китаю піхотна армія, для інших Китаю не потрібно"): all his infantry take 25% less damage from FLAME and
# POISON (toxins, anthrax).
#
# Used by build_worker_marker.py, which writes the object INI copies in Contra_S\Gameplay (marker + this upgrade):
#     python Contra_S\Tools\build_worker_marker.py
# It also writes there: Data\INI\Upgrade.ini, CommandSet.ini, Armor.ini (copies of Contra's files) and the button in the
# existing CommandButton.ini copy (each in a section between ";>>> Contra SX hazmat" and ";<<< Contra SX hazmat"),
# and the button picture Art\Textures\ContraSX_ChinaHazmat.tga + Data\INI\MappedImages\HandCreated\ContraSX_Cameos.ini.
#
# How: each infantry object gets an extra armor set for PLAYER_UPGRADE with a copy of its armor where FLAME and POISON
# are x0.75, and  Behavior = ArmorUpgrade ModuleTag_ContraSX_Hazmat  TriggeredBy = <upgrade>.
# (The Infantry General's infantry have no other armor upgrade; PLAYER_UPGRADE is the only armor flag an upgrade sets.)
import os, re

from PIL import Image, ImageEnhance, ImageFilter

UPGRADE = 'Upgrade_ContraSXChinaHazmat'
BUTTON = 'Command_UpgradeContraSXChinaHazmat'
IMAGE = 'ContraSXChinaHazmat'
TEXTURE = 'ContraSX_ChinaHazmat.tga'
COST, BUILD_TIME = 3000, 60.0
FACTOR = 0.75                       # damage taken from TYPES after the upgrade (25% resistance)
TYPES = ('FLAME', 'POISON')
ARMOR_SUFFIX = '_ContraSXHazmat'
SIDES = {'chinainfantrygeneral'}
COMMAND_SETS = ['Infa_ChinaPropagandaCenterCommandSet', 'Infa_ChinaPropagandaCenterCommandSetUpgrade']
SLOT = 6
BEGIN, END = ';>>> Contra SX hazmat (Contra_S\\Tools\\contra_hazmat.py)', ';<<< Contra SX hazmat'
HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE_PICTURE = os.path.join(HERE, '..', 'Art_Source', 'ChinaHazmat_source.jpg')   # the user's picture
CROP = (470, 110, 1530, 958)        # head and chest, 1.25 : 1 like a cameo
BS = chr(92)

ARMORS = set()                      # armors the patched objects use (filled by patch_text)


# ------------------------------------------------------------------ objects
def _end(lines, i):
    ind = len(lines[i]) - len(lines[i].lstrip())
    return next(k for k in range(i + 1, len(lines)) if lines[k].strip() == 'End'
                and len(lines[k]) - len(lines[k].lstrip()) == ind)


def is_target(block):
    text = '\n'.join(block)
    kind = re.search(r'^\s*KindOf\s*=([^;\n]*)', text, re.M)
    side = re.search(r'^\s*Side\s*=\s*(\S+)', text, re.M)
    return bool(kind and re.search(r'\bINFANTRY\b', kind.group(1)) and side and side.group(1).lower() in SIDES
                and re.search(r'^\s*ArmorSet\s*$', text, re.M))


def patch_object(name, block):
    """block = lines of one Object (first line 'Object ...', last line 'End'); returns the new lines."""
    out = list(block)
    sets, k = [], 0
    while k < len(out):
        if out[k].strip() == 'ArmorSet':
            e = _end(out, k)
            sets.append((k, e))
            k = e + 1
            continue
        k += 1
    if len(sets) != 1 or any(re.match(r'\s*Behavior\s*=\s*ArmorUpgrade\b', l) for l in out):
        raise SystemExit(name + ': expected one armor set and no armor upgrade')
    a, e = sets[0]
    new = []
    for l in out[a:e + 1]:
        m = re.match(r'(\s*Conditions\s*=\s*)(\S+)', l)
        if m:
            if m.group(2).upper() != 'NONE':
                raise SystemExit(name + ': armor set is not Conditions = None')
            l = m.group(1) + 'PLAYER_UPGRADE'
        m = re.match(r'(\s*Armor\s*=\s*)(\S+)', l)
        if m:
            ARMORS.add(m.group(2))
            l = m.group(1) + m.group(2) + ARMOR_SUFFIX
        new.append(l)
    ind = out[a][:len(out[a]) - len(out[a].lstrip())]
    out[e + 1:e + 1] = [ind + '; Contra SX: protective gear upgrade (' + UPGRADE + ')'] + new
    out[-1:-1] = ['',
                  '  ; Contra SX: protective gear - fire and chemicals -25% (armor set above)',
                  '  Behavior = ArmorUpgrade ModuleTag_ContraSX_Hazmat',
                  '    TriggeredBy = ' + UPGRADE,
                  '  End']
    # Show the protective gear cameo in the unit's upgrade badge grid (next free UpgradeCameo1..5 slot)
    used_cameos, last_cameo = set(), None
    for idx, l in enumerate(out):
        cm = re.match(r'^\s*UpgradeCameo([1-5])\s*=', l)
        if cm:
            used_cameos.add(int(cm.group(1)))
            last_cameo = idx
    slot = next((s for s in range(1, 6) if s not in used_cameos), None)
    if slot is None:
        raise SystemExit(name + ': all 5 UpgradeCameo slots are already taken')
    if last_cameo is None:
        last_cameo = next((idx for idx, l in enumerate(out) if re.match(r'^\s*ButtonImage\s*=', l)), 0)
    out.insert(last_cameo + 1, '  UpgradeCameo%d = %s' % (slot, UPGRADE))
    return out


def patch_text(text):
    """Patch every target object of one object INI file; returns (text, names)."""
    nl = '\r\n' if '\r\n' in text else '\n'
    lines = text.split(nl)
    done, i = [], 0
    while i < len(lines):
        m = re.match(r'^Object\s+(\S+)', lines[i])
        if m:
            j = next(k for k in range(i + 1, len(lines)) if re.match(r'^End\b', lines[k]))
            if is_target(lines[i:j + 1]):
                if any('ModuleTag_ContraSX_Hazmat' in l for l in lines[i:j]):
                    raise SystemExit('already patched: ' + m.group(1))
                new = patch_object(m.group(1), lines[i:j + 1])
                lines[i:j + 1] = new
                done.append(m.group(1))
                j = i + len(new) - 1
            i = j + 1
            continue
        i += 1
    return nl.join(lines), done


# ------------------------------------------------------------------ other INI files
def _section(text, body):
    nl = '\r\n' if '\r\n' in text else '\n'
    text = re.sub(r'(\r?\n)*' + re.escape(BEGIN) + r'.*?' + re.escape(END) + r'[^\n]*\n?', '', text, flags=re.S)
    return text.rstrip('\r\n') + nl + nl + nl.join([BEGIN] + body + [END]) + nl


def _pct(v):
    return ('%.2f' % v).rstrip('0').rstrip('.') + '%'


def armor_section(armor_ini):
    body = []
    for name in sorted(ARMORS):
        m = re.search(r'^Armor\s+' + re.escape(name) + r'[ \t]*\r?$(.*?)^End', armor_ini, re.M | re.S)
        if not m:
            raise SystemExit('armor not found: ' + name)
        value, keep = {}, []
        for l in m.group(1).replace('\r', '').split('\n'):
            a = re.match(r'\s*Armor\s*=\s*(\S+)\s+([0-9.]+)%', l)
            if a and a.group(1).upper() == 'DEFAULT':           # DEFAULT sets every damage type (ArmorTemplate)
                value = {t: float(a.group(2)) for t in TYPES}
            elif a and a.group(1).upper() in TYPES:
                value[a.group(1).upper()] = float(a.group(2))
                continue
            if l.strip():
                keep.append(l)
        body += ['Armor ' + name + ARMOR_SUFFIX, '  ;Contra SX: ' + name + ', fire and chemicals x' + str(FACTOR)] + keep
        body += ['  Armor = %-17s %s' % (t, _pct(value.get(t, 100.0) * FACTOR)) for t in TYPES] + ['End', '']
    return body


def upgrade_section():
    return ['Upgrade ' + UPGRADE,
            '  DisplayName        = UPGRADE:ContraSXChinaHazmat',
            '  BuildTime          = %.1f' % BUILD_TIME,
            '  BuildCost          = %d' % COST,
            '  ButtonImage        = ' + IMAGE,
            '  ResearchSound      = NukeTankHunterVoiceUpgradeRadiationDefense',
            'End']


def button_section():
    return ['CommandButton ' + BUTTON,
            '  Command       = PLAYER_UPGRADE',
            '  Upgrade       = ' + UPGRADE,
            '  TextLabel     = CONTROLBAR:UpgradeContraSXChinaHazmat',
            '  ButtonImage   = ' + IMAGE,
            '  ButtonBorderType = UPGRADE',
            '  DescriptLabel = CONTROLBAR:ToolTipUpgradeContraSXChinaHazmat',
            '  PurchasedLabel = CONTROLBAR:ToolTipUpgradeContraSXChinaHazmat',
            'End']


def command_sets(text):
    nl = '\r\n' if '\r\n' in text else '\n'
    lines = [l for l in text.split(nl) if BUTTON not in l]       # rerun: drop our old lines first
    for name in COMMAND_SETS:
        i = next(k for k, l in enumerate(lines) if re.match(r'^CommandSet\s+' + re.escape(name) + r'\s*$', l))
        j = next(k for k in range(i, len(lines)) if re.match(r'^End\b', lines[k]))
        used = [int(m.group(1)) for m in (re.match(r'^\s*(\d+)\s*=', l) for l in lines[i:j]) if m]
        if SLOT in used:
            raise SystemExit('%s: slot %d is taken' % (name, SLOT))
        lines[j:j] = ['  %d = %s   ; Contra SX: protective gear' % (SLOT, BUTTON)]
    return nl.join(lines)


def mapped_image():
    return ('; Contra SX: own button pictures (Contra_S\\Tools\\contra_hazmat.py)\r\n'
            'MappedImage %s\r\n  Texture = %s\r\n  TextureWidth = 128\r\n  TextureHeight = 128\r\n'
            '  Coords = Left:0 Top:0 Right:120 Bottom:96\r\n  Status = NONE\r\nEnd\r\n' % (IMAGE, TEXTURE))


def icon_tga():
    """120 x 96 cameo (the size of Contra's HD cameos) in the top left corner of a 128 x 128 texture."""
    im = Image.open(SOURCE_PICTURE).convert('RGB').crop(CROP).resize((120, 96), Image.LANCZOS)
    im = ImageEnhance.Contrast(im.filter(ImageFilter.UnsharpMask(radius=1, percent=60, threshold=2))).enhance(1.08)
    tex = Image.new('RGBA', (128, 128), (0, 0, 0, 255))
    tex.paste(im, (0, 0))
    px = tex.tobytes()                                            # top row first, RGBA
    out = bytearray(bytes((0, 0, 2)) + bytes(9) + (128).to_bytes(2, 'little') * 2 + bytes((32, 8)))
    for y in range(127, -1, -1):                                  # TGA: bottom row first, BGRA
        row = px[y * 512:(y + 1) * 512]
        for x in range(0, 512, 4):
            out += bytes((row[x + 2], row[x + 1], row[x], row[x + 3]))
    return bytes(out)


def support_files(db, read, out_dir):
    """Write the non-object files into Contra_S\\Gameplay (out_dir); db / read as in build_worker_marker."""
    ini = 'data' + BS + 'ini' + BS
    written = []
    for name, fn in (('Armor.ini', lambda t: _section(t, armor_section(t))),
                     ('Upgrade.ini', lambda t: _section(t, upgrade_section())),
                     ('CommandButton.ini', lambda t: _section(t, button_section())),
                     ('CommandSet.ini', command_sets)):
        path = os.path.join(out_dir, 'Data', 'INI', name)
        if name == 'CommandButton.ini' and os.path.exists(path):  # our hand-edited copy (guard buttons)
            text = open(path, encoding='latin1', newline='').read()
        else:                                                     # the others: always from Contra's file
            text = read(db[ini + name.lower()])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='latin1', newline='') as f:
            f.write(fn(text))
        written.append('Data' + BS + 'INI' + BS + name)
    for parts, data in ((('Data', 'INI', 'MappedImages', 'HandCreated', 'ContraSX_Cameos.ini'), mapped_image().encode('latin1')),
                        (('Art', 'Textures', TEXTURE), icon_tga())):
        path = os.path.join(out_dir, *parts)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(data)
        written.append(BS.join(parts))
    return written
