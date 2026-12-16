# Contra SX: the screens of the old GameSpy service and other rare ones. Nobody designed them by hand: the windows keep
# their places (800x600 laid over the 1280x720 page), every kind of window gets its style.
import re

from parts import *  # noqa: F401,F403

NAMES = ('DownloadMenu GameInfoWindow GameSpyGameOptionsMenu GameSpyLoadScreen GameSpyLoginProfile GameSpyLoginQuick MapSelectMenu MOTD '
         'PopupCommunicator PopupGameSpyCreateGame PopupHostGame PopupJoinGame PopupLadderDetails PopupLadderSelect PopupLocaleSelect '
         'PopupPlayerInfo RCBuddiesMenu RCBuddyRequestMenu RCGameDetailsMenu RCLocalPlayerMenu RCNoProfileMenu RCNonBuddiesMenu SinglePlayerMenu '
         'WOLBuddyOverlay WOLCustomLobby WOLLadderScreen WOLLoginMenu WOLMapSelectMenu WOLMessageWindow WOLQuickMatchMenu WOLStatusMenu '
         'WOLWelcomeMenu').split()
GLYPHS = {'ButtonEmote': '/me', 'ButtonCancel': 'X', 'ButtonGameListToggle': '+', 'ButtonRefresh': 'R'}
CUSTOM = ('W3DNoDraw', 'W3DGameWinDefaultDraw', 'W3DMainMenuDraw')


def size(n):
    r = [int(v) for v in re.findall(r'-?\d+', n.get('SCREENRECT'))]
    kx, ky = 1280.0 / r[4], 720.0 / r[5]
    return [int(round(v)) for v in (r[0] * kx, r[1] * ky, (r[2] - r[0]) * kx, (r[3] - r[1]) * ky)]


def restyle(name):
    s = Screen(name, '' if name == 'MOTD' else 'Menus')
    root_full = None
    for n in list(s.root.walk()):
        x, y, w, h = size(n)
        draw, style = [], 'Panel'
        if n is s.root:
            root_full = w >= 1240 and h >= 690
            draw = ['shade 170 235'] if root_full else ['back surface', 'edge strong']
        elif n.kind == 'USER':
            if n.get('DRAWCALLBACK').strip('"') not in ('', '[None]') + CUSTOM:
                style = 'Keep'
            elif h <= 3 or w <= 3:
                style, draw = 'Panel', ['back line']
            elif 'HIDDEN' in n.status and n.children:
                draw = ['back surface', 'edge strong']
            elif root_full and w >= 900 and h >= 520 and n in s.root.children:
                draw = ['back surface', 'edge line']
        elif n.kind == 'STATICTEXT':
            m = re.search(r'SIZE: (\d+)', n.get('FONT'))
            points = int(m.group(1)) if m else 10
            style = 'Text ' + ('Title' if points >= 16 and h >= 34 else 'Small' if h < 20 else 'Body')
            if 'CENTERED: 1' in n.get('STATICTEXTDATA'):
                style += ' Center'
            if h >= 42 and points < 16:
                style += ' Wrap'
        elif n.kind == 'PUSHBUTTON':
            style = 'Button'
            if n.name.startswith('ButtonMapStart'):
                style = 'Marker'
            elif n.name.startswith('ButtonAccept') and not n.text:
                style = 'Plain Picture'
            elif not n.text and n.name in GLYPHS:
                draw = [words(GLYPHS[n.name], 0, 0, w, h, 'muted Small Center')]
        elif n.kind == 'RADIOBUTTON':
            style = 'Segment'
        elif n.kind == 'CHECKBOX':
            style = 'Toggle Quiet'
            if 'NOINPUT' in n.status:       # a side's emblem and its share of victories, nothing to switch
                style = 'Plain Center'
                draw = ['image %s 0 0 %d %d' % (re.search(r'IMAGE: (\w+)', n.get('ENABLEDDRAWDATA')).group(1), h, h)]
        elif n.kind == 'SCROLLLISTBOX':
            style = 'List Rows=3'
        elif n.kind == 'TABCONTROL':
            style = 'Panel'
        else:
            style = {'ENTRYFIELD': 'Entry', 'COMBOBOX': 'Drop', 'HORZSLIDER': 'Slider', 'VERTSLIDER': 'Slider', 'PROGRESSBAR': 'Progress'}.get(n.kind, 'Panel')
        if 'Title' in style and root_full:
            x, w = x + 22, w - 22
        if style == 'Progress':
            y, h = y + h // 2 - 2, 5
        if n is s.root and root_full or n.kind == 'USER' and w >= 1240 and h >= 690:
            s.full(n, *draw)
        else:
            s.at(n, x, y, w, h, style, *draw)
    return s


for _name in NAMES:
    screen(lambda name=_name: restyle(name))


@screen
def credits():
    s = Screen('CreditsMenu')
    s.full(s.root, 'fill rail -2000 -2000 5000 5000')
    s.full('BackgroundWindow')
    s.full('WinTextDraw', style='Keep')
    return s


@screen
def duel():
    """The generals before a duel. The game shows the pieces one after another and measures them against the portraits."""
    s = Screen('ChallengeLoadScreen')
    s.full(s.root, 'fill rail -2000 -2000 5000 5000', words('VS', 540, 260, 140, 60, 'muted Number Center'), style='Panel Plain')
    s.full('ParentLoadingBar')
    s.at('ProgressLoad', 96, 688, 1088, 5, 'Progress')
    for side, x in (('Left', 96), ('Right', 764)):
        s.at('Portrait' + side, x, 80, 420, 420)
        s.at('PortraitMovie' + side, x, 80, 420, 420)
        s.at('BigNameEntry' + side, x, 24, 420, 40, 'Text Title')
        s.at('BioBirthplaceEntry' + side, x, 512, 420, 30, 'Text Strong')
        s.at('BioStrategyEntry' + side, x, 544, 420, 96, 'Text muted Top Wrap')
    s.gone('Border')
    s.rest_gone()
    return s
