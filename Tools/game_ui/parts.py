# Contra SX: what the screens of build_game_ui.py are put together from.
from wnd import Screen  # noqa: F401

SCREENS = []


def screen(f):
    SCREENS.append(f)
    return f


# Parts every screen is made of ---------------------------------------------------------------------------------------
def page(x, y, w, h, *more):
    """A window over the shaded game: surface, hairline frame."""
    return ['shade 170 235', 'fill surface %d %d %d %d' % (x, y, w, h), 'frame line %d %d %d %d' % (x, y, w, h)] + list(more)


def dialog(x, y, w, h, *more):
    return ['shade 120', 'fill surface %d %d %d %d' % (x, y, w, h), 'frame strong %d %d %d %d' % (x, y, w, h)] + list(more)


def hline(x, y, w, tone='line'):
    return 'hline %s %d %d %d' % (tone, x, y, w)


def words(text, x, y, w, h=24, look='ink Strong Left'):
    return 'text %s %d %d %d %d %s' % (look, x, y, w, h, text)


def shift(d, dx, dy):
    """A picture element given in page coordinates, for a window that does not start at the corner of the page."""
    p = d.split(' ')
    at = {'fill': 2, 'frame': 2, 'hline': 2, 'vline': 2, 'image': 2}.get(p[0])
    if at is None:
        at = next(i for i, v in enumerate(p) if v.lstrip('-').isdigit())
    p[at], p[at + 1] = str(int(p[at]) + dx), str(int(p[at + 1]) + dy)
    return ' '.join(p)


# Skirmish and the lobby of a network game ----------------------------------------------------------------------------
PX, PY, PW, PH = 64, 36, 1152, 648          # the page
COLS = {'num': (96, 24), 'icon': (124, 24), 'player': (156, 192), 'color': (356, 148), 'army': (512, 260), 'team': (780, 84)}
HEAD, ROW0, ROW, ROWH = 100, 124, 34, 29
MAPX, MAPW = 896, 288


def lobby_table(s, player0, players):
    for key, col in (('StaticTextPlayers', 'player'), ('StaticTextColor', 'color'), ('StaticTextFaction', 'army'), ('StaticTextTeam', 'team')):
        s.at(key, COLS[col][0], HEAD, COLS[col][1], 22, 'Text Small muted')
    for i in range(8):
        y = ROW0 + ROW * i

        def cell(name, col, style):
            s.at(name, COLS[col][0], y, COLS[col][1], ROWH, style)
        cell('StaticTextSlotNum%d' % i, 'num', 'Text Small dim')
        s.at('ButtonAccept%d' % i, COLS['icon'][0], y + 2, 24, 24, 'Plain Picture')
        cell(player0 if i == 0 else players % i, 'player', 'Entry' if i == 0 and 'Entry' in player0 else 'Drop')
        cell('ComboBoxColor%d' % i, 'color', 'Drop')
        cell('ComboBoxPlayerTemplate%d' % i, 'army', 'Drop')
        cell('ComboBoxTeam%d' % i, 'team', 'Drop')
    s.picture('ButtonAccept0', 'ContraSXSlotPlayer')


def lobby_map(s):
    s.at('StaticTextMapPreview', MAPX, HEAD, MAPW, 22, 'Text Small muted')
    s.at('MapWindow', MAPX, ROW0, MAPW, 216, 'Keep')
    for i in range(8):
        s.at('ButtonMapStartPosition%d' % i, MAPX + 4 + 30 * i, ROW0 + 4, 20, 20, 'Marker')
    s.at('TextEntryMapDisplay', MAPX, ROW0 + 222, MAPW, 24, 'Text Strong')
    s.at('ButtonSelectMap', MAPX, ROW0 + 250, 140, 32, 'Button')
    s.at('ButtonRandomMap', MAPX + 148, ROW0 + 250, 140, 32, 'Button')


def map_select(s):
    # a page of its own over the lobby: the list of maps, the chosen one at the right
    s.at(s.root, PX, PY, PW, PH, 'Panel', 'fill surface 0 0 1152 648', 'frame line 0 0 1152 648', 'hline line 0 576 1152')
    s.at('=GUI:SelectAMapLowerCase', 96, 56, 500, 40, 'Text Title')
    s.at('RadioButtonSystemMaps', 96, 112, 200, 32, 'Segment')
    s.at('RadioButtonUserMaps', 297, 112, 200, 32, 'Segment')
    s.at('ListboxMap', 96, 152, 768, 448, 'List Rows=8')
    s.at('WinMapPreview', MAPX, 152, MAPW, 216, 'Keep')
    for i in range(8):
        s.at('ButtonMapStartPosition%d' % i, MAPX + 4 + 30 * i, 156, 20, 20, 'Marker')
    s.at('StaticTextMapTags', MAPX, 384, MAPW, 216, 'Text Small muted Top Wrap')
    s.at('ButtonBack', 800, 628, 180, 40, 'Button')
    s.at('ButtonOK', 992, 628, 192, 40, 'Primary')
    for n in list(s.root.walk()):
        if not n.done:
            s.gone(n)
    return s
