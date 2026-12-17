r"""Run read-only replay inputs against private copies of the installed SX build.

python -B Contra_S\Tools\test_combat_matrix.py [--check | --baseline | --quick]
No option runs the full 3 x 8 matrix. Requires Windows Python 3.12+.
"""
import argparse
import csv
import hashlib
import os
import re
import struct
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

GAME = Path(__file__).resolve().parents[2]
HEADLESS = GAME.parent / 'Contra_SX_Source' / 'headless'
TEMPLATE = HEADLESS / 'game'
FACTIONS = HEADLESS / 'bots_out' / 'step1_builders_on_real'
BIG = '!!!Contra_S.big'
AI = r'Data\INI\ai_profiles.ini'
REPS = {
    'cp0': (HEADLESS / 'bots8_10min.rep', 10),
    'cp1': (HEADLESS / 'bots8_cp_10min.rep', 10),
    'cp28': (HEADLESS / 'bots8_cp_28min.rep', 28),
    **{k: (FACTIONS / (k + '.rep'), 20) for k in ('g_chi', 'g_gla', 'g_usa')}
}
MODES = {
    'baseline': (['000'], ['cp28', 'cp0', 'cp1']),
    'quick': (['010'], ['cp1']),
    'full': (['000', '010', '110'], ['cp0', 'cp1', 'cp0', 'cp1', 'cp28', 'g_chi', 'g_gla', 'g_usa'])
}


def variant(data, config):
    """Patch only single-digit flags in the archive entry, preserving all offsets."""
    if data[:4] != b'BIGF' or struct.unpack_from('<I', data, 4)[0] != len(data):
        raise ValueError('Invalid BIGF')
    pos = 16
    for _ in range(struct.unpack_from('>I', data, 8)[0]):
        offset, size = struct.unpack_from('>II', data, pos)
        end = data.index(b'\0', pos + 8)
        name = data[pos + 8:end]
        pos = end + 1
        if name.lower() != AI.lower().encode():
            continue
        ini = data[offset:offset + size]
        if ini != (GAME / 'Contra_S' / 'Gameplay' / AI).read_bytes():
            raise ValueError('Stale packaged ai_profiles.ini')
        result = bytearray(data)
        for key, digit in zip(('Builders', 'Combat', 'Economy'), config):
            pattern = rb'(?im)^[ \t]*ScriptAuthority' + key.encode() + rb'[ \t]*=[ \t]*([01])(?=[\s;]|$)'
            match, = re.finditer(pattern, ini)
            if key == 'Economy' and match[1] != b'0':
                raise ValueError('Economy must remain disabled')
            result[offset + match.start(1)] = ord(digit)
        return bytes(result)
    raise ValueError('Missing ' + AI)


def prepare(folder, exe, archive):
    # Never overwrite a hard link in the original test slots. Each folder is new.
    from _winapi import CreateJunction
    folder.mkdir()
    for src in TEMPLATE.iterdir():
        if src.is_file() and src.name.lower() != BIG.lower() and not src.name.lower().startswith('generals.exe'):
            if src.suffix.lower() in {'.big', '.dll', '.dat', '.lcf', '.ttf', '.ico', '.016', '.256'}:
                os.link(src, folder / src.name)
    for name in ('Data', 'MSS'):
        CreateJunction(str((TEMPLATE / name).resolve()), str(folder / name))
    mod = folder / 'Contra_S'
    mod.mkdir()
    for flag in (TEMPLATE / 'Contra_S').glob('*.on'):
        (mod / flag.name).write_bytes(flag.read_bytes())
    (folder / 'generals.exe').write_bytes(exe)
    (folder / BIG).write_bytes(archive)


def performance(prof):
    path, = prof.glob('profile_????-??-??_??????.csv')
    with path.open(encoding='utf-8-sig') as fp:
        rows = [r for r in csv.DictReader(fp) if float(r['sec']) > 10 and float(r['logic_fps']) > 0]
    if not rows:
        raise ValueError('missing profile samples after sec 10')
    parts = []
    for key in ('L_AI', 'P_BOTAI'):
        values = sorted(float(r[key]) / float(r['logic_fps']) for r in rows)
        parts.append(f'{key}={sum(values)/len(values):.3f}/{values[int(len(values)*.95)]:.3f}')
    spikes = sum(int(r['frames_over_33ms']) for r in rows)
    return ' '.join(parts) + f' spikes={spikes} n={len(rows)}'


def crc_trace(prof, minutes):
    trace = []
    for line in (prof / 'replay_crc.txt').read_text().splitlines():
        frame, crc = line.split()
        if not re.fullmatch(r'[0-9a-fA-F]{8}', crc):
            raise ValueError('malformed CRC')
        trace.append((int(frame), crc.upper()))
    if [r[0] for r in trace] != list(range(1800, minutes * 1800 + 1, 1800)):
        raise ValueError('incomplete CRC trace')
    return trace


def replay(output, key, report, exe, archive):
    from _winapi import CreateJunction
    rep, minutes = REPS[key]
    output.mkdir()
    folder = output / "game"
    prepare(folder, exe, archive)
    prof = output / 'Profiler'
    prof.mkdir()
    slot = folder / 'Contra_S' / 'Profiler'
    CreateJunction(str(prof), str(slot))
    start = time.monotonic()
    with (output / 'log.txt').open('xb') as stream:
        try:
            rc = subprocess.run([folder / 'generals.exe', '-headless', '-noaudio', '-replay', rep],
                                cwd=folder, stdout=stream, stderr=subprocess.STDOUT,
                                timeout=minutes * 90 + 300,
                                creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW).returncode
        except subprocess.TimeoutExpired:
            rc = 'TIMEOUT'
    label = f'{output.parent.name}/{output.name} rc={rc} {time.monotonic()-start:.1f}s'
    try:
        trace = crc_trace(prof, minutes)
        stats = performance(prof)
        cp = prof / 'control_points.csv'
        if key.startswith('cp') and ((key == 'cp0') == cp.exists()):
            raise ValueError('unexpected CP status')
        report(f'{label} last={trace[-1]} {stats}')
        return trace if rc == 0 else None
    except (OSError, KeyError, ValueError) as e:
        report(f'{label} ERROR {e}')
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    for name in ('check', 'quick', 'baseline'):
        mode.add_argument('--' + name, dest='mode', action='store_const', const=name)
    selected = parser.parse_args().mode or 'full'
    configs, schedule = MODES['full' if selected == 'check' else selected]
    exe = (GAME / 'generals.ctr').read_bytes()
    stamp = struct.unpack_from('<I', exe, struct.unpack_from('<I', exe, 60)[0] + 8)[0]
    data = (GAME / BIG).read_bytes()
    archives = {cfg: variant(data, cfg) for cfg in configs}
    for key in set(schedule):
        if not REPS[key][0].is_file():
            raise FileNotFoundError(REPS[key][0])
    for name in ('Data', 'MSS', 'Contra_S'):
        if not (TEMPLATE / name).is_dir():
            raise FileNotFoundError(TEMPLATE / name)
    if selected == 'check':
        print(f'{stamp:08X} inputs OK', {cfg: hashlib.sha256(b).hexdigest()[:16] for cfg, b in archives.items()})
        return 0

    root = HEADLESS / 'bots_out' / f'combat_{stamp:08X}_{selected}_{datetime.now():%Y%m%d_%H%M%S_%f}'
    root.mkdir()
    write_lock = threading.Lock()

    def report(line):
        with write_lock, (root / 'summary.txt').open('a', encoding='utf-8') as out:
            print(line, file=out)
            print(line, flush=True)

    report(f'{root}  ms/tick avg/p95 sec>10  exe SHA256 {hashlib.sha256(exe).hexdigest()}')

    def worker(config):
        dest = root / config
        dest.mkdir()
        report(f'{config} {BIG} SHA256 {hashlib.sha256(archives[config]).hexdigest()}')
        traces = {}
        passed = True
        for key in schedule:
            name = key + ('_2' if key in traces else '_1') if key in ('cp0', 'cp1') else key
            trace = replay(dest / name, key, report, exe, archives[config])
            if key in traces:
                same = trace is not None and trace == traces[key]
                report(f'{config} {key} full CRC ' + ('SAME' if same else 'DIFF/INCOMPLETE'))
                passed &= same
            traces[key] = trace
            passed &= trace is not None
        return passed

    with ThreadPoolExecutor(max_workers=len(configs)) as pool:
        results = list(pool.map(worker, configs))
    report('PASS' if all(results) else 'FAIL')
    return 0 if all(results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
