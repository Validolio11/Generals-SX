# Contra SX: replays and saved games, what opens during a battle, loading, results, the duel of generals.
import re

from parts import *  # noqa: F401,F403
from network import emote


# Replays and saved games ---------------------------------------------------------------------------------------------
@screen
def replays():
    s = Screen('ReplayMenu')
    s.full(s.root, *page(PX, PY, PW, PH, hline(64, 612, 1152)))
    s.at('GadgetParent', PX, PY, PW, PH)
    s.at('#2', PX, PY, PW, PH)
    s.at('=GUI:LoadReplay', 96, 56, 800, 40, 'Text Title')
    s.at('ListboxReplayFiles', 96, 112, 1088, 484, 'List Rows=8')
    s.columns('ListboxReplayFiles', 24, 16, 29, 31)
    s.at('ButtonDeleteReplay', 96, 628, 170, 40, 'Plain')
    s.at('ButtonCopyReplay', 276, 628, 200, 40, 'Plain')
    s.at('ButtonBack', 760, 628, 180, 40, 'Button')
    s.at('ButtonLoadReplay', 952, 628, 232, 40, 'Primary')
    s.gone('Line')
    return s


@screen
def save_replay():
    s = Screen('PopupReplay')
    x, y, w, h = 320, 80, 640, 560
    s.full(s.root, *dialog(x, y, w, h, hline(x, 572, w)))
    s.at('PopupReplaySubMenu', x, y, w, h)
    s.at('MenuButtonFrame', x, 572, w, 68)
    s.at('StaticTextTitle', 344, 92, 500, 40, 'Text Title')
    s.at('ListboxGames', 344, 144, 592, 368, 'List Rows=8')
    s.at('TextEntryReplayName', 344, 526, 592, 32, 'Entry')
    s.at('ButtonBack', 584, 586, 160, 40, 'Button')
    s.at('ButtonSave', 756, 586, 180, 40, 'Primary')
    s.at('PopupReplaySaved', 460, 290, 360, 90, 'Panel', 'back surface', 'edge strong')
    s.at('StaticReplaySaved', 460, 290, 360, 90, 'Text Launch Center')
    s.gone('Line')
    return s


def saved_games(s, box, x, y, w, h, m=24):
    s.at(box, x, y, w, h, 'Panel')
    s.at('MenuButtonFrame', x, y + h - 68, w, 68)
    s.at('=GUI:SelectAGame', x + m, y + 14, 500, 40, 'Text Title', text='GUI:SaveAndLoad')
    s.at('ListboxGames', x + m, y + 66, w - 2 * m, h - 68 - 66 - 16, 'List Rows=8')
    by, right = y + h - 54, x + w - m
    s.at('ButtonDelete', x + m, by, 110, 40, 'Plain')
    s.at('ButtonBack', right - 468, by, 140, 40, 'Button')
    s.at('ButtonSave', right - 318, by, 150, 40, 'Button')
    s.at('ButtonLoad', right - 158, by, 158, 40, 'Primary')
    cx, cy = x + w // 2 - 220, y + h // 2 - 100

    def ask(parent, ok, cancel):
        node = s.at(parent, cx, cy, 440, 176, 'Panel', 'back surface', 'edge strong')
        question = next(n for n in node.children if n.kind == 'STATICTEXT')
        one_line = parent == 'SaveDescParent'
        s.at(question, cx + 24, cy + 20, 392, 30 if one_line else 76, 'Text' if one_line else 'Text Top Wrap')
        s.at(cancel, cx + 134, cy + 120, 136, 38, 'Button')
        s.at(ok, cx + 280, cy + 120, 136, 38, 'Primary')
    ask('LoadConfirmParent', 'ButtonLoadConfirm', 'ButtonLoadCancel')
    ask('OverwriteConfirmParent', 'ButtonOverwriteConfirm', 'ButtonOverwriteCancel')
    ask('SaveDescParent', 'ButtonSaveDescConfirm', 'ButtonSaveDescCancel')
    ask('DeleteConfirmParent', 'ButtonDeleteConfirm', 'ButtonDeleteCancel')
    s.at('EntryDesc', cx + 24, cy + 60, 392, 32, 'Entry')
    s.gone('line')
    return s


@screen
def save_load_in_game():
    s = Screen('PopupSaveLoad')
    x, y, w, h = 320, 80, 640, 560
    saved_games(s, s.root, x, y, w, h)
    s.at(s.root, x, y, w, h, 'Panel', 'back surface', 'edge strong', 'hline line 0 492 640')
    return s


@screen
def save_load():
    s = Screen('SaveLoad')
    s.full(s.root, *page(PX, PY, PW, PH, hline(64, 616, 1152)))
    return saved_games(s, 'SaveLoadMenu', PX, PY, PW, PH, 32)


# In the battle -------------------------------------------------------------------------------------------------------
def pause_menu(name, *rows):
    s = Screen(name, anchor='LEFT')
    s.at(s.root, 0, 0, 300, 720, 'Panel', 'shade 110', 'fill rail 0 -2000 300 5000', 'fill line 300 -2000 1 5000',
         'image ContraSXEmblem 28 30 44 44', words('Generals_SX', 84, 30, 200, 44, 'ink Brand Left'), hline(28, 646, 244))
    for i, n in enumerate(rows):
        s.at(n, 0, 104 + 42 * i, 300, 42, 'Nav')
    s.at('ButtonExit', 0, 654, 300, 42, 'Nav')
    s.rest_gone()
    return s


@screen
def quit_menu():
    return pause_menu('QuitMenu', 'ButtonReturn', 'ButtonOptions', 'ButtonSaveLoad', 'ButtonRestart')


@screen
def quit_menu_network():
    return pause_menu('QuitNoSave', 'ButtonReturn', 'ButtonOptions', 'ButtonRestart')


def message_box(name):
    # the game fits the height to the text and puts the buttons in a row (ContraSXTheme::layoutMessageBox)
    s = Screen(name)
    x, y, w, h = 400, 260, 480, 190
    s.full(s.root, 'shade 120')
    s.at('MessageBoxParent', x, y, w, h, 'Panel', 'back surface', 'edge strong')
    s.at('StaticTextTitle', x + 24, y + 18, 432, 28, 'Text Launch')
    s.at('StaticTextMessage', x + 24, y + 58, 432, 60, 'Text muted Top Wrap')
    for n in ('Ok', 'Yes', 'No', 'Cancel'):
        s.at('Button' + n, x + 316, y + 130, 130, 38, 'Primary' if n in ('Ok', 'Yes') else 'Button')
    s.rest_gone()
    return s


@screen
def message():
    return message_box('MessageBox')


@screen
def message_quit():
    return message_box('QuitMessageBox')


@screen
def popup_message():
    s = Screen('InGamePopupMessage', '')
    s.at(s.root, 260, 150, 400, 160, 'Panel', 'back surface', 'edge strong')
    s.at('StaticTextMessage', 276, 166, 368, 80, 'Text Top Wrap')
    s.at('ButtonOk', 554, 262, 90, 32, 'Primary Strong')
    return s


@screen
def chat():
    s = Screen('InGameChat', '', 'LEFT')
    s.at(s.root, 12, 440, 640, 46, 'Panel', 'back rail 235', 'edge strong')
    s.at('StaticTextChatType', 24, 448, 110, 30, 'Text Small muted')
    s.at('TextEntryChat', 136, 448, 416, 30, 'Entry')
    s.at('ButtonClear', 560, 448, 84, 30, 'Plain Center')
    return s


@screen
def replay_control():
    s = Screen('ReplayControl', '')
    s.at(s.root, 520, 440, 300, 92, 'Panel', 'back rail 235', 'edge strong')
    s.at('ButtonSlower', 532, 450, 104, 32, 'Button')
    s.at('TextReplaySpeed', 642, 450, 56, 32, 'Entry')
    s.at('ButtonFaster', 704, 450, 104, 32, 'Button')
    s.at('ButtonPause', 532, 490, 135, 32, 'Button')
    s.at('ButtonNextFrame', 673, 490, 135, 32, 'Button')
    return s


@screen
def diplomacy():
    s = Screen('Diplomacy', '')
    x, y, w, h = 250, 24, 780, 420
    s.at(s.root, x, y, w, h, 'Panel', 'back surface 245', 'edge strong', 'hline line 0 364 780', words('GUI:Players', 24, 12, 300, 40, 'ink Title Left'))
    s.at('RadioButtonInGame', 605, 40, 200, 32, 'Segment')
    s.at('RadioButtonBuddies', 806, 40, 200, 32, 'Segment')
    s.at('ButtonHide', 876, 396, 130, 38, 'Button', text='GUI:Close')
    for parent in ('SoloParent', 'BuddiesParent', 'InGameParent'):
        s.at(parent, x, 80, w, 304)
    s.at('ListboxSolo', 274, 84, 732, 296, 'List Rows=4')
    s.at('ListboxBuddies', 274, 84, 732, 130, 'List Rows=4')
    s.at('ListboxBuddyChat', 274, 222, 732, 120, 'List Rows=2')
    s.at('TextEntryChat', 274, 350, 732, 28, 'Entry')
    cols = {'StaticTextPlayer%d': (318, 200), 'StaticTextSide%d': (528, 250), 'StaticTextTeam%d': (786, 60), 'StaticTextStatus%d': (856, 150)}
    s.at('StaticTextMuteTitle', 264, 80, 50, 24, 'Text Small muted Center')
    for title in ('Player', 'Side', 'Team', 'Status'):
        cx, cw = cols['StaticText%s%%d' % title]
        s.at('StaticText%sTitle' % title, cx, 80, cw, 24, 'Text Small muted')
    for i in range(8):
        yy = 106 + 34 * i
        s.at('ButtonMute%d' % i, 278, yy + 6, 22, 22, 'Plain', 'frame strong 0 0 22 22')
        s.at('ButtonUnMute%d' % i, 278, yy + 6, 22, 22, 'Plain', 'fill bad 0 0 22 22', 'fill rail 5 9 12 4')
        for name, (cx, cw) in cols.items():
            st = 'Text Chip' if 'Player' in name else ('Text' if 'Status' in name else 'Text Own muted')
            s.at(name % i, cx, yy, cw, 34, st)
    return s


def banner(name, label, tone):
    s = Screen(name)
    s.at(s.root, 440, 120, 400, 92, 'Panel', 'back rail 235', 'bar ' + tone, words(label, 0, 0, 400, 92, 'ink Number Center'))
    s.gone(*s.root.children)
    return s


@screen
def victory():
    return banner('Victorious', 'GUI:Victory', 'accent')


@screen
def defeat():
    return banner('Defeat', 'GUI:Defeat', 'bad')


@screen
def local_defeat():
    return banner('LocalDefeat', 'GUI:Defeat', 'bad')


@screen
def observer():
    return banner('ObserverQuit', 'GUI:GameOver', 'muted')


# After and before the battle -----------------------------------------------------------------------------------------
@screen
def score():
    s = Screen('ScoreScreen')
    s.full(s.root, *page(PX, PY, PW, PH, hline(64, 612, 1152)), style='Panel Plain')      # Plain: without the picture of the army
    s.at('MainBackdrop', PX, PY, PW, 576, 'Panel', 'hline line 32 70 1088')
    cols = [('Player', 124, 220), ('UnitsBuilt', 350, 110), ('UnitsLost', 466, 110), ('UnitsDestroyed', 582, 110), ('BuildingsBuilt', 698, 110),
            ('BuildingsLost', 814, 110), ('BuildingsDestroyed', 930, 110), ('Resources', 1046, 138)]
    heads = ('StaticTextPlayerName', 'StaticTextUnitsBuilt', 'StaticTextUnitsLost', 'StaticTextUnitsDestroyed', 'StaticTextBuildingsConstructed',
             'StaticTextBuildingsLost', 'StaticTextBuildingsDestroyed', 'StaticTextSuppliesCollected')
    for key, (_, cx, cw) in zip(heads, cols):
        s.at(key, cx, 52, cw, 50, 'Text Small muted %sWrap' % ('' if cx == 124 else 'Center '))
    s.at('GadgetParent', PX, 108, PW, 276)
    for i in range(8):
        y = 110 + 34 * i
        s.at('GameWindowWinner%d' % i, 94, y + 6, 22, 22)
        for col, cx, cw in cols:
            s.at('StaticText%s%d' % (col, i), cx, y, cw, 34, 'Text Strong Chip' if cx == 124 else 'Text Own Center')
        s.at('StaticTextObserver%d' % i, 350, y, 834, 34, 'Text Own muted')
    s.at('StaticTextWarSchool', 96, 392, 1088, 28, 'Text Strong accent', hline(0, -4, 1088))
    s.at('ListboxWarschoolAdvice', 96, 422, 1088, 180, 'List Plain Rows=4')
    s.at('ListboxChatWindowScoreScreen', 96, 396, 1088, 166, 'List Rows=2')
    s.at('TextEntryChat', 96, 570, 1036, 30, 'Entry')
    emote(s, 1140, 570)
    s.at('ButtonSaveReplay', 96, 628, 200, 40, 'Plain')
    s.at('ButtonBuddy', 306, 628, 180, 40, 'Plain')
    s.at('ButtonContinue', 784, 628, 196, 40, 'Primary')
    s.at('ButtonOk', 992, 628, 192, 40, 'Button')
    # the end of a duel: the general and what he has to say
    s.at('ChallengeWinLossText', 96, 56, 1088, 50, 'Text Title')
    s.at('BigPortrait', 96, 120, 380, 380)
    s.at('GeneralRemarks', 508, 120, 676, 380, 'Text Launch Top Wrap')
    s.at('StaticTextGameSaveComplete', 500, 628, 270, 40, 'Text Small muted Right')
    s.rest_gone()
    return s


@screen
def load_network():
    s = Screen('MultiplayerLoadScreen')
    s.full(s.root, 'fill surface -2000 -2000 5000 5000', 'fill rail -2000 372 5000 2000', 'fill line -2000 372 5000 1')
    s.at('#1', PX, PY, PW, PH)
    s.at('LocalGeneralPortrait', 96, 56, 280, 280)
    s.at('LocalGeneralName', 408, 52, 440, 40, 'Text Title')
    s.at('LocalGeneralFeatures', 408, 100, 440, 240, 'Text muted Top Wrap')
    s.at('WinMapPreview', MAPX, 56, MAPW, 280, 'Keep')
    for i in range(8):
        s.at('ButtonMapStartPosition%d' % i, MAPX + 4 + 30 * i, 60, 20, 20, 'Marker')
    for title, x, w in (('Player', 96, 260), ('Side', 372, 300), ('Team', 688, 90), ('Progress', MAPX, MAPW)):
        s.at('StaticText%sTitle' % title, x, 386, w, 22, 'Text Small muted')
    for i in range(8):
        y = 412 + 33 * i
        s.at('StaticTextPlayer%d' % i, 96, y, 260, 32, 'Text Strong Chip')
        s.at('StaticTextSide%d' % i, 372, y, 300, 32, 'Text Own')
        s.at('StaticTextTeam%d' % i, 688, y, 90, 32, 'Text Own muted')
        s.at('ProgressLoad%d' % i, MAPX, y + 14, MAPW, 5, 'Progress')
    s.rest_gone()
    return s


def load_with_picture(name, bar):
    s = Screen(name)
    back = s.root.get('ENABLEDDRAWDATA')
    s.full(s.root)
    s.root.props.insert(4, ['ENABLEDDRAWDATA', back])
    s.at(bar, 96, 676, 1088, 5, 'Progress', 'fill rail -2000 -24 5000 2000')
    return s


@screen
def load_shell():
    s = load_with_picture('ShellGameLoadScreen', 'ProgressLoad')
    s.at('StaticTextLegal', 96, 686, 1088, 24, 'Text Small dim Center')
    return s


@screen
def load_mission():
    s = load_with_picture('SinglePlayerLoadScreen', 'ProgressLoad')
    s.full('ParentLoadingBar')
    s.at('ObjectivesWin', 560, 420, 624, 210, 'Panel', 'back rail 235')
    for i in range(5):
        s.at('StaticTextLine%d' % i, 576, 430 + 38 * i, 592, 36, 'Text Wrap')
    for n in list(s.root.walk()):
        if not n.done and n.name.startswith(('WindowCameo', 'StaticTextCameoText', 'WindowHead', 'WindowHiliteCameo', 'Percent')):
            r = [int(v) for v in re.findall(r'-?\d+', n.get('SCREENRECT'))]
            s.at(n, int(r[0] * 1.6), int(r[1] * 1.2), int((r[2] - r[0]) * 1.6), int((r[3] - r[1]) * 1.2),
                 'Text Small Center Wrap' if n.kind == 'STATICTEXT' else 'Panel')
    s.rest_gone()
    return s


@screen
def challenge():
    s = Screen('ChallengeMenu')
    s.full(s.root, *page(PX, PY, PW, PH, hline(64, 612, 1152)))
    s.full('GadgetParent')
    s.full('BackgroundWindow')
    s.full('Frame')
    s.full('MainBackdrop')
    s.at('=GUI:GeneralsChallenge', 96, 56, 700, 40, 'Text Title')
    for i in range(12):
        s.at('GeneralPosition%d' % i, 96 + 136 * (i % 4), 124 + 136 * (i // 4), 124, 124, 'Plain Picture')
    x = 656
    s.at('GeneralsBioParent', x, 124, 528, 476, 'Panel', 'back rail')
    s.at('BioPortrait', x + 24, 148, 220, 227)
    s.at('=GUI:Biography', x + 268, 148, 236, 28, 'Text Strong accent')
    for i, (label, entry) in enumerate((('=GUI:BioName', 'BioNameEntry'), ('=GUI:BioRank', 'BioDOBEntry'),
                                        ('=GUI:BioBranch', 'BioBirthplaceEntry'), ('=GUI:BioStrategy', 'BioStrategyEntry'))):
        y = 396 + 46 * i
        s.at(label, x + 24, y, 130, 40, 'Text Small muted')
        s.at(entry, x + 160, y, 344, 40, 'Text Wrap')
    s.at('ButtonBack', 800, 628, 180, 40, 'Button')
    s.at('ButtonPlay', 992, 628, 192, 40, 'Primary')
    s.gone('Line1')
    return s


@screen
def difficulty():
    s = Screen('DifficultySelect')
    x, y, w, h = 440, 220, 400, 280
    s.at(s.root, x, y, w, h, 'Panel', 'shade 120', 'back surface', 'edge strong')
    s.at('#1', x, y, w, h)
    s.at('=GUI:SelectDifficulty', x + 24, y + 16, 352, 36, 'Text Launch')
    for i, n in enumerate(('Easy', 'Medium', 'Hard')):
        s.at('RadioButton' + n, x + 24, y + 66 + 41 * i, 352, 40, 'Segment')
    s.at('ButtonCancel', x + 106, y + 220, 130, 38, 'Button')
    s.at('ButtonOk', x + 246, y + 220, 130, 38, 'Primary')
    return s
