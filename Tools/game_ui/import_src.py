# Contra SX: takes the original layouts out of the Contra archives into game_ui\src, without their pictures.
# Needed once, or after an update of Contra:  python Contra_S\Tools\game_ui\import_src.py [file.wnd to take instead ...]
# MainMenu, OptionsMenu, SkirmishGameOptionsMenu, LanGameOptionsMenu have windows of Contra SX (random map, hard rank,
# camera height, game speed, slot icons) and are never taken from the archives again.
import os
import struct
import sys

import wnd

GAME = os.path.dirname(os.path.dirname(os.path.dirname(wnd.HERE)))
OWN = ('MainMenu', 'OptionsMenu', 'SkirmishGameOptionsMenu', 'LanGameOptionsMenu')
# the control bar stays as Contra / Control Bar Pro made it
SKIP = ('controlbar', 'genpowersshortcutbar', 'controlbarpopupdescription', 'generalsexppoints')


def archive(path):
    with open(path, 'rb') as f:
        data = f.read()
    if data[:4] not in (b'BIGF', b'BIG4'):
        return {}
    files, pos = {}, 16
    for _ in range(struct.unpack('>I', data[8:12])[0]):
        off, size = struct.unpack_from('>II', data, pos)
        end = data.index(b'\0', pos + 8)
        files[data[pos + 8:end].decode('latin1').lower()] = data[off:off + size]
        pos = end + 1
    return files


def save(name, data):
    header, root = wnd.parse(data.decode('latin1'))
    with open(os.path.join(wnd.SRC, name + '.wnd'), 'w', encoding='latin1', newline='') as f:
        f.write(wnd.write(header, wnd.strip_pictures(root)))


def main():
    for path in sys.argv[1:]:
        with open(path, 'rb') as f:
            save(os.path.splitext(os.path.basename(path))[0], f.read())
    if sys.argv[1:]:
        return
    found = {}
    for n in sorted((n for n in os.listdir(GAME) if n.lower().endswith(('.big', '.ctr')) and 'window' in n.lower() or n.lower() in ('windowzh.big', '!!contraxbeta2_patch1.ctr', '!!contraxbeta2_patch1.big')), key=str.lower):
        for k, v in archive(os.path.join(GAME, n)).items():
            if k.startswith('window\\') and k.endswith('.wnd'):
                found.setdefault(k, v)
    for k, v in sorted(found.items()):
        name = k.split('\\')[-1][:-4]
        if name.startswith(SKIP) or name in [o.lower() for o in OWN]:
            continue
        real = next((l.split('"')[1].split('.wnd')[0] for l in v.decode('latin1').splitlines() if l.strip().startswith('NAME') and '.wnd:' in l), name)
        save(real if real.lower() == name else name, v)
        print(k, len(v))


if __name__ == '__main__':
    main()
