#!/usr/bin/env python3
"""Replay successful text edits from the archived Claude Code sessions.

Dry-run is the default. The only paths eligible for replay are files below
Contra_S and Contra_SX_Source; binary/game archive files are always excluded.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import sys


GAME_ROOT = Path(__file__).resolve().parents[2]
GAME_MOD_ROOT = GAME_ROOT / "Contra_S"
SOURCE_ROOT = GAME_ROOT.parent / "Contra_SX_Source"
LOG_ROOT = Path.home() / ".claude" / "projects" / "D--Games-Command-and-Conquer---Generals-Command-and-Conquer-Generals-Zero-Hour"
REPORT = GAME_MOD_ROOT / "restore_report.txt"
GAME_CUTOFF = dt.datetime(2026, 12, 4, 15, 34, tzinfo=dt.timezone.utc)
SOURCE_CUTOFF = dt.datetime(2026, 12, 3, 0, 0, tzinfo=dt.timezone.utc)
SKIP_SUFFIXES = {".big", ".ctr", ".exe", ".dll", ".pdb", ".zip", ".7z", ".png", ".jpg", ".tga", ".w3d", ".rep"}
ERROR_TEXT = ("hook error", "has not been read", "string to replace not found", "old_string not found")
MUTATION_MARKERS = ("python -c", "python - <<", "sed -i", "set-content", "out-file", "tee-object", "writealltext", "open(", "copy-item", "move-item", "remove-item", "add-content")
MANUAL_AUDIT = [
    "Актуальна ручна звірка (2026-12-09):",
    "- AGENTS.md і всі журнальні файли в Contra_S\\Docs збігаються з хронологічним текстовим прогоном; у ШІ_ботів_план.md збережені пізніші локальні доповнення.",
    "- ContraSXProfiler.h узгоджений з SubsystemInterface.cpp: 46 секцій, 5 лічильників; додано оголошення recordScript.",
    "- Відновлено тіло ContraSXLogicThread::queueCameraOp у ScriptActions.cpp; виклик камери повтору тепер має реалізацію спільної черги.",
    "- Відновлено DX11 інтеграційні виклики з підтверджених успішних змін: обгортання пристрою проксі, назви шейдерів, знімок екрана з back buffer та B4 warm-up/cache на екрані завантаження.",
    "- Replay preview знайшов 7 файлів, де старі Write/Edit з журналів відкотили б або продублювали пізніший код. PRESERVE_CURRENT блокує ці перезаписи; інші файли пишуться лише якщо фінальний текст справді відрізняється.",
    "- У checkout наявні артефакти з п.2 задачі: ContraSXJobs.h, ContraSXProfiler.h, бібліотека ContraSXDX11, contrasx_dx11device.cpp/.h; FramePacer.cpp задає ContraSXMenuFps=160. Proxy містить screenshot capture та пропуск дубльованих D3D8 draw-викликів; компіляцією це не підтверджено.",
    "- bots8_10min.rep і reference_1207 наявні; baseline b1_on/off дає CRC 7B789DD1. Збірка 6B199CAC успішно скомпілювалась, але її headless 10-хвилинний replay перевищив 180 с і не дав фінального CRC. Користувач попросив не повторювати replay; результат лишається неперевіреним.",
    "- Incremental CMake build пройшов на наявному кеші й залежностях; чисту збірку не перевірено. У кеші FETCHCONTENT_FULLY_DISCONNECTED=OFF, а локальний dx8-src не містить d3d8.h; повторна конфігурація може завантажувати джерела, тож без дозволу мережу не запускати.",
    "- Під час попереднього CMake probe старий FetchContent_Populate клонував lzhl/zlib попри FETCHCONTENT_FULLY_DISCONNECTED=ON; точний тимчасовий probe-каталог після перевірки видалено. Це зафіксовано для прозорості; повторних мережевих команд не виконувати без дозволу.",
    "- Локальний recovery builds\\2026-12-07_2318_6B172298\\ContraSX_source.patch має 553358 нульових байтів, тож відновити з нього код неможливо; у локальному dx8-src також немає d3d8.h.",
    "- build_all.py оновив generals.ctr з exe 6B199CAC; build_installer.py створив пакет та інсталятор v1.2.2. У GitHub main є коміти 027ac88 (AI diff, версія, README) і 80cda0c (інструкція гравця); реліз v1.2.2 містить Contra_SX_Setup.exe та Contra_S_package.zip.",
]
PRESERVE_CURRENT = {
    SOURCE_ROOT / "GeneralsGameCode/Core/GameEngine/Include/Common/ContraSXLogicThread.h",
    SOURCE_ROOT / "GeneralsGameCode/Core/GameEngine/Include/Common/ContraSXProfiler.h",
    SOURCE_ROOT / "GeneralsGameCode/Core/GameEngine/Source/Common/RandomValue.cpp",
    SOURCE_ROOT / "GeneralsGameCode/Core/GameEngine/Source/GameLogic/System/GameLogicDispatch.cpp",
    SOURCE_ROOT / "GeneralsGameCode/Core/Libraries/Source/ContraSXDX11/CMakeLists.txt",
    SOURCE_ROOT / "GeneralsGameCode/GeneralsMD/Code/GameEngine/Source/Common/GameEngine.cpp",
    SOURCE_ROOT / "GeneralsGameCode/GeneralsMD/Code/GameEngineDevice/Source/W3DDevice/GameLogic/W3DGhostObject.cpp",
}


def parse_time(value: str) -> dt.datetime | None:
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt.timezone.utc)
    except (TypeError, ValueError):
        return None


def text_of(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return " ".join(str(part.get("text", "")) for part in value if isinstance(part, dict))
    return str(value)


def under(path: Path, root: Path) -> bool:
    try:
        return os.path.commonpath((os.path.normcase(str(path.resolve())), os.path.normcase(str(root.resolve())))) == os.path.normcase(str(root.resolve()))
    except (OSError, ValueError):
        return False


def eligible(raw_path: str, timestamp: dt.datetime | None) -> Path | None:
    if not raw_path or timestamp is None:
        return None
    path = Path(raw_path)
    if path.suffix.lower() in SKIP_SUFFIXES:
        return None
    if under(path, SOURCE_ROOT) and timestamp >= SOURCE_CUTOFF:
        return path
    if under(path, GAME_MOD_ROOT) and timestamp >= GAME_CUTOFF:
        return path
    return None


def tool_records(logs: list[Path]):
    results: dict[str, tuple[bool, str]] = {}
    for log in logs:
        try:
            with log.open("r", encoding="utf-8") as stream:
                for line in stream:
                    try:
                        row = json.loads(line)
                    except (json.JSONDecodeError, UnicodeError):
                        continue
                    message = row.get("message", {})
                    for block in message.get("content", []) if isinstance(message, dict) else []:
                        if isinstance(block, dict) and block.get("type") == "tool_result":
                            result_text = text_of(block.get("content", ""))
                            bad = bool(block.get("is_error")) or any(marker in result_text.lower() for marker in ERROR_TEXT)
                            results[str(block.get("tool_use_id", ""))] = (not bad, result_text)
        except OSError:
            continue

    for log in logs:
        try:
            with log.open("r", encoding="utf-8") as stream:
                for line in stream:
                    try:
                        row = json.loads(line)
                    except (json.JSONDecodeError, UnicodeError):
                        continue
                    message = row.get("message", {})
                    if not isinstance(message, dict):
                        continue
                    timestamp = parse_time(row.get("timestamp", ""))
                    for block in message.get("content", []) if isinstance(message.get("content"), list) else []:
                        if not isinstance(block, dict) or block.get("type") != "tool_use":
                            continue
                        name = str(block.get("name", ""))
                        call_id = str(block.get("id", ""))
                        data = block.get("input", {})
                        if not isinstance(data, dict):
                            continue
                        yield timestamp, name, call_id, data, results.get(call_id, (False, ""))
        except OSError:
            continue


def normalize_newlines(text: str, newline: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", newline)


def apply_edit(text: str, edit: dict, newline: str) -> tuple[str, str]:
    old = normalize_newlines(str(edit.get("old_string", "")), newline)
    new = normalize_newlines(str(edit.get("new_string", "")), newline)
    if not old:
        return text, "empty old_string"
    # Successful insertions often leave their anchor intact. Skip the insertion on a repeat run.
    if not edit.get("replace_all") and new and new in text:
        return text, "already present"
    if old not in text:
        return (text, "already present") if new and new in text else (text, "old_string not found")
    if edit.get("replace_all"):
        return text.replace(old, new), "applied"
    return text.replace(old, new, 1), "applied"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="simulate operations and write only the report (default)")
    mode.add_argument("--apply", action="store_true", help="apply successful text operations within allowed roots")
    args = parser.parse_args()
    do_apply = args.apply

    logs = sorted(LOG_ROOT.rglob("*.jsonl")) if LOG_ROOT.exists() else []
    counts = {"logs": len(logs), "selected": 0, "files_written": 0, "unchanged": 0, "preserved_current": 0, "already": 0, "missing": 0, "failed": 0, "outside": 0, "shell": 0, "write_errors": 0}
    simulated: dict[Path, str] = {}
    originals: dict[Path, str] = {}
    touched: set[Path] = set()
    missing: list[str] = []
    selected_details: list[str] = []
    shell_candidates: list[str] = []

    records = list(tool_records(logs))
    # Logs are split across sessions and subagents; replay globally by UTC time.
    records.sort(key=lambda row: (row[0] or dt.datetime.min.replace(tzinfo=dt.timezone.utc), row[2]))
    for timestamp, name, call_id, data, (succeeded, result_text) in records:
        if name in ("Bash", "PowerShell"):
            command = text_of(data.get("command", data.get("script", "")))
            low = command.lower()
            if any(marker in low for marker in MUTATION_MARKERS) and ("contra_sx_source" in low or "command and conquer generals zero hour" in low):
                counts["shell"] += 1
                shell_candidates.append(f"{timestamp.isoformat() if timestamp else '?'} | {name} | {command[:700].replace(chr(10), ' ')}")
            continue
        if name not in ("Edit", "MultiEdit", "Write"):
            continue
        target = eligible(str(data.get("file_path", "")), timestamp)
        if target is None:
            counts["outside"] += 1
            continue
        if not succeeded:
            counts["failed"] += 1
            continue
        if name == "Write":
            content = normalize_newlines(str(data.get("content", "")), "\n")
            current = simulated.get(target)
            if current is None:
                try:
                    current = target.open("r", encoding="utf-8", errors="surrogateescape", newline="").read()
                except FileNotFoundError:
                    current = ""
                originals[target] = current
            if current.replace("\r\n", "\n").replace("\r", "\n") == content:
                counts["already"] += 1
                continue
            simulated[target] = content
            touched.add(target)
            counts["selected"] += 1
            stamp = timestamp.isoformat() if timestamp else "?"
            selected_details.append(f"{stamp} | {target} | WRITE {len(content)} chars")
            continue

        edits = data.get("edits", []) if name == "MultiEdit" else [data]
        if not isinstance(edits, list):
            counts["failed"] += 1
            continue
        try:
            current = simulated.get(target)
            if current is None:
                try:
                    current = target.open("r", encoding="utf-8", errors="surrogateescape", newline="").read()
                except FileNotFoundError:
                    current = ""
                originals[target] = current
            newline = "\r\n" if "\r\n" in current else "\n"
            for edit in edits:
                current, status = apply_edit(current, edit, newline)
                if status == "already present":
                    counts["already"] += 1
                elif status == "old_string not found":
                    counts["missing"] += 1
                    if len(missing) < 250:
                        stamp = timestamp.isoformat() if timestamp else "?"
                        old_preview = repr(str(edit.get("old_string", ""))[:200])
                        missing.append(f"{stamp} | {target} | {old_preview}")
                elif status == "applied":
                    counts["selected"] += 1
                    stamp = timestamp.isoformat() if timestamp else "?"
                    old_preview = repr(str(edit.get("old_string", ""))[:120])
                    selected_details.append(f"{stamp} | {target} | {old_preview}")
            simulated[target] = current
            touched.add(target)
        except OSError as exc:
            counts["write_errors"] += 1
            missing.append(f"{timestamp.isoformat() if timestamp else '?'} | {target} | read/write error: {exc}")

    if do_apply:
        for target in touched:
            if not (under(target, SOURCE_ROOT) or under(target, GAME_MOD_ROOT)):
                counts["outside"] += 1
                continue
            if target in PRESERVE_CURRENT:
                counts["preserved_current"] += 1
                continue
            original = originals.get(target, simulated[target])
            normalized_simulated = simulated[target].replace("\r\n", "\n").replace("\r", "\n")
            normalized_original = original.replace("\r\n", "\n").replace("\r", "\n")
            if normalized_simulated == normalized_original:
                counts["unchanged"] += 1
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                target.open("w", encoding="utf-8", errors="surrogateescape", newline="").write(simulated[target])
                counts["files_written"] += 1
            except OSError as exc:
                counts["write_errors"] += 1
                missing.append(f"? | {target} | write error: {exc}")
    lines = [
        "Contra SX transcript recovery report",
        f"Mode: {'APPLY' if do_apply else 'DRY-RUN'}",
        f"Generated UTC: {dt.datetime.now(dt.timezone.utc).isoformat()}",
        f"Transcript files scanned: {counts['logs']}",
        f"Successful text edits selected: {counts['selected']}",
        f"Distinct target files simulated: {len(touched)}",
        f"Already present: {counts['already']}",
        f"Missing old_string: {counts['missing']}",
        f"Failed or unconfirmed operations: {counts['failed']}",
        f"Outside allowed roots or cutoff: {counts['outside']}",
        f"Bash/PowerShell mutation candidates for manual review: {counts['shell']}",
        f"Write errors: {counts['write_errors']}",
        f"Unchanged files not rewritten: {counts['unchanged']}",
        f"Newer local files preserved from transcript rollback: {counts['preserved_current']}",
        "",
        "Missing old_string entries (first 250):",
        *(missing or ["(none)"]),
        "",
        "Text operations still selected by the current-tree simulation:",
        *(selected_details or ["(none)"]),
        "",
        "Bash/PowerShell mutation candidates (first 500):",
        *(shell_candidates[:500] or ["(none)" ]),
        "",
        "Newer local files preserved from transcript rollback:",
        *(str(path) for path in sorted(PRESERVE_CURRENT, key=lambda item: str(item).lower()) if path in touched),
        "",
        "Manual recovery audit:",
        *MANUAL_AUDIT,
    ]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(" | ".join(f"{key}={value}" for key, value in counts.items()) + f" | files_to_touch={len(touched)}")
    print(f"Report: {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
