# Contra SX: the game's menus in the look of the launcher (Contra_S\Docs\Game_UI_design.md).
#   python Contra_S\Tools\build_game_ui.py [out folder]        then build_all.py packs Contra_S\Gameplay
# Takes the layouts of game_ui\src, puts their windows on a 1280x720 page and names a style for each of them; the look
# itself is drawn by the game (ContraSXTheme.cpp). The control bar is not touched.
import os
import time
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'game_ui'))
from parts import SCREENS  # noqa: E402
import menus, network, battle, online  # noqa: E401,E402,F401

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), 'Gameplay', 'Window')


def write(path, data):
    """Through a temporary file; an editor or a virus scanner may hold the old one for a moment."""
    with open(path + '.tmp', 'wb') as out:
        out.write(data)
    for left in range(20, -1, -1):
        try:
            return os.replace(path + '.tmp', path)
        except OSError:
            if not left:
                os.remove(path + '.tmp')
                raise
            time.sleep(0.5)


def main():
    made = [(s.folder, s.name, s.finish()) for s in (f() for f in SCREENS)]     # all of them before the first is written
    for folder, name, data in made:
        os.makedirs(os.path.join(OUT, folder), exist_ok=True)
        path = os.path.join(OUT, folder, name + '.wnd')
        if not os.path.exists(path) or open(path, 'rb').read() != data:
            write(path, data)
            print('%-28s %d bytes' % (name, len(data)))
    print('%d windows in %s' % (len(made), OUT))


if __name__ == '__main__':
    main()
