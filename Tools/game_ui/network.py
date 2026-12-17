# Contra SX: the local network lobby, the game room, connecting.
from parts import *  # noqa: F401,F403


def emote(s, x, y):
    s.at('ButtonEmote', x, y, 44, 30, 'Button', words('/me', 0, 0, 44, 30, 'muted Small Center'))


@screen
def lan_lobby():
    s = Screen('LanLobbyMenu')
    s.full(s.root, *page(PX, PY, PW, PH, hline(64, 612, 1152)))
    s.at('GadgetParent', PX, PY, PW, PH)
    s.at('=GUI:LANLobby', 96, 56, 800, 40, 'Text Title')
    s.at('Clock', 1064, 56, 120, 40, 'Keep Body muted')
    s.at('=GUI:PlayerName', 96, 108, 96, 30, 'Text')
    s.at('TextEntryPlayerName', 196, 108, 200, 30, 'Entry')
    s.at('ButtonClear', 404, 108, 76, 30, 'Plain Center')
    s.at('=GUI:Games', 96, 150, 360, 24, 'Text Small muted')
    s.at('ListboxGames', 96, 176, 360, 424, 'List Rows=8')
    s.at('=GUI:GameInfo', 480, 150, 340, 24, 'Text Small muted', text='GUI:ContraSXLanStats')
    s.at('StaticTextGameInfo', 492, 186, 316, 176, 'Text Top Wrap', 'fill rail -12 -10 340 196')
    s.at('=GUI:Players', 844, 150, 340, 24, 'Text Small muted')
    s.at('ListboxPlayers', 844, 176, 340, 196, 'List Rows=6')
    s.at('ListboxChatWindowLanLobby', 480, 384, 704, 178, 'List Rows=2')
    s.at('TextEntryChat', 480, 570, 652, 30, 'Entry')
    emote(s, 1140, 570)
    s.at('ButtonBack', 96, 628, 180, 40, 'Button')
    s.at('ButtonDirectConnect', 608, 628, 180, 40, 'Button')
    s.at('ButtonJoin', 800, 628, 180, 40, 'Button')
    s.at('ButtonHost', 992, 628, 192, 40, 'Primary')
    s.gone('Line')
    return s


@screen
def lan_game():
    s = Screen('LanGameOptionsMenu')
    s.full(s.root, *page(PX, PY, PW, PH, hline(96, 404, 768), hline(96, 486, 768), hline(64, 612, 1152)))
    s.at('GadgetParent', PX, PY, PW, PH)
    s.at('StaticTextTitle', 96, 52, 700, 40, 'Text Title')
    s.at('Clock', 1064, 52, 120, 40, 'Keep Body muted')
    lobby_table(s, 'ComboBoxPlayer0', 'ComboBoxPlayer%d')
    lobby_map(s)
    s.at('=GUI:StartingMoney', 96, 410, 200, 34, 'Text')
    s.at('ComboBoxStartingCash', 324, 412, 140, 30, 'Drop')
    s.at('StaticTextGameSpeed', 96, 446, 200, 34, 'Text')
    s.at('ComboBoxGameSpeed', 324, 448, 140, 30, 'Drop')
    s.at('CheckboxLimitSuperweapons', 500, 410, 364, 34, 'Toggle')
    s.at('CheckboxContraSXHardRank', 500, 446, 176, 34, 'Toggle')
    s.at('CheckboxContraSXControlPoints', 684, 446, 180, 34, 'Toggle')
    s.at('ListboxChatWindowLanGame', 96, 492, 768, 78, 'List Rows=2')
    s.at('TextEntryChat', 96, 576, 716, 30, 'Entry')
    emote(s, 820, 576)
    s.gone('StaticNoticeHeader')
    s.at('NoticeBorder', MAPX, 420, MAPW, 1, 'Panel', 'hline line 0 0 288')
    s.at('StaticNoticeText', MAPX, 428, MAPW, 180, 'Text Small muted Top Wrap')
    s.at('ButtonBack', 800, 628, 180, 40, 'Button')
    s.at('ButtonStart', 992, 628, 192, 40, 'Primary')
    s.rest_gone()
    return s


@screen
def lan_map():
    return map_select(Screen('LanMapSelectMenu'))


@screen
def direct_connect():
    s = Screen('NetworkDirectConnect')
    x, y, w, h = 400, 190, 480, 340
    s.full(s.root, *dialog(x, y, w, h, hline(x, y + 268, w)))
    s.at('GadgetParent', x, y, w, h)
    s.at('#2', x, y, w, h)
    s.at('StaticWindowLabel', 424, 206, 400, 40, 'Text Title')
    s.at('StaticPlayerNameDescription', 424, 264, 180, 30, 'Text')
    s.at('EditPlayerName', 616, 264, 240, 30, 'Entry')
    s.at('StaticLocalIPDescription', 424, 308, 180, 30, 'Text')
    s.at('StaticLocalIP', 616, 308, 240, 30, 'Text Strong')
    s.at('StaticRemoteIPDescription', 424, 352, 180, 30, 'Text')
    s.at('ComboboxRemoteIP', 616, 352, 240, 30, 'Drop')
    s.at('ButtonBack', 424, 474, 130, 40, 'Button')
    s.at('ButtonHost', 562, 474, 142, 40, 'Button')
    s.at('ButtonJoin', 714, 474, 142, 40, 'Primary')
    s.gone('Line')
    return s


@screen
def connections():
    s = Screen('EstablishConnectionsScreen')
    x, y, w, h = 360, 150, 560, 420
    s.full(s.root, 'shade 255', *dialog(x, y, w, h, hline(x, y + 64, w)))
    s.at('StaticWindowTitle', 384, 162, 512, 40, 'Text Launch')
    s.at('#3', x, 214, w, 290)
    for i in range(1, 8):
        s.at('StaticPlayer%dName' % i, 384, 188 + 38 * i, 250, 36, 'Text')
        s.at('StaticPlayer%dStatus' % i, 640, 188 + 38 * i, 256, 36, 'Text muted Right')
    s.at('ButtonQuit', 756, 514, 140, 40, 'Button')
    return s


@screen
def map_transfer():
    s = Screen('MapTransferScreen')
    s.full(s.root, 'fill rail -2000 -2000 5000 5000', *page(PX, PY, PW, PH, hline(64, 100, 1152)))
    s.at('=GUI:Loading', 96, 48, 600, 40, 'Text Title')
    s.at('#1', PX, PY, PW, PH)
    s.at('StaticTextCurrentFile', 96, 112, 1088, 30, 'Text muted')
    s.at('ParentPlayerNameColumn', 96, 150, 400, 400)
    s.at('ParentProgressColumn', 500, 150, 344, 400)
    s.at('ParentProgressStatusColumn', 850, 150, 334, 400)
    s.at('StaticTextPlayerTitle', 96, 154, 380, 24, 'Text Small muted')
    s.at('StaticTextProgressTitle', 500, 154, 320, 24, 'Text Small muted')
    s.at('StaticTextProgressTextTitle', 860, 154, 320, 24, 'Text Small muted')
    for i in range(8):
        y = 184 + 36 * i
        s.at('StaticTextPlayer%d' % i, 96, y, 380, 34, 'Text Chip')
        s.at('ProgressLoad%d' % i, 500, y + 15, 320, 5, 'Progress')
        s.at('StaticTextProgress%d' % i, 860, y, 324, 34, 'Text Own muted')
    s.at('BlackBox', 500, 490, 344, 50)
    s.at('StaticTextWarningTextTitle', 500, 490, 344, 50, 'Text Small muted Top Wrap')
    s.at('StaticTextTimeout', 96, 628, 1088, 40, 'Text Right')
    s.gone('Line')
    return s


@screen
def disconnect():
    s = Screen('DisconnectScreen')
    s.at(s.root, 240, 60, 800, 600, 'Panel', 'back surface', 'edge strong', 'hline line 0 528 800')
    s.at('=GUI:InternetDisconnectionMenuHeaderCaps', 264, 72, 600, 40, 'Text Title')
    for i in range(1, 8):
        y = 86 + 34 * i
        s.at('StaticPlayer%dVotes' % i, 376, y, 40, 28, 'Text Center')
        s.at('StaticPlayer%dName' % i, 432, y, 220, 28, 'Text')
        s.at('StaticPlayer%dTimeout' % i, 660, y, 90, 28, 'Text muted Right')
    votes = [n for n in s.root.walk() if n.kind == 'PUSHBUTTON' and n.name != 'ButtonQuitGame']
    for i, n in enumerate(votes):
        s.at(n, 264, 120 + 34 * i, 100, 28, 'Button Small')
    s.at('StaticPacketRouterTimeoutLabel', 780, 120, 236, 60, 'Text Small muted Top Wrap')
    s.at('StaticPacketRouterTimeout', 780, 180, 236, 40, 'Text Title')
    s.at('ListboxTextDisplay', 264, 366, 752, 170, 'List Rows=2')
    s.at('TextEntry', 264, 546, 752, 30, 'Entry')
    s.at('ButtonQuitGame', 856, 604, 160, 40, 'Button')
    s.gone('Line')
    return s


@screen
def mismatch():
    s = Screen('CRCMismatch')
    s.at(s.root, 360, 24, 560, 220, 'Panel', 'back surface 245', 'edge bad')
    s.at('=GUI:CRCMismatch', 384, 40, 512, 190, 'Text Small Top Wrap')
    return s
