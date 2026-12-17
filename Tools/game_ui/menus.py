# Contra SX: main menu, skirmish, options.
from parts import *  # noqa: F401,F403


# Main menu -----------------------------------------------------------------------------------------------------------
@screen
def main_menu():
    s = Screen('MainMenu', anchor='LEFT')
    s.full(s.root, 'fill rail 0 -2000 300 5000', 'fill line 300 -2000 1 5000', 'image ContraSXEmblem 28 30 44 44',
           words('Generals_SX', 84, 30, 200, 44, 'ink Brand Left'))
    s.gone('MainMenuRuler', 'ShellMenuScheme', 'GreenDot', 'WinGrowMarker', 'Logo', 'ButtonGetMapPack', 'ButtonGetUpdate')
    for side in ('Training', 'Skirmish', 'US', 'GLA', 'China'):
        s.gone(*['WinFaction' + side + size for size in ('', 'Small', 'Medium')])
    for side in ('USA', 'GLA', 'China'):
        s.gone('Button%sRecentSave' % side, 'Button%sLoadGame' % side)

    NAV_ICONS = {
        'ButtonSinglePlayer': 'ContraSXNavSingle',
        'ButtonMultiplayer': 'ContraSXNavMulti',
        'ButtonLoadReplay': 'ContraSXNavLoad',
        'ButtonOptions': 'ContraSXNavOptions',
        'ButtonWorldBuilder': 'ContraSXNavMap',
        'ButtonCredits': 'ContraSXNavCredits',
        'ButtonExit': 'ContraSXNavExit',
        'ButtonSkirmish': 'ContraSXNavSkirmish',
        'ButtonChallenge': 'ContraSXNavChallenge',
        'ButtonNetwork': 'ContraSXNavLan',
        'ButtonOnline': 'ContraSXNavOnline',
        'ButtonLoadGame': 'ContraSXNavLoad',
        'ButtonReplay': 'ContraSXNavReplay',
        'ButtonEasy': 'ContraSXNavEasy',
        'ButtonMedium': 'ContraSXNavMedium',
        'ButtonHard': 'ContraSXNavHard',
        'ButtonSingleBack': 'ContraSXNavBack',
        'ButtonMultiBack': 'ContraSXNavBack',
        'ButtonLoadReplayBack': 'ContraSXNavBack',
        'ButtonDiffBack': 'ContraSXNavBack',
    }

    def nav(name, y):
        icon = NAV_ICONS.get(name)
        decor = ['image %s 28 12 18 18' % icon] if icon else []
        s.at(name, 0, y, 300, 42, 'Nav', *decor)

    def group(border, inner, title, *rows):
        top = 104 if title is None else 152
        draw = [] if title is None else [words(title, 28, 104, 244, 36, 'ink Launch Left'), hline(28, 144, 244)]
        s.at(border, 0, 96, 300, 624, 'Panel')
        s.at(inner, 0, 96, 300, 624, 'Panel', *[shift(d, 0, -96) for d in draw])
        for i, name in enumerate(rows):
            nav(name, top + 42 * i)
        return top + 42 * len(rows)

    group('MapBorder2', 'EarthMap2', None, 'ButtonSinglePlayer', 'ButtonMultiplayer', 'ButtonLoadReplay', 'ButtonOptions',
          'ButtonWorldBuilder', 'ButtonCredits')
    s.at('EarthMap2', 0, 96, 300, 624, 'Panel', hline(28, 646 - 96, 244))
    nav('ButtonExit', 654)
    end = group('MapBorder', 'EarthMap', 'GUI:SinglePlayer', 'ButtonSkirmish', 'ButtonChallenge')
    nav('ButtonSingleBack', end)
    s.gone('ButtonUSA', 'ButtonGLA', 'ButtonChina')     # no campaigns in Contra
    end = group('MapBorder1', 'EarthMap1', 'GUI:Multiplayer', 'ButtonNetwork', 'ButtonOnline')
    nav('ButtonMultiBack', end)
    end = group('MapBorder3', 'EarthMap3', 'GUI:ReplayMenu', 'ButtonLoadGame', 'ButtonReplay')
    nav('ButtonLoadReplayBack', end)
    end = group('MapBorder4', 'EarthMap4', 'GUI:SelectDifficulty', 'ButtonEasy', 'ButtonMedium', 'ButtonHard')
    nav('ButtonDiffBack', end)
    s.gone('StaticTextSelectDifficulty')
    s.at('DifficultyInfoBorder', 28, 340, 244, 1, 'Panel', 'hline line 0 0 244')
    s.at('StaticTextDifficultyInfoHeader', 28, 352, 244, 24, 'Text Strong')
    s.at('StaticTextDifficultyInfo', 28, 380, 244, 330, 'Text Small muted Top Wrap')
    return s


@screen
def skirmish():
    s = Screen('SkirmishGameOptionsMenu')
    s.full(s.root, *page(PX, PY, PW, PH, hline(96, 404, 768), hline(96, 486, 1088), hline(64, 612, 1152)))
    s.at('SubParent', PX, PY, PW, PH)
    s.at('StaticTextTitle', 96, 52, 700, 40, 'Text Title')
    s.gone('#4' if not s.find('#4').name else 'Line')
    lobby_table(s, 'TextEntryPlayerName', 'ComboBoxPlayer%d')
    lobby_map(s)
    # rules
    s.at('=GUI:StartingMoney', 96, 410, 200, 34, 'Text')
    s.at('ComboBoxStartingCash', 324, 412, 140, 30, 'Drop')
    s.at('StaticTextBattleHonors1', 96, 446, 200, 34, 'Text')
    s.at('SliderGameSpeed', 324, 446, 100, 34, 'Slider')
    s.at('StaticTextGameSpeed', 424, 446, 40, 34, 'Text Right')
    s.at('CheckboxLimitSuperweapons', 500, 410, 364, 34, 'Toggle')
    s.at('CheckboxContraSXHardRank', 500, 446, 176, 34, 'Toggle')
    s.at('CheckboxContraSXControlPoints', 684, 446, 180, 34, 'Toggle')
    # the player's record: one line of numbers, the honours at its right
    for i, n in enumerate(('Wins', 'Losses', 'Streak', 'BestStreak')):
        x, y = 96 + 200 * (i % 2), 498 + 52 * (i // 2)
        s.at('StaticText%s' % n, x, y + 20, 190, 20, 'Text Small muted')
        s.at('StaticText%sValue' % n, x, y, 190, 22, 'Text Strong')
    s.at('ListboxInfo', 500, 490, 684, 120, 'List Plain')
    s.at('ButtonReset', 96, 628, 220, 40, 'Plain')
    s.at('ButtonBack', 800, 628, 180, 40, 'Button')
    s.at('ButtonStart', 992, 628, 192, 40, 'Primary')
    for n in list(s.root.walk()):
        if not n.done and n.kind == 'USER':
            s.at(n, 96, 490, 1088, 120) if n.children else s.gone(n)
    return s


@screen
def skirmish_map():
    s = Screen('SkirmishMapSelectMenu')
    return map_select(s)


# Options -------------------------------------------------------------------------------------------------------------
@screen
def options():
    s = Screen('OptionsMenu')
    x, y, w, h = 160, 40, 960, 640
    a, b = 192, 656                 # two columns of rows, 432 wide
    rules = []

    def head(text, col, top):
        rules.append(hline(col, top + 30, 432))
        return text

    def row(col, top, label, control, style, name_style='Text'):     # the line under a row goes away with the row
        if label:
            s.at(label, col, top, 220, 36, name_style, hline(0, 36, 432))
        if style.startswith('Slider'):
            s.at(control, col + 232, top, 148, 36, style)
        elif style == 'Toggle':
            s.at(control, col, top, 432, 36, style, hline(0, 36, 432))
        else:
            s.at(control, col + 232, top + 3, 200, 30, style)

    s.at('=GUI:DisplayOptions', a, 104, 432, 28, 'Text Strong accent')
    head('', a, 104)
    row(a, 136, 'ResolutionLabel', 'ComboBoxResolution', 'Drop')
    row(a, 173, 'DetailLabel', 'ComboBoxDetail', 'Drop')
    row(a, 210, 'GammaLabel', 'SliderGamma', 'Slider Value')
    s.at('=GUI:AudioOptions', a, 268, 432, 28, 'Text Strong accent')
    head('', a, 268)
    row(a, 300, 'MusicVolumeLabel', 'SliderMusicVolume', 'Slider Value')
    row(a, 337, 'SFXVolumeLabel', 'SliderSFXVolume', 'Slider Value')
    row(a, 374, 'VoiceVolumeLabel', 'SliderVoiceVolume', 'Slider Value')
    s.at('=GUI:ControlOptions', b, 104, 432, 28, 'Text Strong accent')
    head('', b, 104)
    row(b, 136, None, 'CheckAlternateMouse', 'Toggle')
    row(b, 173, None, 'Retaliation', 'Toggle')
    row(b, 210, None, 'CheckDoubleClickAttackMove', 'Toggle')
    row(b, 247, 'ScrollSpeedLabel', 'SliderScrollSpeed', 'Slider Value')
    row(b, 284, 'CameraHeightLabel', 'SliderCameraHeight', 'Slider Value')
    s.at('=GUI:NetworkOptions', b, 342, 432, 28, 'Text Strong accent')
    head('', b, 342)
    row(b, 374, 'StaticTextOnlineIpAddresses', 'ComboBoxOnlineIP', 'Drop')
    row(b, 411, 'StaticTextLANIpAddresses', 'ComboBoxIP', 'Drop')
    row(b, 448, 'StaticTextFirewallPortOverride', 'TextEntryFirewallPortOverride', 'Entry')
    s.at('ButtonFirewallRefresh', b + 232, 490, 200, 30, 'Button')
    row(b, 526, 'StaticTextHTTPProxy', 'TextEntryHTTPProxy', 'Entry')
    row(b, 563, None, 'CheckSendDelay', 'Toggle')
    s.gone('LabelVersion')

    s.full(s.root, 'shade 170', *page(x, y, w, h, hline(160, 612, 960)))    # denser: the words of the pause menu are under it
    s.at('OptionsMenuParent', x, y, w, h)
    s.at('OptionsMenuParentOld', x, y, w, h, 'Panel', *[shift(r, -x, -y) for r in rules])
    s.at('=GUI:Options', a, 56, 600, 40, 'Text Title')
    for n in ('NetworkParent', 'VideoParent', 'ScrollParent', 'AudioParent'):
        s.at(n, x, y, w, 568)
    s.at('ButtonDefaults', a, 626, 200, 40, 'Plain')
    s.at('ButtonBack', 704, 626, 180, 40, 'Button')
    s.at('ButtonAccept', 896, 626, 192, 40, 'Primary')

    # more picture options: the same page with its own content
    adv = []

    def toggle(col, top, name):
        adv.append(hline(col - x, top + 36 - y, 432))
        s.at(name, col, top, 432, 36, 'Toggle')
    for i, n in enumerate(('Check3DShadows', 'Check2DShadows', 'CheckCloudShadows', 'CheckGroundLighting', 'CheckSmoothWater')):
        toggle(a, 112 + 37 * i, n)
    for i, n in enumerate(('CheckBehindBuilding', 'CheckShowProps', 'CheckExtraAnimations', 'CheckNoDynamicLOD', 'CheckHeatEffects', 'CheckUnlockFPS')):
        toggle(b, 112 + 37 * i, n)
    s.at('LowResWin', a, 360, 432, 110)
    s.at('=GUI:LowResSlider', a, 360, 432, 36, 'Text')
    s.at('LowResSlider', a, 396, 432, 36, 'Slider')
    s.at('=GUI:LowResFaster', a, 432, 216, 34, 'Text Small muted Top Wrap')
    s.at('=GUI:HighResSlower', a + 216, 432, 216, 34, 'Text Small muted Top Right Wrap')
    s.at('ParticleCapWin', b, 360, 432, 110)
    s.at('=GUI:ParticleCap', b, 360, 432, 36, 'Text')
    s.at('ParticleCapSlider', b, 396, 432, 36, 'Slider')
    s.at('=GUI:LessParticlesFaster', b, 432, 216, 34, 'Text Small muted Top Wrap')
    s.at('=GUI:MoreParticlesSlower', b + 216, 432, 216, 34, 'Text Small muted Top Right Wrap')
    s.at('=GUI:AdvanceDisplayOptions', a, 56, 600, 40, 'Text Title')
    s.gone('=GUI:AdvancedOptionsToggleOnOff')
    s.at('ButtonAdvanceBack', 704, 626, 180, 40, 'Button')
    s.at('ButtonAdvanceAccept', 896, 626, 192, 40, 'Primary')
    node = s.find('WinAdvancedDisplayOptions')
    s.at(node, x, y, w, h, 'Panel', 'fill surface 0 0 960 640', 'frame line 0 0 960 640', 'hline line 0 572 960', *adv)
    for n in list(node.walk()):
        if not n.done:
            s.at(n, x, y, w, 568) if n.children else s.gone(n)
    for n in list(s.root.walk()):
        if not n.done:
            s.gone(n)
    return s
