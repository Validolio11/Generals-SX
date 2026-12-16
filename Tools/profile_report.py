# -*- coding: utf-8 -*-
r"""
Contra SX: детальний звіт замірів продуктивності після гри.

Використання:
  python Contra_S\Tools\profile_report.py                  # останній непорожній матч у Contra_S\Profiler
  python Contra_S\Tools\profile_report.py <profile.csv>    # конкретний файл заміру
  python Contra_S\Tools\profile_report.py --dir <папка>    # інша папка Profiler (наприклад headless)

Пише результат:
  1) у консоль (UTF-8)
  2) поруч із CSV: <profile>_report.txt
  3) у фіксований файл: Contra_S\Profiler\latest_report.txt (щоб агент одразу міг прочитати після гри)
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import csv
import os
import re
import struct
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
CONTRA_S_DIR = os.path.abspath(os.path.join(TOOLS_DIR, ".."))
GAME_DIR = os.path.abspath(os.path.join(CONTRA_S_DIR, ".."))
DEFAULT_PROF_DIR = os.path.join(CONTRA_S_DIR, "Profiler")
STATUS_PATH = os.path.join(CONTRA_S_DIR, "status.txt")
SH_EXE_PATH = os.path.join(CONTRA_S_DIR, "SuperHackers", "generalszh.exe")

PROFILE_RE = re.compile(r"^profile_\d{4}-\d{2}-\d{2}_\d{6}\.csv$", re.IGNORECASE)


class PdbResolver:
    """Розв'язує RVA (offset від бази exe) у назву функції та файл:рядок через dbghelp.dll + generalszh.pdb."""

    BASE = 0x00400000

    class SYMBOL_INFO(ctypes.Structure):
        _fields_ = [
            ("SizeOfStruct", wt.ULONG),
            ("TypeIndex", wt.ULONG),
            ("Reserved", ctypes.c_ulonglong * 2),
            ("Index", wt.ULONG),
            ("Size", wt.ULONG),
            ("ModBase", ctypes.c_ulonglong),
            ("Flags", wt.ULONG),
            ("Value", ctypes.c_ulonglong),
            ("Address", ctypes.c_ulonglong),
            ("Register", wt.ULONG),
            ("Scope", wt.ULONG),
            ("Tag", wt.ULONG),
            ("NameLen", wt.ULONG),
            ("MaxNameLen", wt.ULONG),
            ("Name", ctypes.c_char * 512),
        ]

    class IMAGEHLP_LINE64(ctypes.Structure):
        _fields_ = [
            ("SizeOfStruct", wt.DWORD),
            ("Key", ctypes.c_void_p),
            ("LineNumber", wt.DWORD),
            ("FileName", ctypes.c_char_p),
            ("Address", ctypes.c_ulonglong),
        ]

    def __init__(self, exe_path):
        self.ok = False
        self.dbg = None
        self.hp = ctypes.c_void_p(0x43535850)
        if not exe_path or not os.path.isfile(exe_path):
            return
        pdb_path = os.path.splitext(exe_path)[0] + ".pdb"
        if not os.path.isfile(pdb_path):
            return
        try:
            size = os.path.getsize(exe_path)
            with open(exe_path, "rb") as fp:
                mz = fp.read(4096)
            pe_off = struct.unpack_from("<I", mz, 0x3C)[0]
            ts = struct.unpack_from("<I", mz, pe_off + 8)[0]
            img_size = struct.unpack_from("<I", mz, pe_off + 24 + 56)[0]

            dbg = ctypes.WinDLL("dbghelp")
            dbg.SymSetOptions(0x10 | 0x02)  # SYMOPT_LOAD_LINES | SYMOPT_UNDNAME
            dbg.SymInitialize.argtypes = [ctypes.c_void_p, ctypes.c_char_p, wt.BOOL]
            dbg.SymInitialize.restype = wt.BOOL
            dbg.SymLoadModuleEx.argtypes = [
                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p,
                ctypes.c_ulonglong, wt.DWORD, ctypes.c_void_p, wt.DWORD,
            ]
            dbg.SymLoadModuleEx.restype = ctypes.c_ulonglong
            dbg.SymFromAddr.argtypes = [
                ctypes.c_void_p, ctypes.c_ulonglong,
                ctypes.POINTER(ctypes.c_ulonglong), ctypes.POINTER(self.SYMBOL_INFO),
            ]
            dbg.SymFromAddr.restype = wt.BOOL
            dbg.SymGetLineFromAddr64.argtypes = [
                ctypes.c_void_p, ctypes.c_ulonglong,
                ctypes.POINTER(wt.DWORD), ctypes.POINTER(self.IMAGEHLP_LINE64),
            ]
            dbg.SymGetLineFromAddr64.restype = wt.BOOL
            dbg.SymCleanup.argtypes = [ctypes.c_void_p]

            search_dir = os.path.dirname(exe_path).encode("mbcs")
            if not dbg.SymInitialize(self.hp, search_dir, False):
                return
            mod_base = dbg.SymLoadModuleEx(
                self.hp, None, exe_path.encode("mbcs"), b"generals.exe",
                self.BASE, img_size or size, None, 0,
            )
            if not mod_base:
                dbg.SymCleanup(self.hp)
                return
            self.dbg = dbg
            self.stamp = f"{ts:08X}"
            self.ok = True
        except Exception:
            self.ok = False

    def resolve(self, rva_hex):
        try:
            rva = int(rva_hex, 16)
        except ValueError:
            return rva_hex
        if not self.ok or rva <= 0:
            return f"generals.exe+0x{rva:X}"
        addr = self.BASE + rva
        sym = self.SYMBOL_INFO()
        sym.SizeOfStruct = 88  # sizeof(SYMBOL_INFO) з вирівнюванням до 8 байтів
        sym.MaxNameLen = 511
        disp = ctypes.c_ulonglong(0)
        if not self.dbg.SymFromAddr(self.hp, addr, ctypes.byref(disp), ctypes.byref(sym)):
            return f"generals.exe+0x{rva:X}"
        name = sym.Name.decode("utf-8", "replace")
        line = self.IMAGEHLP_LINE64()
        line.SizeOfStruct = ctypes.sizeof(self.IMAGEHLP_LINE64)
        ldisp = wt.DWORD(0)
        if self.dbg.SymGetLineFromAddr64(self.hp, addr, ctypes.byref(ldisp), ctypes.byref(line)) and line.FileName:
            fn = os.path.basename(line.FileName.decode("mbcs", "replace"))
            return f"{name} ({fn}:{line.LineNumber})"
        return f"{name}+0x{disp.value:X}"

    def close(self):
        if self.ok and self.dbg:
            self.dbg.SymCleanup(self.hp)
            self.ok = False


def list_profile_csvs(prof_dir):
    if not os.path.isdir(prof_dir):
        return []
    files = []
    for name in os.listdir(prof_dir):
        if PROFILE_RE.match(name):
            full = os.path.join(prof_dir, name)
            if os.path.isfile(full) and os.path.getsize(full) > 0:
                files.append(full)
    files.sort(key=lambda p: (os.path.basename(p), os.path.getmtime(p)))
    return files


def read_csv_rows(path):
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        return []
    with open(path, "r", encoding="utf-8", errors="replace", newline="") as fp:
        return list(csv.DictReader(fp))


def fval(row, key, default=0.0):
    raw = row.get(key)
    if raw is None or raw == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def summarize_profile(csv_path):
    all_rows = read_csv_rows(csv_path)
    if not all_rows:
        return None
    # Якщо матч довший за 5 с, пропускаємо перші 3 с стартового завантаження карти/скриптів
    warmup_skipped = 3 if len(all_rows) > 5 else (1 if len(all_rows) > 1 else 0)
    rows = all_rows[warmup_skipped:]
    active_rows = [r for r in rows if fval(r, "logic_fps") > 0.5]
    sample_rows = active_rows if active_rows else rows
    n = len(sample_rows)
    if n == 0:
        return None

    def avg(key):
        return sum(fval(r, key) for r in sample_rows) / n

    fps_list = sorted(fval(r, "fps") for r in sample_rows)
    p5_idx = max(0, int(len(fps_list) * 0.05))
    max_frame_ms = max(fval(r, "max_frame_ms") for r in sample_rows)
    over33_total = int(round(sum(fval(r, "frames_over_33ms") for r in sample_rows)))
    spikes_path = csv_path[:-4] + "_spikes.csv"
    spikes = read_csv_rows(spikes_path)

    return {
        "path": csv_path,
        "all_secs": len(all_rows),
        "warmup_skipped": warmup_skipped,
        "secs": len(rows),
        "active_secs": len(active_rows),
        "paused_secs": len(rows) - len(active_rows),
        "rows": sample_rows,
        "avg": {k: avg(k) for k in sample_rows[0] if k != "sec"},
        "fps_avg": avg("fps"),
        "fps_min": fps_list[0],
        "fps_p5": fps_list[p5_idx],
        "logic_fps_avg": avg("logic_fps"),
        "max_frame_ms": max_frame_ms,
        "over33_total": over33_total,
        "objects_max": int(max(fval(r, "objects") for r in sample_rows)),
        "particles_max": int(max(fval(r, "particles") for r in sample_rows)),
        "spikes": spikes,
    }


def parse_status_txt(path):
    if not os.path.isfile(path):
        return []
    lines = []
    with open(path, "r", encoding="utf-8", errors="replace") as fp:
        raw = [ln.strip() for ln in fp if ln.strip()]
    dx_line = next((ln for ln in raw if ln.startswith("DX11:")), None)
    bb_line = next((ln for ln in raw if ln.startswith("DX11 back buffer")), None)
    lt_line = next((ln for ln in raw if ln.startswith("Logic thread:")), None)
    proc_line = next((ln for ln in raw if ln.startswith("Process:")), None)
    disp_line = next((ln for ln in raw if ln.startswith("Display ")), None)

    if dx_line:
        lines.append(f"  {dx_line}")
        if "no D3D11 device - D3D8 is used" in dx_line:
            lines.append("  [УВАГА] DX11 було запитано (Contra_S\\DX11.on), але гра відкотилася на D3D8!")
            lines.append("          Причина: повноекранний режим у роздільності, відмінній від рідної роздільності монітора.")
            lines.append("          Рішення для DX11: увімкнути віконний режим (-win) або поставити рідну роздільність екрана.")
    if bb_line:
        lines.append(f"  {bb_line}")
    if disp_line:
        lines.append(f"  {disp_line}")
    if lt_line:
        lines.append(f"  {lt_line}")
    if proc_line:
        lines.append(f"  {proc_line}")
    return lines


def parse_census(census_path, resolver):
    if not os.path.isfile(census_path) or os.path.getsize(census_path) == 0:
        return []
    kv = {}
    channels = []
    flush_callers = []
    barrier_callers = []
    first_barriers = []

    with open(census_path, "r", encoding="utf-8", errors="replace") as fp:
        for idx, line in enumerate(fp):
            line = line.strip()
            if not line or idx == 0:
                continue
            parts = line.split(",")
            tag = parts[0]
            if tag == "flush_caller_rva" and len(parts) >= 3:
                flush_callers.append((int(parts[1]), parts[2]))
            elif tag == "barrier_caller_rva" and len(parts) >= 3:
                barrier_callers.append((int(parts[1]), parts[2]))
            elif tag.startswith("first_barrier_") and len(parts) >= 2:
                cnt = int(float(parts[1]))
                if cnt > 0:
                    first_barriers.append((cnt, tag[len("first_barrier_"):]))
            elif tag in ("ticks", "ticks_without_barrier", "tick_ms_total", "before_first_barrier_ms_total") and len(parts) >= 2:
                kv[tag] = float(parts[1])
            elif len(parts) >= 3:
                cnt = int(float(parts[1]))
                per_s = float(parts[2])
                if cnt > 0:
                    channels.append((cnt, per_s, tag))

    out = ["", "=== 2 ЯДРА: ПАРАЛЕЛЬНІСТЬ ЛОГІКИ Й БАР'ЄРИ (_census.csv) ==="]
    ticks = int(kv.get("ticks", 0))
    if ticks > 0:
        free_ticks = int(kv.get("ticks_without_barrier", 0))
        tick_ms = kv.get("tick_ms_total", 0.0)
        pre_ms = kv.get("before_first_barrier_ms_total", 0.0)
        free_pct = 100.0 * free_ticks / ticks
        par_ms_pct = (100.0 * pre_ms / tick_ms) if tick_ms > 0 else 100.0
        out.append(
            f"  Логічних тіків: {ticks}, без жодного бар'єра: {free_ticks} ({free_pct:.1f}%)"
        )
        out.append(
            f"  Час логіки паралельно до 1-го бар'єра: {pre_ms:.1f} мс із {tick_ms:.1f} мс ({par_ms_pct:.1f}%)"
        )
    else:
        out.append("  Дані бар'єрів відсутні (старий формат файлу або послідовний режим).")

    if first_barriers:
        first_barriers.sort(reverse=True)
        fb_str = ", ".join(f"{name}: {cnt}" for cnt, name in first_barriers[:5])
        out.append(f"  Причини першого бар'єра: {fb_str}")

    if barrier_callers:
        barrier_callers.sort(reverse=True)
        out.append("  Топ місць виклику бар'єра (RVA):")
        for cnt, rva in barrier_callers[:5]:
            out.append(f"    {cnt:6d}x  0x{rva}  {resolver.resolve(rva)}")

    if flush_callers:
        flush_callers.sort(reverse=True)
        out.append("  Топ on-demand flush (синхронізація камери/клієнта з логікою):")
        for cnt, rva in flush_callers[:5]:
            out.append(f"    {cnt:6d}x  0x{rva}  {resolver.resolve(rva)}")

    if channels:
        channels.sort(reverse=True)
        top_ch = ", ".join(f"{name}={per_s:.0f}/с" for _, per_s, name in channels[:6])
        out.append(f"  Черги логіка->клієнт (топ): {top_ch}")

    return out


def parse_players_csv(prof_dir):
    pfile = os.path.join(prof_dir, "players.csv")
    if not os.path.isfile(pfile) or os.path.getsize(pfile) == 0:
        return []
    rows = read_csv_rows(pfile)
    if not rows:
        return []
    # players.csv дописується без межі матчу: рушій пише блок рядків (по гравцю) щохвилини гри.
    # Новий матч = хвилина менша за попередню або гравці почались заново в тій самій хвилині.
    latest_series = []
    prev_min, prev_player = -1, -1
    for r in rows:
        mn = int(fval(r, "minute", fval(r, "frame", 0)))
        pl = int(fval(r, "player", 0))
        if mn < prev_min or (mn == prev_min and pl <= prev_player):
            latest_series = []
        prev_min, prev_player = mn, pl
        latest_series.append(r)
    by_player = {}
    for r in latest_series:
        key = r.get("player") or r.get("slot") or r.get("index") or "?"
        by_player.setdefault(key, []).append(r)
    if not by_player:
        return []
    last_min = max(int(fval(r, "minute", 0)) for r in latest_series)
    out = ["", f"=== СТАН ГРАВЦІВ І БОТІВ (players.csv, останній матч, {last_min} хв гри) ==="]
    for k, prs in list(by_player.items())[:10]:
        r = prs[-1]
        if r.get("side") in ("Observer", "Civilian"):
            continue
        money = [int(fval(x, "money", 0)) for x in prs]
        poor = sum(1 for m in money[1:] if m < 600)  # перша хвилина - стартові гроші
        steps = [x for x in prs if int(fval(x, "minute", 0)) % 5 == 0] or prs[-1:]
        if steps[-1] is not r:
            steps.append(r)
        path = " | ".join(f"{x.get('minute')}хв ${x.get('money')} буд{x.get('buildings')} юн{x.get('units')} буль{x.get('dozers')}"
                          for x in steps)
        warn = f"  <-- без грошей (<$600) {poor} із {len(money) - 1} хв" if len(money) > 4 and poor * 2 > len(money) - 1 else ""
        out.append(f"  {k}: {r.get('type')} {r.get('side')}{warn}")
        out.append(f"      {path}")
    return out


def build_report(target_csv, prev_csv=None, prof_dir=DEFAULT_PROF_DIR):
    cur = summarize_profile(target_csv)
    if not cur:
        return f"Немає достатньо даних у файлі {target_csv}"

    prev = summarize_profile(prev_csv) if prev_csv else None
    resolver = PdbResolver(SH_EXE_PATH)
    try:
        A = cur["avg"]
        v = lambda k: A.get(k, 0.0)
        g = lambda *ks: sum(v(k) for k in ks)

        out = []
        out.append("======================================================================")
        out.append(f"  ЗВІТ ПРОФАЙЛЕРА CONTRA SX: {os.path.basename(target_csv)}")
        if resolver.ok:
            out.append(f"  Символи exe/pdb: збірка {resolver.stamp} (Contra_S\\SuperHackers\\generalszh.pdb)")
        out.append("======================================================================")

        local_status = os.path.join(os.path.dirname(prof_dir), "status.txt")
        status_path = local_status if os.path.isfile(local_status) else STATUS_PATH
        st_lines = parse_status_txt(status_path)
        if st_lines:
            out.append("")
            out.append(f"=== КОНФІГУРАЦІЯ ОСТАННЬОГО ЗАПУСКУ ({os.path.relpath(status_path, GAME_DIR) if os.path.commonpath([status_path, GAME_DIR]) == GAME_DIR else status_path}) ===")
            out.extend(st_lines)

        out.append("")
        out.append("=== ПІДСУМОК МАТЧУ ===")
        pause_note = f" (пауза/меню: {cur['paused_secs']} с, виключено з середніх)" if cur["paused_secs"] > 0 else ""
        out.append(
            f"  Тривалість: {cur['all_secs']} с (активний бій після прогріву {cur['warmup_skipped']} с: {cur['active_secs']} с){pause_note}"
        )
        out.append(
            f"  FPS рендеру: середній {cur['fps_avg']:.1f} | мін {cur['fps_min']:.1f} | 5% найгірших {cur['fps_p5']:.1f}"
        )
        out.append(
            f"  Логіка гри:  {cur['logic_fps_avg']:.1f} тік/с (норма ~30.0) | найдовший кадр: {cur['max_frame_ms']:.1f} мс"
        )
        out.append(
            f"  Просідання:  кадрів >33 мс: {cur['over33_total']} ({v('frames_over_33ms'):.2f}/с) | ривків >50 мс: {len(cur['spikes'])}"
        )
        out.append(
            f"  Навантаження: об'єктів сер. {v('objects'):.0f} (пік {cur['objects_max']}), частинок сер. {v('particles'):.0f} (пік {cur['particles_max']}), моделей/кадр {v('models_per_frame'):.0f}"
        )
        out.append(
            f"  Шляхи й модулі: викликів модулів/тік {v('module_calls_per_logic_frame'):.0f}, шляхи {v('paths'):.1f}/с ({v('path_cells'):.0f} кліт./с), перерахунки зон {v('zone_recalcs'):.2f}/с"
        )

        if v("PACER") > 500.0:
            out.append(
                f"  [ВИСНОВОК] Ліміт кадрів (PACER) спить {v('PACER'):.0f} мс із 1000 мс/с ({v('PACER')/10.0:.0f}%) — процесор має великий запас FPS."
            )

        if prev:
            out.append("")
            out.append(f"=== ПОРІВНЯННЯ З ПОПЕРЕДНІМ ЗАМІРОМ ({os.path.basename(prev['path'])}) ===")
            dfps = cur["fps_avg"] - prev["fps_avg"]
            dmin = cur["fps_min"] - prev["fps_min"]
            dmax = cur["max_frame_ms"] - prev["max_frame_ms"]
            dspk = len(cur["spikes"]) - len(prev["spikes"])
            dlog = v("LOGIC") - prev["avg"].get("LOGIC", 0.0)
            ddrw = v("DRAW") - prev["avg"].get("DRAW", 0.0)
            out.append(
                f"  FPS сер.: {prev['fps_avg']:.1f} -> {cur['fps_avg']:.1f} ({dfps:+.1f}) | FPS мін.: {prev['fps_min']:.1f} -> {cur['fps_min']:.1f} ({dmin:+.1f})"
            )
            out.append(
                f"  Макс. кадр: {prev['max_frame_ms']:.1f} -> {cur['max_frame_ms']:.1f} мс ({dmax:+.1f} мс) | Ривків >50 мс: {len(prev['spikes'])} -> {len(cur['spikes'])} ({dspk:+d})"
            )
            out.append(
                f"  Логіка: {prev['avg'].get('LOGIC', 0.0):.1f} -> {v('LOGIC'):.1f} мс/с ({dlog:+.1f}) | Рендер (DRAW): {prev['avg'].get('DRAW', 0.0):.1f} -> {v('DRAW'):.1f} мс/с ({ddrw:+.1f})"
            )

        frame_ms_sec = max(v("FRAME"), 1.0)
        client_non_draw = max(0.0, v("CLIENT") - v("DRAW"))
        main_groups = [
            ("Графіка: рельєф (S_TERRAIN)", g("S_TERRAIN")),
            ("Графіка: моделі / меші (S_MESHES+SUBMIT+VIS)", g("S_MESHES", "S_SUBMIT", "S_FRAMEUPD", "S_VISCHECK", "S_TRANSLUCENT")),
            ("Графіка: тіні (S_SHADOWS)", g("S_SHADOWS")),
            ("Графіка: частинки (S_PARTICLES+D_PARTDRAW)", g("S_PARTICLES", "D_PARTDRAW")),
            ("Графіка: інтерфейс і ХП (D_UI)", g("D_UI")),
            ("Графіка: вода, дерева, RTT", g("S_WATER", "S_TREES", "D_RTT")),
            ("Очікування GPU / Present (D_PRESENT)", g("D_PRESENT")),
            ("Клієнт: анімації, туман війни, частинки, камера", client_non_draw),
            ("Звук, радар, мережа, повідомлення", g("AUDIO", "RADAR", "NETWORK", "MSGSTREAM")),
            ("Сон ліміту кадрів / запас CPU (PACER)", g("PACER")),
        ]
        out.append("")
        out.append("=== ГОЛОВНИЙ ПОТІК: ВІКНО Й ГРАФІКА (мс на 1 с реального часу) ===")
        for label, val_ms in sorted(main_groups, key=lambda x: -x[1]):
            if val_ms >= 0.2:
                out.append(f"  {val_ms:6.1f} мс/с ({val_ms / frame_ms_sec * 100:5.1f}%)  {label}")

        logic_fps = max(v("logic_fps"), 1.0)
        logic_main_wait = v("LOGIC")
        other_players = max(0.0, v("P_PLAYERS") - v("P_BOTAI") - v("P_TEAMSCRIPTS"))
        other_ai = max(0.0, v("L_AI") - v("P_ZONES") - v("P_PATHS") - v("P_PLAYERS"))
        other_script = max(0.0, v("L_SCRIPT") - v("L_SCRIPTEXEC") - v("L_TEAMSTATES"))
        known_logic_sub = g("L_MODULES", "L_AI", "L_SCRIPT", "L_PARTITION", "L_BUILD", "L_TERRAIN", "L_STORES")
        other_logic = max(0.0, logic_main_wait - known_logic_sub)
        logic_groups = [
            ("Модулі юнітів і будівель (L_MODULES)", g("L_MODULES")),
            ("ШІ ботів (P_BOTAI)", g("P_BOTAI")),
            ("Пошук шляхів (P_PATHS)", g("P_PATHS")),
            ("Перерахунок зон прохідності (P_ZONES)", g("P_ZONES")),
            ("Виконання скриптів карти/ботів (L_SCRIPTEXEC)", g("L_SCRIPTEXEC")),
            ("Скрипти й стани команд (P_TEAMSCRIPTS+L_TEAMSTATES)", g("P_TEAMSCRIPTS", "L_TEAMSTATES") + other_script),
            ("Сітка колізій / пошуку цілей (L_PARTITION)", g("L_PARTITION")),
            ("Інший ШІ, гравці, будівництво, інше", other_players + other_ai + g("L_BUILD", "L_TERRAIN", "L_STORES") + other_logic),
        ]
        logic_total = max(logic_main_wait, sum(val_ms for _, val_ms in logic_groups))
        out.append("")
        out.append(
            f"=== ПОТІК ЛОГІКИ Й ШІ: робота {logic_total:.1f} мс/с ({logic_total / logic_fps:.2f} мс/тік із 33.3 мс) | на гол. потоці {logic_main_wait:.1f} мс/с ==="
        )
        l_denom = max(logic_total, 0.001)
        for label, val_ms in sorted(logic_groups, key=lambda x: -x[1]):
            if val_ms >= 0.05 or "L_MODULES" in label:
                out.append(
                    f"  {val_ms:6.1f} мс/с ({val_ms / logic_fps:5.2f} мс/тік | {val_ms / l_denom * 100:5.1f}%)  {label}"
                )
        if v("L_MODULES") == 0.0 and v("module_calls_per_logic_frame") == 0.0:
            out.append("  [ПРИМІТКА] У цьому файлі L_MODULES=0 (замір зроблено до виправлення recordModule у збірці 6B18403E+).")

        # _modules.csv: окремо модулі юнітів/будівель і окремо скрипти/ШІ ботів
        mod_path = target_csv[:-4] + "_modules.csv"
        mod_rows = read_csv_rows(mod_path)
        if mod_rows:
            unit_rows = [r for r in mod_rows if r.get("object") != "SCRIPT"]
            script_rows = [r for r in mod_rows if r.get("object") == "SCRIPT"]

            if unit_rows:
                unit_rows.sort(key=lambda r: fval(r, "ms_total"), reverse=True)
                unit_tot = sum(fval(r, "ms_total") for r in unit_rows) or 1.0
                out.append("")
                out.append(f"=== ТОП-12 МОДУЛІВ ЮНІТІВ І БУДІВЕЛЬ (усього {unit_tot:.1f} мс за матч) ===")
                for r in unit_rows[:12]:
                    ms_t = fval(r, "ms_total")
                    mx = fval(r, "max_ms")
                    calls = int(fval(r, "calls"))
                    out.append(
                        f"  {ms_t:8.1f} мс ({ms_t / unit_tot * 100:4.1f}%) | пік {mx:6.2f} мс | викл. {calls:7d} | {r.get('object')} / {r.get('module')}"
                    )

                by_obj = {}
                for r in unit_rows:
                    obj = r.get("object", "?")
                    by_obj[obj] = by_obj.get(obj, 0.0) + fval(r, "ms_total")
                out.append("")
                out.append("=== ТОП-10 ЮНІТІВ / БУДІВЕЛЬ ЗА СУМАРНИМ ЧАСОМ ЛОГІКИ ===")
                for obj, ms_t in sorted(by_obj.items(), key=lambda x: -x[1])[:10]:
                    out.append(f"  {ms_t:8.1f} мс ({ms_t / unit_tot * 100:4.1f}%)  {obj}")

            if script_rows:
                script_rows.sort(key=lambda r: fval(r, "ms_total"), reverse=True)
                scr_tot = sum(fval(r, "ms_total") for r in script_rows) or 1.0
                out.append("")
                out.append(f"=== ТОП-12 ФУНКЦІЙ ШІ БОТІВ І СКРИПТІВ (усього {scr_tot:.1f} мс за матч) ===")
                for r in script_rows[:12]:
                    ms_t = fval(r, "ms_total")
                    mx = fval(r, "max_ms")
                    calls = int(fval(r, "calls"))
                    out.append(
                        f"  {ms_t:8.1f} мс ({ms_t / scr_tot * 100:4.1f}%) | пік {mx:6.2f} мс | викл. {calls:7d} | {r.get('module')}"
                    )

        # _spikes.csv: розбір ривків > 50 мс
        spikes = cur["spikes"]
        out.append("")
        out.append(f"=== РИВКИ КАДРІВ > 50 МС (_spikes.csv): усього {len(spikes)} ===")
        if spikes:
            by_reason = {}
            for r in spikes:
                fms = fval(r, "frame_ms")
                ms1 = fval(r, "ms1")
                top1 = r.get("top1") or "?"
                cpu_ms = fval(r, "thread_cpu_ms")
                pf = int(fval(r, "page_faults"))
                sec_sum = ms1 + fval(r, "ms2") + fval(r, "ms3")
                if sec_sum < fms * 0.35 and pf > 3000:
                    cat = "Підвантаження сторінок пам'яті / ОС (page faults поза секціями)"
                elif sec_sum < fms * 0.35 and cpu_ms < fms * 0.35:
                    cat = "Зовнішня затримка ОС / диска / перемикання вікна"
                else:
                    cat = f"Секція {top1}"
                rec = by_reason.setdefault(cat, [0, 0.0])
                rec[0] += 1
                rec[1] = max(rec[1], fms)

            for cat, (cnt, worst) in sorted(by_reason.items(), key=lambda x: (-x[1][0], -x[1][1])):
                out.append(f"  {cnt:4d}x (пік {worst:6.1f} мс)  {cat}")

            worst_spikes = sorted(spikes, key=lambda r: fval(r, "frame_ms"), reverse=True)[:8]
            out.append("  Найгірші поодинокі кадри:")
            for r in worst_spikes:
                out.append(
                    f"    с={int(fval(r,'sec')):4d} | кадр {fval(r,'frame_ms'):6.1f} мс | "
                    f"1:{r.get('top1')}={fval(r,'ms1'):.1f} 2:{r.get('top2')}={fval(r,'ms2'):.1f} | "
                    f"CPU гол.потоку {fval(r,'thread_cpu_ms'):.1f} мс | page_faults {int(fval(r,'page_faults'))}"
                )
        else:
            out.append("  Жодного кадру довшого за 50 мс не зафіксовано!")

        # _census.csv: 2-ядерна статистика + RVA -> символи
        out.extend(parse_census(target_csv[:-4] + "_census.csv", resolver))

        # players.csv
        out.extend(parse_players_csv(prof_dir))

        out.append("")
        return "\n".join(out)
    finally:
        resolver.close()


def main():
    ap = argparse.ArgumentParser(description="Contra SX: звіт профайлера після гри")
    ap.add_argument("csv", nargs="?", help="Шлях до profile_YYYY-MM-DD_HHMMSS.csv (за замовчуванням — найновіший)")
    ap.add_argument("--prev", help="Шлях до попереднього profile_*.csv для порівняння")
    ap.add_argument("--dir", default=DEFAULT_PROF_DIR, help="Папка Profiler")
    ap.add_argument("--no-latest", action="store_true", help="Не перезаписувати Contra_S\\Profiler\\latest_report.txt")
    args = ap.parse_args()

    prof_dir = os.path.abspath(args.dir)
    all_csvs = list_profile_csvs(prof_dir)

    if args.csv:
        target = os.path.abspath(args.csv)
        prof_dir = os.path.dirname(target)
        all_csvs = list_profile_csvs(prof_dir)
    else:
        # Обираємо найновіший реальний матч (>= 5 с даних, або будь-який непорожній якщо всі короткі)
        target = None
        for min_secs in (5, 1):
            for cand in reversed(all_csvs):
                s = summarize_profile(cand)
                if s is not None and s["all_secs"] >= min_secs and (min_secs == 1 or s["active_secs"] >= 2):
                    target = cand
                    break
            if target:
                break
        if not target:
            sys.exit(f"У папці {prof_dir} ще немає завершених замірів profile_YYYY-MM-DD_HHMMSS.csv.")

    prev = os.path.abspath(args.prev) if args.prev else None
    if not prev and all_csvs:
        target_name = os.path.basename(target).lower()
        for cand in reversed(all_csvs):
            if os.path.abspath(cand) == os.path.abspath(target):
                continue
            if os.path.basename(cand).lower() >= target_name:
                continue
            s = summarize_profile(cand)
            if s is not None and s["all_secs"] >= 5 and s["active_secs"] >= 2:
                prev = cand
                break

    txt = build_report(target, prev_csv=prev, prof_dir=prof_dir)
    print(txt)

    per_match_report = target[:-4] + "_report.txt"
    with open(per_match_report, "w", encoding="utf-8") as fp:
        fp.write(txt)

    if not args.no_latest and os.path.isdir(DEFAULT_PROF_DIR):
        latest_path = os.path.join(DEFAULT_PROF_DIR, "latest_report.txt")
        with open(latest_path, "w", encoding="utf-8") as fp:
            fp.write(txt)


if __name__ == "__main__":
    main()
