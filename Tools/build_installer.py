# Contra SX: the installer for a friend, Contra_SX_Setup.exe in the game folder (one file to send).
#     python Contra_S\Tools\build_all.py          first
#     python Contra_S\Tools\build_installer.py
# Steps: Contra_S_package.zip (make_package.py) -> checksum of the game logic files (Tools\check_files.ps1, the same
# "ЗАГАЛЬНЕ ЧИСЛО" the friend's Contra_S\Check_Files.bat shows after installing) -> C# installer
# (Tools\Installer\ContraSX_Setup.cs) compiled with the .NET Framework csc.exe, the zip and version.txt inside.
import datetime
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_package import GAME, make_package

CSC = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), r'Microsoft.NET\Framework64\v4.0.30319\csc.exe')
SRC = os.path.join(HERE, 'Installer')
OUT = os.path.join(GAME, 'Contra_SX_Setup.exe')


def check_number():
    subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(HERE, 'check_files.ps1')],
                   check=True, capture_output=True)
    text = open(os.path.join(GAME, 'Contra_S', 'check_files.txt'), encoding='utf-8-sig').read()
    return re.search(r'ЗАГАЛЬНЕ ЧИСЛО:\s*(\S+)', text).group(1)


def main():
    package = make_package()
    number = check_number()
    ver_path = os.path.join(GAME, 'Contra_S', 'version.txt')
    mod_ver = open(ver_path, encoding='utf-8').read().strip() if os.path.exists(ver_path) else '1.0'
    version = 'v%s, збірка %s, загальне число %s' % (mod_ver, datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), number)
    with tempfile.TemporaryDirectory() as tmp:
        ver = os.path.join(tmp, 'version.txt')
        with open(ver, 'w', encoding='utf-8') as f:
            f.write(version)
        cmd = [CSC, '-nologo', '-codepage:65001', '-platform:anycpu', '-target:winexe', '-optimize',
               '-win32manifest:' + os.path.join(SRC, 'ContraSX_Setup.manifest'),
               '-win32icon:' + os.path.join(GAME, 'ContraInstallIco.ico'),
               '-r:System.Windows.Forms.dll', '-r:System.Drawing.dll', '-r:System.IO.Compression.dll',
               '-r:System.IO.Compression.FileSystem.dll', '-r:Microsoft.CSharp.dll', '-r:System.Core.dll',
               '-resource:%s,package.zip' % package, '-resource:%s,version.txt' % ver,
               '-out:' + OUT + '.new', os.path.join(SRC, 'ContraSX_Setup.cs')]
        r = subprocess.run(cmd, capture_output=True)
        out = (r.stdout + r.stderr).decode('cp866', 'replace').strip()
        if r.returncode:
            raise SystemExit('csc failed:\n' + out)
        if out:
            print(out)
    os.replace(OUT + '.new', OUT)
    print('Contra_SX_Setup.exe: %.1f MB, %s' % (os.path.getsize(OUT) / 1048576.0, version))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
