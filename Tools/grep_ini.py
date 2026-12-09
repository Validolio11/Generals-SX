# Search the INI files Contra actually uses (first archive wins, same order as the game). Read-only.
#     python Contra_S\Tools\grep_ini.py "RegexPattern"
# Prints: archive path inside the game, line number, line.
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_worker_marker import effective_ini, read

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    pat = re.compile(sys.argv[1], re.I)
    for k, rec in sorted(effective_ini().items()):
        for i, line in enumerate(read(rec).splitlines()):
            if pat.search(line):
                print(rec[1], i + 1, line.rstrip()[:160])
