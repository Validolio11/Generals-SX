# Contra_S: writes all mod files into the game folder once (no launcher hook, nothing runs before or with the game).
#
#   python Contra_S\Tools\build_all.py            build everything
#   python Contra_S\Tools\build_all.py --check    only show what would change
#
# Results (game folder):
#   !!!Contra_S.big              <- Contra_S\Gameplay                  (game changes; must match the friend's online)
#   !ContraXBeta2_Hotkeys*_Russian <- Contra_S\Language_UA[_Leikeze] (Ukrainian text in Contra's "Рос." archives, local)
#   !ContraXBeta2_Hotkeys*_English <- Contra's original (put back from the backup)
# (own hotkeys and the WASD camera were removed on 2026-12-03 at the user's request)
#   !!!Contra_S_UIScale.big      <- Contra_S\UI_Scale\base.txt x scale (bigger rank chevrons / pips; scale from the
#                                   resolution in Options.ini, height / 1080; nothing below 1.05)
#   generals.ctr                 <- TheSuperHackers' generalszh.exe (Contra_S\SuperHackers) + LAA bit (4 GB).
#                                   Contra's own exe: _Backup_Hotkeys_2026-12-02\generals.ctr, not used since 2026-12-03
#                                   (user: edit only Contra SX on TheSuperHackers; the old exe patch code is in
#                                   _Backup_Hotkeys_2026-12-02\Contra_S_removed_2026-12-03.zip, old\build_all.py)
#   Contra_Launcher.exe          <- does not check generals.ctr's MD5 (no "start anyway?" warning), window title
#                                   "Contra SX", "Рос." -> "Укр." (launcher_no_md5_check)
#   d3d8.dll, d3d9.dll, dxvk.conf <- Contra_S\DXVK (Direct3D 8 on Vulkan, local; folder renamed -> removed;
#                                    not while Contra_S\DX11.on turns the exe's own Direct3D 11 on)
# The Contra launcher copies generals.ctr to generals.exe on every launch.
# Files under the source folders ending in .txt are not packed (notes).
import os
import re
import struct
import sys

GAME = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
CS = os.path.join(GAME, 'Contra_S')
CHECK = '--check' in sys.argv
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CONTRA_CTR_MD5 = 'ee7d5e6c2d7fb66f5c27131f33da5fd3'


def log(s):
    print(s, flush=True)


def write_if_changed(path, data, what):
    if os.path.exists(path) and open(path, 'rb').read() == data:
        log('unchanged  ' + what)
        return
    log(('would write ' if CHECK else 'write      ') + what)
    if CHECK:
        return
    tmp = path + '.tmp'
    with open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, path)


def remove(path, what):
    if os.path.exists(path):
        log(('would remove ' if CHECK else 'remove     ') + what)
        if not CHECK:
            os.remove(path)


# BIGF: "BIGF", total size (LE), count (BE), header size (BE), per file offset (BE), size (BE), name\0,
# then "L225" + 4 zero bytes, then the data.
def build_big(files):
    index = 16 + sum(8 + len(n.encode('cp1252')) + 1 for n, _ in files)
    header = index + 8
    total = header + sum(len(d) for _, d in files)
    out = bytearray(b'BIGF' + struct.pack('<I', total) + struct.pack('>II', len(files), header))
    off = header
    for n, d in files:
        out += struct.pack('>II', off, len(d)) + n.encode('cp1252') + b'\0'
        off += len(d)
    out += b'L225' + b'\0' * 4
    for _, d in files:
        out += d
    return bytes(out)


def folder_files(folder):
    files = []
    for d, _, names in os.walk(folder):
        for n in sorted(names, key=str.lower):
            if n.lower().endswith('.txt'):
                continue
            p = os.path.join(d, n)
            files.append((os.path.relpath(p, folder).replace('/', '\\'), open(p, 'rb').read()))
    return files


def pack(big_name, folder):
    files = folder_files(folder) if os.path.isdir(folder) else []
    if not files:
        remove(os.path.join(GAME, big_name), big_name)
        return
    write_if_changed(os.path.join(GAME, big_name), build_big(files), '%s (%d files)' % (big_name, len(files)))


def ui_scale():
    data = os.path.join(os.path.expanduser('~'), 'Documents', 'Command and Conquer Generals Zero Hour Data')
    # While the game is closed the launcher parks the Contra settings in Options_CTR.ini and Options.ini is vanilla ZH
    # (dated 2012); while it runs Options.ini is the live one.  Take the newer file.
    found = [p for p in (os.path.join(data, n) for n in ('Options.ini', 'Options_CTR.ini')) if os.path.exists(p)]
    opts = max(found, key=os.path.getmtime) if found else os.path.join(data, 'Options.ini')
    try:
        for line in open(opts, encoding='latin-1'):
            m = re.match(r'\s*Resolution\s*=\s*(\d+)\s+(\d+)', line, re.I)
            if m:
                return max(1.0, min(4.0, int(m.group(2)) / 1080.0)), m.group(1) + 'x' + m.group(2)
    except OSError:
        pass
    return 1.0, 'unknown'


def ui_scale_big():
    scale, res = ui_scale()
    log('resolution %s -> chevron/pip scale %.3f' % (res, scale))
    base = os.path.join(CS, 'UI_Scale', 'base.txt')
    if scale <= 1.05 or not os.path.exists(base):
        remove(os.path.join(GAME, '!!!Contra_S_UIScale.big'), '!!!Contra_S_UIScale.big')
        return
    s = lambda v: int(round(int(v) * scale))
    text = open(base, encoding='latin-1').read()
    text = re.sub(r'(Texture(?:Width|Height)\s*=\s*)(\d+)', lambda m: m.group(1) + str(s(m.group(2))), text)
    text = re.sub(r'(Left|Top|Right|Bottom):(\d+)', lambda m: m.group(1) + ':' + str(s(m.group(2))), text)
    data = text.replace('\r\n', '\n').replace('\n', '\r\n').encode('ascii')
    files = [(r'Data\INI\MappedImages\HandCreated\ContraS_UIScale.ini', data)]
    write_if_changed(os.path.join(GAME, '!!!Contra_S_UIScale.big'), build_big(files), '!!!Contra_S_UIScale.big')


# ------------------------------------------------------------------ game exe = TheSuperHackers
# The Contra launcher (ZAPUSK) copies generals.ctr to generals.exe and starts it (-win -quickstart -nologo, game folder).
# generals.ctr = TheSuperHackers' generalszh.exe (community engine from EA's source, Contra_S\SuperHackers, see
# VERSION.txt) + Large Address Aware. Contra itself is pure data (its exe = ZH 1.04 + LAN port 8087), so it runs on it.
SH_DIR = os.path.join(CS, 'SuperHackers')


def superhackers_exe():
    d = bytearray(open(os.path.join(SH_DIR, 'generalszh.exe'), 'rb').read())
    d[struct.unpack_from('<I', d, 0x3C)[0] + 22] |= 0x20                     # Large Address Aware (4 GB)
    return bytes(d)


def exe():
    if not os.path.exists(os.path.join(SH_DIR, 'generalszh.exe')):
        log('Contra_S\\SuperHackers\\generalszh.exe not found - generals.ctr not changed')
    else:
        try:
            write_if_changed(os.path.join(GAME, 'generals.ctr'), superhackers_exe(),
                             'generals.ctr (TheSuperHackers generalszh.exe + 4 GB)')
        except PermissionError:
            log('           generals.ctr is in use - close the launcher and run build_all.py again')
    launcher_no_md5_check()


# Contra_Launcher.exe (LaunchBtn_Click) does
#     if (!File.Exists("generals.ctr") || CalculateMD5("generals.ctr") != "ee7d5e6c...") { "start anyway?" dialog }
# IL at file offset 0x15FA: ldstr "generals.ctr"; call CalculateMD5; ldstr "ee7d5e6c..."; call op_Inequality;
# brfalse.s +0x31. "call op_Inequality" (28 82 00 00 0A) becomes "pop; pop; ldc.i4.0; nop; nop" (26 26 16 00 00):
# the compare is always false and brfalse.s goes on to StartGenerals, so the warning never appears whatever
# generals.ctr is (a missing generals.ctr still warns). The IL stack stays balanced (2026-12-03: changing brfalse.s
# to br.s left the bool on the stack -> InvalidProgramException in LaunchBtn_Click). Five bytes; everything else is the original
# launcher _Backup_Hotkeys_2026-12-02\Contra_Launcher.exe (otherwise, e.g. after a Contra update, it is not touched).
LAUNCHER_BAK = os.path.join(GAME, '_Backup_Hotkeys_2026-12-02', 'Contra_Launcher.exe')
LAUNCHER_CALL = 0x15FA + 15                                        # call op_Inequality
LAUNCHER_NEW = bytes.fromhex('26 26 16 00 00')
# Window title (user 2026-12-03: "змінити назву лаунчера на Contra SX"): MainForm.resources "$this.Text" is a String
# resource (type code 1, 7-bit length, UTF-8) at file 0x3D023: 01 0F "Contra Launcher". The resource reader finds
# every value by its own offset, so a shorter value (length byte 09 + "Contra SX") is fine; the rest becomes spaces.
LAUNCHER_TITLE_AT, LAUNCHER_TITLE_OLD = 0x3D023, b'\x01\x0fContra Launcher'
LAUNCHER_TITLE = 'Contra SX'
# Ukrainian launcher UI (RadioFlag_UA_CheckedChanged), #US heap UTF-16, same length: RadioRU "Рос." -> "Укр." (that
# radio now gives the Ukrainian text, see language()), LanguageLabel "Мову" -> "Мова".
LAUNCHER_LABELS = [(0x1E591, 'Рос.', 'Укр.'), (0x1E6DD, 'Мову', 'Мова')]
LAUNCHER_CHECK = bytes.fromhex('72 33 0E 00 70 28 76 00 00 06 72 4D 0E 00 70 28 82 00 00 0A 2C 31')


def launcher_jit_ok(data):
    # JIT-compile LaunchBtn_Click of the changed launcher (a temporary copy): invalid IL throws InvalidProgramException
    import subprocess, tempfile
    d = tempfile.mkdtemp(prefix='contra_s_')
    exe = os.path.join(d, 'Contra_Launcher.exe')
    with open(exe, 'wb') as f:
        f.write(data)
    ps = ("try { $a=[Reflection.Assembly]::LoadFile('%s'); $m=$a.GetType('Contra.MainForm').GetMethod('LaunchBtn_Click',"
          "[Reflection.BindingFlags]'NonPublic,Public,Instance'); [Runtime.CompilerServices.RuntimeHelpers]::PrepareMethod("
          "$m.MethodHandle); $t=(New-Object Resources.ResourceManager('Contra.MainForm',$a)).GetString('$this.Text'); "
          "'JIT-OK|' + $t + '|' } catch { 'JIT-FAIL' }" % exe)
    r = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True)
    return ('JIT-OK|%s|' % LAUNCHER_TITLE) in r.stdout


def launcher_no_md5_check():
    path = os.path.join(GAME, 'Contra_Launcher.exe')
    if not os.path.exists(path) or not os.path.exists(LAUNCHER_BAK):
        log('Contra_Launcher.exe or its backup not found - launcher not changed')
        return
    bak = open(LAUNCHER_BAK, 'rb').read()
    if bak[0x15FA:0x15FA + len(LAUNCHER_CHECK)] != LAUNCHER_CHECK:
        log('launcher backup is not the known version - launcher not changed')
        return
    cur = open(path, 'rb').read()
    lit = bak.find(CONTRA_CTR_MD5.encode('utf-16le'))              # earlier builds rewrote this literal
    known = len(cur) == len(bak) and all(
        cur[i] == bak[i] or LAUNCHER_CALL <= i < LAUNCHER_CALL + 6 or lit <= i < lit + 64 or
        LAUNCHER_TITLE_AT <= i < LAUNCHER_TITLE_AT + len(LAUNCHER_TITLE_OLD) or
        any(o <= i < o + 8 for o, _, _ in LAUNCHER_LABELS) for i in range(len(bak)))
    if not known:
        log('Contra_Launcher.exe is not the known version - launcher not changed (Contra will ask "start anyway?")')
        return
    data = bytearray(bak)
    data[LAUNCHER_CALL:LAUNCHER_CALL + 5] = LAUNCHER_NEW
    if bak[LAUNCHER_TITLE_AT:LAUNCHER_TITLE_AT + len(LAUNCHER_TITLE_OLD)] == LAUNCHER_TITLE_OLD:
        t = LAUNCHER_TITLE.encode('utf-8')
        assert len(t) <= len(LAUNCHER_TITLE_OLD) - 2
        data[LAUNCHER_TITLE_AT:LAUNCHER_TITLE_AT + len(LAUNCHER_TITLE_OLD)] = (
            bytes([1, len(t)]) + t + b' ' * (len(LAUNCHER_TITLE_OLD) - 2 - len(t)))
    for o, old, new in LAUNCHER_LABELS:
        if bak[o:o + 8] == old.encode('utf-16le'):
            data[o:o + 8] = new.encode('utf-16le')
    if not CHECK and cur != bytes(data) and not launcher_jit_ok(bytes(data)):
        log('changed Contra_Launcher.exe does not pass the .NET check (JIT / title) - launcher not changed')
        return
    try:
        write_if_changed(path, bytes(data), 'Contra_Launcher.exe (no MD5 check of generals.ctr, title "%s", "Укр.")' % LAUNCHER_TITLE)
    except PermissionError:
        log('           Contra_Launcher.exe is open - close it and run build_all.py again')


# ------------------------------------------------------------------ game language = the Contra launcher's choice
# User 2026-12-03: the launcher's "Рос." radio should be Ukrainian ("змінити рус на укр"). The launcher switches
# languages by renaming its hotkey archives .ctr <-> .big, so the Ukrainian text goes INTO Contra's Russian hotkey
# archives (originals in _Backup_Hotkeys_2026-12-02), each with its own hotkey letters; the English ones are
# Contra's originals. Launcher labels "Рос."/"Мову" -> "Укр."/"Мова" (launcher_no_md5_check).
CONTRA_BAK = os.path.join(GAME, '_Backup_Hotkeys_2026-12-02')
LANG_UA = [('!ContraXBeta2_HotkeysOriginal_Russian', 'Language_UA'),
           ('!ContraXBeta2_HotkeysLeikeze_Russian', 'Language_UA_Leikeze')]
LANG_EN = ['!ContraXBeta2_HotkeysOriginal_English', '!ContraXBeta2_HotkeysLeikeze_English']


def contra_archive(base):
    # the launcher keeps an archive as .ctr (off) or .big (on, while the game runs)
    for ext in ('.ctr', '.big'):
        if os.path.exists(os.path.join(GAME, base + ext)):
            return os.path.join(GAME, base + ext)
    return None


def write_archive(path, data, what):
    try:
        write_if_changed(path, data, what)
    except PermissionError:
        log('           %s is in use - close the game / launcher and run build_all.py again' % os.path.basename(path))


def big_entries(data):
    count, p, out = struct.unpack('>I', data[8:12])[0], 16, []
    for _ in range(count):
        off, size = struct.unpack('>II', data[p:p + 8])
        end = data.index(b'\0', p + 8)
        out.append((data[p + 8:end].decode('cp1252'), data[off:off + size]))
        p = end + 1
    return out


def english_archive(data, original_hotkeys):
    """Contra's English hotkey archive + Contra SX's own labels (Tools\\build_ukrainian.py OWN_LABELS_EN) appended to
    Data\\Generals.str, the text the game uses with the launcher's "Англ.". A hotkey ' (&X)' becomes '&' before the
    first X for the standard hotkey set (that is how Contra writes it there)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from build_ukrainian import OWN_LABELS_EN
    files = big_entries(data)
    for i, (name, text) in enumerate(files):
        if name.lower() != 'data\\generals.str':
            continue
        nl = b'\r\n' if b'\r\n' in text else b'\n'
        have = set(m.lower() for m in re.findall(rb'(?m)^([A-Za-z0-9_]+:[^\s"]+)\s*$', text))
        add = b''
        for label, value in OWN_LABELS_EN:
            if label.encode('ascii').lower() in have:
                continue
            m = re.search(r' \(&(.)\)$', value)
            if m and original_hotkeys:
                k = value.find(m.group(1))
                value = value[:m.start()][:k] + '&' + value[:m.start()][k:]
            value = value.replace('\n', '\\n').replace('"', "'")
            add += nl + label.encode('ascii') + nl + b'"' + value.encode('cp1252') + b'"' + nl + b'END' + nl
        files[i] = (name, text.rstrip(b'\r\n') + nl + add)
    return build_big(files)


def language():
    for base, folder in LANG_UA:
        path, bak = contra_archive(base), os.path.join(CONTRA_BAK, base + '.ctr')
        files = folder_files(os.path.join(CS, folder))
        if not path or not os.path.exists(bak) or not files:
            log('%s or its backup / Contra_S\\%s not found - not changed' % (base, folder))
            continue
        # files: Data\English\generals.csf (+ HeaderTemplate.ini, Language.ini), paths as in the game
        write_archive(path, build_big(files), '%s (Ukrainian, Contra_S\\%s)' % (os.path.basename(path), folder))
    for base in LANG_EN:
        path, bak = contra_archive(base), os.path.join(CONTRA_BAK, base + '.ctr')
        if not path or not os.path.exists(bak):
            log(base + ' or its backup not found - not changed')
            continue
        write_archive(path, english_archive(open(bak, 'rb').read(), 'Leikeze' not in base),
                      '%s (English, Contra original + Contra SX labels)' % os.path.basename(path))
    remove(os.path.join(GAME, '!!!!Contra_S_Ukrainian.big'), '!!!!Contra_S_Ukrainian.big (now inside the Russian archives)')


# ------------------------------------------------------------------ DXVK
# DXVK (github.com/doitsujin/dxvk, x32 d3d8.dll + d3d9.dll): the game's Direct3D 8 runs on Vulkan. Local only (graphics,
# no effect on online sync). Contra_S\DXVK present -> copied into the game folder; renamed (e.g. DXVK.off) -> removed.
# The launcher's anisotropic filtering checkbox copies d3d8.enb -> d3d8.dll (ENB) only when there is no d3d8.dll or it
# is that ENB; with another d3d8.dll it writes d3d8x.dll, which DXVK does not load. The GenTool update check in the
# launcher only runs for GenTool's d3d8.dll. A d3d8.dll / d3d9.dll that is neither DXVK nor the ENB is not touched.
DXVK_DIR = os.path.join(CS, 'DXVK')
DXVK_FILES = ['d3d8.dll', 'd3d9.dll', 'dxvk.conf']
ENB_D3D8_MD5 = 'b7036b32233008279074003c4c408a1f'


# Contra SX Direct3D 11 (renderer from Zero Hour Reforged, in generals.ctr itself): on while Contra_S\DX11.on exists
# (or with -dx11). Its swap chain and DXVK's Vulkan one cannot share the game window, so DXVK is taken out meanwhile.
DX11_ON = os.path.join(CS, 'DX11.on')


def is_dxvk(path):
    data = open(path, 'rb').read()
    if path.lower().endswith('.conf'):
        return data.startswith(b'# Contra SX: DXVK')
    return b'dxvk' in data


def dxvk():
    import hashlib
    on = os.path.isdir(DXVK_DIR) and not os.path.exists(DX11_ON)
    if os.path.isdir(DXVK_DIR) and not on:
        log('           Contra_S\\DX11.on: Direct3D 11 is on, DXVK files are kept out of the game folder')
    for name in DXVK_FILES:
        dest = os.path.join(GAME, name)
        ours = os.path.exists(dest) and is_dxvk(dest)
        if not on:
            if ours:
                remove(dest, name + ' (DXVK off)')
            continue
        enb = name == 'd3d8.dll' and os.path.exists(dest) and \
            hashlib.md5(open(dest, 'rb').read()).hexdigest() == ENB_D3D8_MD5
        if os.path.exists(dest) and not ours and not enb:
            log('WARNING    %s in the game folder is not DXVK - not replaced, DXVK is not active' % name)
            continue
        try:
            write_if_changed(dest, open(os.path.join(DXVK_DIR, name), 'rb').read(), name + ' (DXVK, Vulkan)')
        except PermissionError:
            log('           %s is in use - close the game and run build_all.py again' % name)


# ------------------------------------------------------------------ checks
def stray_archives():
    # every *.big below the game folder (except Data) is loaded by the game too
    bad = []
    for d, dirs, names in os.walk(GAME):
        if d == GAME:
            dirs[:] = [x for x in dirs if x.lower() != 'data']
            continue
        bad += [os.path.join(d, n) for n in names if n.lower().endswith('.big')]
    for p in bad:
        log('WARNING    archive in a subfolder, the game loads it too: ' + os.path.relpath(p, GAME))


if __name__ == '__main__':
    pack('!!!Contra_S.big', os.path.join(CS, 'Gameplay'))
    remove(os.path.join(GAME, '!!!Contra_S_Hotkeys.big'), '!!!Contra_S_Hotkeys.big (own hotkeys removed)')
    language()
    try:
        ui_scale_big()
    except PermissionError:
        # the running game holds the archive open; the exe can still be replaced (the game runs from a copy)
        log('SKIPPED    !!!Contra_S_UIScale.big (game running) - run again after closing the game')
    exe()
    dxvk()
    stray_archives()
