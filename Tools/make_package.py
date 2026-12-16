# Contra SX: the package for a friend, Contra_S_package.zip in the game folder (paths relative to the game folder).
#     python Contra_S\Tools\build_all.py        first (archives, generals.ctr, launcher)
#     python Contra_S\Tools\make_package.py
# Normally run by build_installer.py, which puts this zip inside Contra_SX_Setup.exe.
# Contents: everything in Contra_S\ except local and developer-only files (logs, __pycache__,
# Contra_S\SuperHackers = the engine build with tools and pdb), plus the files build_all.py writes: !!!Contra_S.big,
# generals.ctr (TheSuperHackers exe + 4 GB), Contra_Launcher.exe and Contra's 4 hotkey/language archives.
# Not included: !!!Contra_S_UIScale.big (depends on the screen resolution; the installer makes it on the friend's PC).
import os
import sys
import zipfile

GAME = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PACKAGE = 'Contra_S_package.zip'
SKIP_NAMES = {'launcher.ini', 'options_swapped.flag', 'hook.log', 'layout.txt', 'check_files.txt',
              'status.txt', 'dx11pipelines.cache', 'dx11shaders.cache', 'restore_report.txt', 'restore_source.patch',
              'AI_Experience.dat', '.gitignore', 'README.md', 'LICENSE'}
SKIP_DIRS = {os.path.normpath(p) for p in (r'Contra_S\UI_Scale\current', r'Contra_S\CrashLogs', r'Contra_S\Backup',
                                           r'Contra_S\Engine_SH', r'Contra_S\SuperHackers',
                                           r'Contra_S\Profiler',
                                           r'Contra_S\Cursors', # packed directly into Data\Cursors\ below
                                           r'Contra_S\DXVK',    # DXVK: local test, not for the friend yet
                                           r'Contra_S\Backup_VanillaZH',
                                           r'Contra_S\Docs')}   # design notes (bot AI plan)
HOTKEY_ARCHIVES = ('!ContraXBeta2_HotkeysOriginal_Russian', '!ContraXBeta2_HotkeysLeikeze_Russian',
                   '!ContraXBeta2_HotkeysOriginal_English', '!ContraXBeta2_HotkeysLeikeze_English')


def package_files():
    files = []
    # UA_Chat is not shipped any more: the exe takes Cyrillic chat itself (Unicode window), and UA_Chat's keyboard hook
    # took every letter key with a Cyrillic layout, so hotkeys (Q, attack, guard ...) did not work.
    for top in ('Contra_S',):
        for d, dirs, names in os.walk(os.path.join(GAME, top)):
            rel_d = os.path.relpath(d, GAME)
            dirs[:] = [x for x in dirs if x not in ('__pycache__', '.git') and os.path.normpath(os.path.join(rel_d, x)) not in SKIP_DIRS]
            for n in sorted(names):
                if n in SKIP_NAMES or n.lower().endswith(('.log', '.tmp', '.new')):
                    continue
                files.append(os.path.join(rel_d, n))
    files += ['!!!Contra_S.big', 'generals.ctr', 'Contra_Launcher.exe']
    for base in HOTKEY_ARCHIVES:   # the launcher keeps each as .ctr (off) or .big (on); the installer keeps the friend's
        found = [base + e for e in ('.ctr', '.big') if os.path.exists(os.path.join(GAME, base + e))]
        if not found:
            raise SystemExit('not found: ' + base)
        files.append(found[0])
    for f in files:
        if not os.path.isfile(os.path.join(GAME, f)):
            raise SystemExit('not found: ' + f)
    return files


def make_package():
    files = package_files()
    cursors_dir = os.path.join(GAME, 'Contra_S', 'Cursors')
    cursor_files = []
    if os.path.isdir(cursors_dir):
        for n in sorted(os.listdir(cursors_dir)):
            if n.lower().endswith(('.ani', '.cur')):
                cursor_files.append((os.path.join(cursors_dir, n), os.path.join('Data', 'Cursors', n)))
    path = os.path.join(GAME, PACKAGE)
    with zipfile.ZipFile(path + '.new', 'w', zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(os.path.join(GAME, f), f)
        for src, arc in cursor_files:
            z.write(src, arc)
    os.replace(path + '.new', path)
    print(len(files) + len(cursor_files), 'files in', PACKAGE, '(%d cursors)' % len(cursor_files))
    return path


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    make_package()
