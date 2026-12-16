# OUTDATED, do not run: build_game_ui.py now makes these windows (with the same controls) in the look of the launcher;
# this script would write the old ones over them. Kept for the description of the controls.
#
# Contra SX options in Contra's game lobbies (windows only; the Contra SX exe fills and handles them):
#   LanGameOptionsMenu.wnd      - "Game Speed" label + combo box to the right of "Starting Cash", in the same row
#                                 (LanGameOptionsMenu.cpp: ComboBoxGameSpeed / StaticTextGameSpeed). Not under the money
#                                 box: its drop-down list opens downwards and was hidden behind a combo box below it.
#                               - "Hard ranks" check box (CheckboxContraSXHardRank, a copy of Contra's "Tournament mode"
#                                 check box, which moves a bit to the left): rank thresholds x3 (GameLogic::getRankScale).
#   SkirmishGameOptionsMenu.wnd - the same "Hard ranks" check box between "Starting Cash" and "Tournament mode".
# Both: the money label and combo box are narrower, and the money list shows 6 choices (Data\INI\multiplayer.ini).
# Without these windows the exe keeps normal speed and normal ranks.
#
# Base: Contra's lobbies from !!ContraXBeta2_ControlBarPro (the other control bars differ only by 1 px in a few buttons).
# Output: Contra_S\Gameplay\Window\Menus\*.wnd -> !!!Contra_S.big (build_all.py).
# Window files are client-side only (not part of the online CRC).
#
#   python Contra_S\Tools\build_lobby_speed.py      (rerun after a Contra update)

import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_worker_marker import GAME, pick, entries  # noqa: E402

SOURCES = ['!!ContraXBeta2_ControlBarPro', '!ContraXBeta2_Window']
MENUS = os.path.join(os.path.dirname(HERE), 'Gameplay', 'Window', 'Menus')
# x ranges (800x600 layout). LAN row y 332-356; Contra: label 144-240, combo 240-344, "Tournament mode" 390-543.
MONEY_LABEL, MONEY_COMBO = (63, 133), (133, 203)
SPEED_LABEL, SPEED_COMBO = (209, 279), (279, 359)
TOURNAMENT, HARD_RANK = (365, 468), (470, 572)
# LAN map button row y 331-357; Contra: ButtonSelectMap 577-740 (width 163).
LAN_SELECT_MAP, LAN_RANDOM_MAP = (577, 647), (651, 740)
# Skirmish row y 334-360; Contra: money label 360-453, combo 453-557, "Tournament mode" 593-745.
SK_MONEY_LABEL, SK_MONEY_COMBO, SK_HARD_RANK = (360, 410), (410, 480), (485, 590)
# Skirmish map button row y 281-305; Contra: ButtonSelectMap 581-747 (width 166).
SK_SELECT_MAP, SK_RANDOM_MAP = (581, 653), (657, 747)
# Skirmish player slot column: shift right from 49..193 to 63..193 to leave 45..61 for slot icons (same as LAN).
SK_PLAYER_X, SK_ICON_X = (63, 193), (45, 61)


def original(menu):
    want = ('window\\menus\\' + menu).lower()
    for base in SOURCES:
        path = pick(base)
        if not path:
            continue
        for name, off, sz in entries(path):
            if name.lower() == want:
                with open(path, 'rb') as f:
                    f.seek(off)
                    return f.read(sz).decode('latin1'), base
    raise SystemExit(menu + ' not found in Contra archives')


def block(lines, name):
    """(first, last) line index of the WINDOW ... END block that has NAME = name."""
    i = next(k for k, l in enumerate(lines) if l.strip() == 'NAME = "%s";' % name)
    a = max(k for k in range(i) if lines[k].strip() == 'WINDOW')
    indent = lines[a][:len(lines[a]) - len(lines[a].lstrip())]
    b = next(k for k in range(i, len(lines)) if lines[k] == indent + 'END')
    return a, b


def money_label(lines, menu):
    """The "Starting Cash:" static text (Contra left its name empty)."""
    k = next(k for k, l in enumerate(lines) if l.strip() == 'TEXT = "GUI:StartingMoney";')
    i = max(j for j in range(k) if lines[j].strip() == 'NAME = "%s:";' % menu)
    a = max(j for j in range(i) if lines[j].strip() == 'WINDOW')
    indent = lines[a][:len(lines[a]) - len(lines[a].lstrip())]
    b = next(j for j in range(i, len(lines)) if lines[j] == indent + 'END')
    assert a < k < b, 'money label not found'
    return a, b


def placed(lines, xs, name=None, text=None, tooltip=None, ys=None):
    """Copy of a window block with a new x range (and optional y range) and optionally a new name / text / tooltip."""
    out = []
    for l in lines:
        s = l.strip()
        if s.startswith('SCREENRECT = UPPERLEFT:') or s.startswith('BOTTOMRIGHT:'):
            head, nums = l.split(':', 1)
            x, y = nums.strip().rstrip(',').split()
            is_ul = s.startswith('SCREENRECT')
            nx = xs[0] if is_ul else xs[1]
            ny = (ys[0] if is_ul else ys[1]) if ys else y
            l = '%s: %d %s,' % (head, nx, ny)
        elif s.startswith('NAME = ') and name:
            l = l[:l.index('NAME')] + 'NAME = "%s";' % name
        elif s.startswith('TEXT = ') and text:
            l = l[:l.index('TEXT')] + 'TEXT = "%s";' % text
        elif s.startswith('TOOLTIPTEXT = ') and tooltip:
            l = l[:l.index('TOOLTIPTEXT')] + 'TOOLTIPTEXT = "%s";' % tooltip
        out.append(l)
    return out


def six_money_choices(lines, cash):
    # Contra SX has 6 money choices (Gameplay\Data\INI\multiplayer.ini): show them all without a scroll bar
    for k in range(cash[0], cash[1]):
        if lines[k].strip() == 'MAXDISPLAY: 5,':
            lines[k] = lines[k].replace('5,', '6,')


def hard_rank_box(lines, menu, xs):
    sw = block(lines, menu + ':CheckboxLimitSuperweapons')
    return ['    CHILD'] + placed(lines[sw[0]:sw[1] + 1], xs, menu + ':CheckboxContraSXHardRank',
                                 'GUI:ContraSXHardRank', 'TOOLTIP:ContraSXHardRank')


def split_map_button(lines, menu, select_xs, random_xs):
    btn = block(lines, menu + ':ButtonSelectMap')
    rnd = ['    CHILD'] + placed(lines[btn[0]:btn[1] + 1], random_xs,
                                 menu + ':ButtonRandomMap', 'GUI:ContraSXRandomMap')
    lines[btn[1] + 1:btn[1] + 1] = rnd
    lines[btn[0]:btn[1] + 1] = placed(lines[btn[0]:btn[1] + 1], select_xs)


def load(menu):
    text, base = original(menu)
    nl = '\r\n' if '\r\n' in text else '\n'
    return text.split(nl), nl, base


def write(menu, lines, nl, base):
    out = os.path.join(MENUS, menu)
    os.makedirs(MENUS, exist_ok=True)
    with open(out, 'wb') as f:
        f.write(nl.join(lines).encode('latin1'))
    print('wrote', os.path.relpath(out, GAME), 'from', base)


def lan():
    menu = 'LanGameOptionsMenu.wnd'
    L, nl, base = load(menu)
    cash = block(L, menu + ':ComboBoxStartingCash')
    label = money_label(L, menu)
    assert label[1] < cash[0]
    new = (['    CHILD'] + placed(L[label[0]:label[1] + 1], SPEED_LABEL, menu + ':StaticTextGameSpeed',
                                  'GUI:ContraSXGameSpeed', 'TOOLTIP:ContraSXGameSpeed')
           + ['    CHILD'] + placed(L[cash[0]:cash[1] + 1], SPEED_COMBO, menu + ':ComboBoxGameSpeed',
                                    None, 'TOOLTIP:ContraSXGameSpeed')
           + hard_rank_box(L, menu, HARD_RANK))
    # later in the file = drawn on top: the new windows go after the money box and the chat box,
    # so their drop-down list is drawn over the chat
    L[cash[1] + 1:cash[1] + 1] = new
    L[cash[0]:cash[1] + 1] = placed(L[cash[0]:cash[1] + 1], MONEY_COMBO)
    six_money_choices(L, cash)
    L[label[0]:label[1] + 1] = placed(L[label[0]:label[1] + 1], MONEY_LABEL)
    sw = block(L, menu + ':CheckboxLimitSuperweapons')
    L[sw[0]:sw[1] + 1] = placed(L[sw[0]:sw[1] + 1], TOURNAMENT)
    split_map_button(L, menu, LAN_SELECT_MAP, LAN_RANDOM_MAP)
    write(menu, L, nl, base)


def skirmish(icon_template):
    menu = 'SkirmishGameOptionsMenu.wnd'
    L, nl, base = load(menu)
    cash = block(L, menu + ':ComboBoxStartingCash')
    L[cash[1] + 1:cash[1] + 1] = hard_rank_box(L, menu, SK_HARD_RANK)
    L[cash[0]:cash[1] + 1] = placed(L[cash[0]:cash[1] + 1], SK_MONEY_COMBO)
    six_money_choices(L, cash)
    label = money_label(L, menu)
    L[label[0]:label[1] + 1] = placed(L[label[0]:label[1] + 1], SK_MONEY_LABEL)
    split_map_button(L, menu, SK_SELECT_MAP, SK_RANDOM_MAP)
    # Shift player slot column right to match LAN and add ButtonAccept0..7 icons on the left (45..61)
    hdr = block(L, menu + ':StaticTextPlayers')
    L[hdr[0]:hdr[1] + 1] = placed(L[hdr[0]:hdr[1] + 1], SK_PLAYER_X)
    p0 = block(L, menu + ':TextEntryPlayerName')
    L[p0[0]:p0[1] + 1] = placed(L[p0[0]:p0[1] + 1], SK_PLAYER_X)
    icons = []
    for i in range(8):
        if i > 0:
            pi = block(L, menu + ':ComboBoxPlayer%d' % i)
            L[pi[0]:pi[1] + 1] = placed(L[pi[0]:pi[1] + 1], SK_PLAYER_X)
        y0 = 116 + i * 24
        icons += ['    CHILD'] + placed(icon_template, SK_ICON_X, menu + ':ButtonAccept%d' % i, ys=(y0, y0 + 16))
    p0 = block(L, menu + ':TextEntryPlayerName')
    L[p0[1] + 1:p0[1] + 1] = icons
    write(menu, L, nl, base)


if __name__ == '__main__':
    lan_lines, _, _ = load('LanGameOptionsMenu.wnd')
    acc = block(lan_lines, 'LanGameOptionsMenu.wnd:ButtonAccept0')
    icon_template = lan_lines[acc[0]:acc[1] + 1]
    lan()
    skirmish(icon_template)
