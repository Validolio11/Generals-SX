# Minimal minidump reader for game crashes (GenTool CrashMZ/CrashFZ-*.dmp, Windows *.dmp).
# Prints the exception, the module it happened in, and return addresses found on the crashing
# thread's stack that point into loaded modules (a rough call stack).
# Addresses in the game exe get function names and source lines when the exe's build is kept:
# Contra_SX_Source\builds\<date>_<PE stamp> (install_build.py keeps every build) or Contra_S\SuperHackers.
#
#   python Contra_S\Tools\crash_dump.py "%USERPROFILE%\Documents\Command and Conquer Generals Zero Hour Data\CrashDumps\CrashMZ-....dmp"
#   python Contra_S\Tools\crash_dump.py            (all dumps in that folder, newest first)

import glob, os, struct, sys


def u32(b, o): return struct.unpack_from('<I', b, o)[0]
def u64(b, o): return struct.unpack_from('<Q', b, o)[0]


def read_string(b, rva):
    n = u32(b, rva)
    return b[rva + 4:rva + 4 + n].decode('utf-16le', 'replace')


def parse(path):
    b = open(path, 'rb').read()
    if b[:4] != b'MDMP':
        return None
    nstreams, dir_rva = u32(b, 8), u32(b, 12)
    streams = {}
    for i in range(nstreams):
        t, size, rva = struct.unpack_from('<III', b, dir_rva + 12 * i)
        streams.setdefault(t, (size, rva))
    r = {'path': path, 'modules': [], 'memory': [], 'bytes': b}
    if 4 in streams:                                   # ModuleListStream
        _, rva = streams[4]
        for i in range(u32(b, rva)):
            o = rva + 4 + 108 * i
            base, size = u64(b, o), u32(b, o + 8)
            r['modules'].append((base, size, os.path.basename(read_string(b, u32(b, o + 20))), u32(b, o + 16)))
    if 5 in streams:                                   # MemoryListStream
        _, rva = streams[5]
        for i in range(u32(b, rva)):
            start, size, mrva = struct.unpack_from('<QII', b, rva + 4 + 16 * i)
            r['memory'].append((start, size, mrva))
    if 9 in streams:                                   # Memory64ListStream (full dumps)
        _, rva = streams[9]
        n, cur = u64(b, rva), u64(b, rva + 8)
        for i in range(n):
            start, size = struct.unpack_from('<QQ', b, rva + 16 + 16 * i)
            r['memory'].append((start, size, cur))
            cur += size
    if 6 in streams:                                   # ExceptionStream
        _, rva = streams[6]
        tid = u32(b, rva)
        code = u32(b, rva + 8)
        addr = u64(b, rva + 24)
        nparams = u32(b, rva + 32)
        params = [u64(b, rva + 40 + 8 * k) for k in range(min(nparams, 15))]
        ctx_size, ctx_rva = struct.unpack_from('<II', b, rva + 8 + 152)
        r['exc'] = (tid, code, addr, params)
        if ctx_size >= 0xCC:                           # x86 CONTEXT
            names = ['Edi', 'Esi', 'Ebx', 'Edx', 'Ecx', 'Eax', 'Ebp', 'Eip', 'SegCs', 'EFlags', 'Esp']
            r['ctx'] = dict(zip(names, struct.unpack_from('<11I', b, ctx_rva + 0x9C)))
    return r


def module_of(r, a):
    for base, size, name, _ in r['modules']:
        if base <= a < base + size:
            return name, a - base
    return None, None


# ------------------------------------------------------------------ symbols (dbghelp + the build's pdb)
GAME_EXES = ('generals.exe', 'generalszh.exe')
HERE = os.path.dirname(os.path.abspath(__file__))
BUILD_DIRS = [os.path.join(HERE, '..', 'SuperHackers')] + sorted(
    glob.glob(os.path.join(HERE, '..', '..', '..', 'Contra_SX_Source', 'builds', '*')), reverse=True)


def pe_stamp(path):
    with open(path, 'rb') as f:
        d = f.read(4096)
    return struct.unpack_from('<I', d, struct.unpack_from('<I', d, 0x3C)[0] + 8)[0]


def find_build(stamp):
    for d in BUILD_DIRS:
        exe = os.path.join(d, 'generalszh.exe')
        if os.path.exists(exe) and os.path.exists(os.path.join(d, 'generalszh.pdb')) and pe_stamp(exe) == stamp:
            return os.path.abspath(d)
    return None


class Symbols:
    def __init__(self, r):
        self.ok = False
        mod = next((m for m in r['modules'] if m[2].lower() in GAME_EXES), None)
        if not mod:
            return
        self.base, self.size, self.name, self.stamp = mod
        self.dir = find_build(self.stamp)
        if not self.dir:
            return
        try:
            import ctypes
            c = ctypes
            self.c = c
            self.dbg = c.WinDLL('dbghelp')
            self.h = c.c_void_p(0x5E5E)                 # any unique value: symbols only, no live process
            self.dbg.SymSetOptions(0x2 | 0x10)          # SYMOPT_UNDNAME | SYMOPT_LOAD_LINES
            self.dbg.SymInitializeW.argtypes = [c.c_void_p, c.c_wchar_p, c.c_bool]
            if not self.dbg.SymInitializeW(self.h, self.dir, False):
                return
            self.dbg.SymLoadModuleExW.restype = c.c_ulonglong
            self.dbg.SymLoadModuleExW.argtypes = [c.c_void_p, c.c_void_p, c.c_wchar_p, c.c_wchar_p, c.c_ulonglong,
                                                  c.c_ulong, c.c_void_p, c.c_ulong]
            if not self.dbg.SymLoadModuleExW(self.h, None, os.path.join(self.dir, 'generalszh.exe'), None,
                                             self.base, self.size, None, 0):
                return

            class SYMBOL_INFOW(c.Structure):
                _fields_ = [('SizeOfStruct', c.c_ulong), ('TypeIndex', c.c_ulong), ('Reserved', c.c_ulonglong * 2),
                            ('Index', c.c_ulong), ('Size', c.c_ulong), ('ModBase', c.c_ulonglong),
                            ('Flags', c.c_ulong), ('Value', c.c_ulonglong), ('Address', c.c_ulonglong),
                            ('Register', c.c_ulong), ('Scope', c.c_ulong), ('Tag', c.c_ulong),
                            ('NameLen', c.c_ulong), ('MaxNameLen', c.c_ulong), ('Name', c.c_wchar * 512)]

            class IMAGEHLP_LINEW64(c.Structure):
                _fields_ = [('SizeOfStruct', c.c_ulong), ('Key', c.c_void_p), ('LineNumber', c.c_ulong),
                            ('FileName', c.c_wchar_p), ('Address', c.c_ulonglong)]
            self.SI, self.LN = SYMBOL_INFOW, IMAGEHLP_LINEW64
            self.dbg.SymFromAddrW.argtypes = [c.c_void_p, c.c_ulonglong, c.c_void_p, c.c_void_p]
            self.dbg.SymGetLineFromAddrW64.argtypes = [c.c_void_p, c.c_ulonglong, c.c_void_p, c.c_void_p]
            self.ok = True
        except (OSError, AttributeError):
            pass

    def name_of(self, a):
        if not self.ok or not (self.base <= a < self.base + self.size):
            return ''
        c = self.c
        info = self.SI()
        info.SizeOfStruct = 88                          # sizeof(SYMBOL_INFOW) with Name[1]
        info.MaxNameLen = 512
        disp = c.c_ulonglong(0)
        if not self.dbg.SymFromAddrW(self.h, a, c.byref(disp), c.byref(info)):
            return ''
        text = '%s+0x%X' % (info.Name, disp.value)
        line = self.LN()
        line.SizeOfStruct = c.sizeof(self.LN)
        d32 = c.c_ulong(0)
        if self.dbg.SymGetLineFromAddrW64(self.h, a, c.byref(d32), c.byref(line)) and line.FileName:
            text += '  (%s:%d)' % (os.path.basename(line.FileName), line.LineNumber)
        return text


def read_mem(r, addr, n):
    for start, size, rva in r['memory']:
        if start <= addr and addr + n <= start + size:
            return r['bytes'][rva + addr - start: rva + addr - start + n]
    return None


def describe(a, r):
    name, off = module_of(r, a)
    sym = r['sym'].name_of(a) if r.get('sym') else ''
    return '0x%08X %s%s' % (a, ('%s+0x%X' % (name, off)) if name else '?', ('  ' + sym) if sym else '')


def is_call_site(r, v):
    p5 = read_mem(r, v - 5, 5) or b''
    p6 = read_mem(r, v - 6, 6) or b''
    p2 = read_mem(r, v - 2, 2) or b''
    p3 = read_mem(r, v - 3, 3) or b''
    return p5[:1] == b'\xe8' or p6[:1] == b'\xff' or p2[:1] == b'\xff' or p3[:1] == b'\xff'


def report(path):
    r = parse(path)
    if not r:
        print(path, ': not a minidump'); return
    print('=' * 78)
    print(os.path.basename(path), '  %.1f MB' % (os.path.getsize(path) / 1e6))
    if 'exc' not in r:
        print('  no exception stream'); return
    r['sym'] = Symbols(r)
    s = r['sym']
    if hasattr(s, 'stamp'):
        print('  game exe %s, build stamp %08X: %s' % (s.name, s.stamp,
              ('symbols from ' + s.dir) if s.ok else 'build not kept - no function names'))
    tid, code, addr, params = r['exc']
    print('  exception 0x%08X at %s' % (code, describe(addr, r)))
    if code == 0xC0000005 and len(params) >= 2:
        kind = {0: 'read', 1: 'write', 8: 'execute'}.get(params[0], str(params[0]))
        print('  access violation: %s 0x%08X' % (kind, params[1]))
    ctx = r.get('ctx')
    if ctx:
        print('  ' + ' '.join('%s=%08X' % (k, ctx[k]) for k in ['Eax', 'Ebx', 'Ecx', 'Edx', 'Esi', 'Edi', 'Ebp', 'Esp', 'Eip']))
        code_bytes = read_mem(r, ctx['Eip'], 16)
        if code_bytes:
            print('  bytes at Eip:', code_bytes.hex(' '))
        stack = read_mem(r, ctx['Esp'], 0x2000) or read_mem(r, ctx['Esp'], 0x400) or b''
        print('  possible return addresses on stack:')
        shown = 0
        for i in range(0, len(stack) - 3, 4):
            v = u32(stack, i)
            name, _ = module_of(r, v)
            if name and is_call_site(r, v):
                print('    [esp+%04X] %s' % (i, describe(v, r)))
                shown += 1
                if shown >= 30:
                    break
    mods = [n for b, s, n, t in r['modules'] if not n.lower().startswith(('api-ms', 'ext-ms'))]
    print('  modules (%d):' % len(mods), ', '.join(mods)[:1200])


def main():
    paths = sys.argv[1:]
    if not paths:
        d = os.path.join(os.path.expanduser('~'), 'Documents', 'Command and Conquer Generals Zero Hour Data', 'CrashDumps')
        paths = sorted(glob.glob(os.path.join(d, '*.dmp')), key=os.path.getmtime, reverse=True)
    for p in paths:
        report(p)


if __name__ == '__main__':
    main()
