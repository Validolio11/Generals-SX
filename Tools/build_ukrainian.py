# Contra_S: build the Ukrainian text pack (generals.csf) from Contra's own Russian strings.
#     python Contra_S\Tools\build_ukrainian.py
#
# Source of truth is Contra X Beta 2 itself (never changed):
#   !ContraXBeta2_HotkeysOriginal_Russian  Data\English\Generals.csf   standard Contra hotkeys
#   !ContraXBeta2_HotkeysLeikeze_Russian   Data\English\Generals.csf   Leikeze hotkeys (grid layout)
# Translations: Contra_S\Tools\uk\ru_NN.json (id -> Russian text, hotkey marker removed)
#               Contra_S\Tools\uk\uk_NN.txt  ("### id" + Ukrainian text)
# A string not translated yet falls back to the older Codex translation (uk\codex_generals.csf),
# then to the Russian text, so the game never shows MISSING.
# The hotkey marker " (&X)" is always taken from the base string, so hotkeys stay exactly Contra's.
#
# Output:
#   Contra_S\Language_UA\Data\English\generals.csf          (with standard Contra hotkeys)
#   Contra_S\Language_UA_Leikeze\Data\English\generals.csf  (with Leikeze hotkeys)
# build_all.py packs the one matching the hotkey set chosen in the Contra launcher.
import glob, json, os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_worker_marker as b

S = chr(92)
CSF_NAME = 'Data' + S + 'English' + S + 'Generals.csf'
UK = os.path.join(HERE, 'uk')
MARK = re.compile(r' ?\(&.\)')
CYR = re.compile('[А-Яа-яЁёІіЇїЄєҐґ]')
FMT = re.compile(r'%[-+ #0-9.]*[hl]*[a-zA-Z%]')
# Labels of Contra SX's own controls (exe built from TheSuperHackers' source; it has English fallbacks when a label
# is missing, e.g. with the launcher's "Англ."). Windows: Contra_S\Gameplay\Window\Menus\OptionsMenu.wnd and
# LanGameOptionsMenu.wnd, SkirmishGameOptionsMenu.wnd (Tools\build_lobby_speed.py).
OWN_LABELS = [
    ('GUI:CameraHeight', 'Висота камери'),
    ('ToolTip:CameraHeight', 'Наскільки далеко можна віддалити камеру (діє одразу, і в бою)'),
    ('GUI:ContraSXGameSpeed', 'Швидкість'),
    ('TOOLTIP:ContraSXGameSpeed', 'Швидкість усієї гри для всіх гравців. Вибирає хост; у всіх має бути Contra SX'),
    ('GUI:GameSpeedNormal', 'Стандарт'),
    ('GUI:ContraSXHardRank', 'Важкий ранг'),
    ('TOOLTIP:ContraSXHardRank', 'Ранг генерала набирається в 2.1 раза довше: 840 / 2310 / 5250 / 9450 досвіду замість 400 / 1100 / 2500 / 4500. Онлайн вибирає хост'),
    ('GUI:ContraSXRematch', 'Переграти'),
    ('GUI:ContraSXRematchRequest', 'Гравець "%ls" хоче переграти'),
    ('GUI:ContraSXRematchDeclined', 'Гравець "%ls" не підтвердив переграти, гра продовжується'),
    ('GUI:ContraSXRematchWaiting', 'Запит на перегравання надіслано, очікування підтвердження...'),
    ('GUI:ContraSXRandomMap', 'Випадкова'),
    ('TOOLTIP:ContraSXRandomMap', 'Режим випадкової карти: карта прихована знаком ? і змінюється кожної гри за кількістю гравців і відкритих слотів'),
    # China Infantry General's Propaganda Center upgrade (Tools\contra_hazmat.py); G is free there in both hotkey sets
    ('UPGRADE:ContraSXChinaHazmat', 'Захисне спорядження'),
    ('CONTROLBAR:UpgradeContraSXChinaHazmat', 'Захисне спорядження (&G)'),
    ('CONTROLBAR:ToolTipUpgradeContraSXChinaHazmat', 'Видати піхоті протигази і вогнезахисні костюми:\n\n'
     '- Уся піхота отримує на 25% менше шкоди від вогню\n- і на 25% менше шкоди від хімічної зброї'),
]
# The same labels for the launcher's "Англ." (Contra's English archives: appended to Data\Generals.str by build_all.py)
OWN_LABELS_EN = [
    ('GUI:CameraHeight', 'Camera Height'),
    ('ToolTip:CameraHeight', 'How far the camera can zoom out (works at once, also in battle)'),
    ('GUI:ContraSXGameSpeed', 'Speed'),
    ('TOOLTIP:ContraSXGameSpeed', 'Speed of the whole game for all players. The host chooses; everyone needs Contra SX'),
    ('GUI:GameSpeedNormal', 'Normal'),
    ('GUI:ContraSXHardRank', 'Hard Ranks'),
    ('TOOLTIP:ContraSXHardRank', 'General ranks need 2.1x the experience: 840 / 2310 / 5250 / 9450 instead of 400 / 1100 / 2500 / 4500. Online the host chooses'),
    ('GUI:ContraSXRematch', 'Rematch'),
    ('GUI:ContraSXRematchRequest', 'Player "%ls" wants to rematch'),
    ('GUI:ContraSXRematchDeclined', 'Player "%ls" did not confirm rematch, the game continues'),
    ('GUI:ContraSXRematchWaiting', 'Rematch request sent, waiting for confirmation...'),
    ('GUI:ContraSXRandomMap', 'Random'),
    ('TOOLTIP:ContraSXRandomMap', 'Random map mode: map stays hidden (?) and changes every game for players + open slots'),
    ('UPGRADE:ContraSXChinaHazmat', 'Protective Gear'),
    ('CONTROLBAR:UpgradeContraSXChinaHazmat', 'Protective Gear (&G)'),
    ('CONTROLBAR:ToolTipUpgradeContraSXChinaHazmat', 'Gas masks and fireproof suits for the infantry:\n\n'
     '- All infantry take 25% less damage from fire\n- and 25% less damage from chemical weapons'),
]


# ------------------------------------------------------------------ CSF format
def parse_csf(d):
    assert d[:4] == b' FSC', 'not a CSF file'
    ver, nl, ns, _, lang = struct.unpack('<5I', d[4:24])
    p, labels = 24, []
    for _ in range(nl):
        cnt, ln = struct.unpack('<II', d[p + 4:p + 12]); p += 12
        name = d[p:p + ln].decode('latin1'); p += ln
        vals = []
        for _ in range(cnt):
            tag = d[p:p + 4]; n = struct.unpack('<I', d[p + 4:p + 8])[0]; p += 8
            s = bytes(~x & 0xff for x in d[p:p + 2 * n]).decode('utf-16le'); p += 2 * n
            extra = None
            if tag == b'WRTS':
                en = struct.unpack('<I', d[p:p + 4])[0]; extra = d[p + 4:p + 4 + en]; p += 4 + en
            vals.append([s, extra])
        labels.append([name, vals])
    return ver, lang, labels


def build_csf(ver, lang, labels):
    body, ns = bytearray(), 0
    for name, vals in labels:
        nb = name.encode('latin1')
        body += b' LBL' + struct.pack('<II', len(vals), len(nb)) + nb
        for s, extra in vals:
            enc = s.encode('utf-16le'); ns += 1
            body += (b'WRTS' if extra is not None else b' RTS') + struct.pack('<I', len(enc) // 2)
            body += bytes(~x & 0xff for x in enc)
            if extra is not None:
                body += struct.pack('<I', len(extra)) + extra
    return b' FSC' + struct.pack('<5I', ver, len(labels), ns, 0, lang) + bytes(body)


def from_archive(base, name):
    # Contra's ORIGINAL archives: since 2026-12-03 build_all.py writes the Ukrainian text into the game folder's
    # Russian hotkey archives, so the originals are read from the backup first.
    for path in [os.path.join(b.GAME, '_Backup_Hotkeys_2026-12-02', base + '.ctr')] + [
            os.path.join(b.GAME, base + ext) for ext in ('.big', '.ctr')]:
        if os.path.exists(path):
            for n, o, s in b.entries(path):
                if n.lower() == name.lower():
                    with open(path, 'rb') as h:
                        h.seek(o)
                        return h.read(s)
    raise SystemExit('not found: ' + base + ' ' + name)


# ------------------------------------------------------------------ translations
def load_translations():
    tr, bad = {}, 0
    for jf in sorted(glob.glob(os.path.join(UK, 'ru_*.json'))):
        src = {e['id']: e['ru'] for e in json.load(open(jf, encoding='utf-8'))}
        tf = jf.replace('ru_', 'uk_').replace('.json', '.txt')
        if not os.path.exists(tf):
            continue
        text = open(tf, encoding='utf-8').read().replace('\r\n', '\n')
        for block in re.split(r'^### ', text, flags=re.M)[1:]:
            head, _, body = block.partition('\n')
            i = int(head.strip())
            body = body[:-1] if body.endswith('\n') else body
            ru = src.get(i)
            if ru is None:
                print('unknown id', i, 'in', os.path.basename(tf)); bad += 1; continue
            if sorted(FMT.findall(ru)) != sorted(FMT.findall(body)):
                print('format codes differ, id', i, os.path.basename(tf), FMT.findall(ru), FMT.findall(body)); bad += 1
            tr[ru] = body
    return tr, bad


def translate(base_labels, tr, codex):
    out, stats = [], {'uk': 0, 'codex': 0, 'ru': 0, 'other': 0}
    for name, vals in base_labels:
        new_vals = []
        for s, extra in vals:
            m = MARK.search(s)
            key = MARK.sub('', s)
            mark = m.group(0) if m else ''
            if not CYR.search(key):
                new_vals.append([s, extra]); stats['other'] += 1; continue
            if key in tr:
                new_vals.append([tr[key] + mark, extra]); stats['uk'] += 1
            elif name.lower() in codex:
                new_vals.append([MARK.sub('', codex[name.lower()]) + mark, extra]); stats['codex'] += 1
            else:
                new_vals.append([s, extra]); stats['ru'] += 1
        out.append([name, new_vals])
    return out, stats


def main():
    tr, bad = load_translations()
    ver, lang, std = parse_csf(from_archive('!ContraXBeta2_HotkeysOriginal_Russian', CSF_NAME))
    codex_path = os.path.join(UK, 'codex_generals.csf')
    codex = {}
    if os.path.exists(codex_path):
        for name, vals in parse_csf(open(codex_path, 'rb').read())[2]:
            if vals and CYR.search(vals[0][0]):
                codex[name.lower()] = vals[0][0]
    targets = [('Language_UA', std)]
    targets.append(('Language_UA_Leikeze', parse_csf(from_archive('!ContraXBeta2_HotkeysLeikeze_Russian', CSF_NAME))[2]))
    for folder, base in targets:
        labels, stats = translate(base, tr, codex)
        # labels the Contra base lacks but the old pack had (vanilla-only strings) stay available
        have = set(n.lower() for n, _ in labels)
        extra = [[n, [[t, None]]] for n, t in sorted(codex.items()) if n not in have]
        own = dict((n.lower(), t) for n, t in OWN_LABELS)
        labels = [l for l in labels if l[0].lower() not in own]
        extra = [l for l in extra if l[0].lower() not in own] + [[n, [[t, None]]] for n, t in OWN_LABELS]
        data = build_csf(ver, lang, labels + extra)
        path = os.path.join(b.GAME, 'Contra_S', folder, 'Data', 'English', 'generals.csf')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(data)
        for extra_file in ('HeaderTemplate.ini', 'Language.ini'):    # same for both variants
            src = os.path.join(b.GAME, 'Contra_S', 'Language_UA', 'Data', 'English', extra_file)
            dst = os.path.join(os.path.dirname(path), extra_file)
            if src != dst and os.path.exists(src):
                with open(src, 'rb') as fi, open(dst, 'wb') as fo:
                    fo.write(fi.read())
        print('%-22s %s  + %d old-only labels' % (folder, stats, len(extra)))
    print('translations loaded:', len(tr), ' problems:', bad)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
