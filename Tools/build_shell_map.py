"""Generate Contra_S\\Gameplay\\Maps\\ShellMapMD\\{ShellMapMD.map, map.ini}.

Extracts vanilla Zero Hour's live 3D battle shell map (USA vs China vs GLA) from MapsZH.big,
decompresses RefPack (EAR\\0) to CkMp, remaps the 22 vanilla object template names that Contra
prefixed by general (e.g. AmericaTankPaladin -> Lazr_AmericaTankPaladin), updates all CkMp
chunk sizes cleanly, and writes an empty map.ini to override Contra's golden statue snow/fog.
"""
import os
import pathlib
import re
import struct
import sys

GAME_DIR = pathlib.Path(__file__).resolve().parents[2]
OUT_DIR = GAME_DIR / "Contra_S" / "Gameplay" / "Maps" / "ShellMapMD"

# Exact 1-to-1 remapping from vanilla ZH object names in ShellMapMD.map to Contra X objects.
OBJECT_REMAP = {
    "AmericaCommandCenter": "AirF_AmericaCommandCenter",
    "AmericaPatriotBattery": "Lazr_AmericaPatriotBattery",
    "AmericaPowerPlant": "AirF_AmericaPowerPlant",
    "AmericaTankPaladin": "Lazr_AmericaTankPaladin",
    "AmericaVehicleChinook": "AirF_AmericaVehicleChinook",
    "AmericaVehicleComanche": "AirF_AmericaVehicleComanche",
    "AmericaVehicleTomahawk": "SupW_AmericaVehicleTomahawk",
    "ChinaAirfield": "Nuke_ChinaAirfield",
    "ChinaCommandCenter": "Nuke_ChinaCommandCenter",
    "ChinaGattlingCannon": "Tank_ChinaGattlingCannon",
    "ChinaJetMIG": "Flam_ChinaJetMIG",
    "ChinaPowerPlant": "Nuke_ChinaPowerPlant",
    "ChinaSupplyCenter": "Nuke_ChinaSupplyCenter",
    "ChinaTankECM": "Tank_ChinaTankECM",
    "ChinaVehicleHelix": "Infa_ChinaVehicleHelix",
    "ChinaVehicleSupplyTruck": "Nuke_ChinaVehicleSupplyTruck",
    "Infa_ChinaTankGattling": "Tank_ChinaTankGattling",
    "GLACommandCenter": "Aslt_GLACommandCenter",
    "GLAInfantryJarmenKell": "Aslt_GLAInfantryJarmenKell",
    "GLAInfantryTerrorist": "Aslt_GLAInfantryTerrorist",
    "GLAInfantryWorker": "Aslt_GLAInfantryWorker",
    "GLAVehicleCombatBike": "Aslt_GLAVehicleCombatBike",
}

CONTAINER_CHUNKS = {
    "ObjectsList",
    "PlayerScriptsList",
    "ScriptList",
    "Script",
    "ScriptGroup",
    "OrCondition",
}


def read_big_entry(arc_path, target):
    with open(arc_path, "rb") as f:
        assert f.read(4) == b"BIGF"
        f.read(4)
        count = int.from_bytes(f.read(4), "big")
        f.read(4)
        t = target.lower()
        for _ in range(count):
            off = int.from_bytes(f.read(4), "big")
            sz = int.from_bytes(f.read(4), "big")
            nm = bytearray()
            while (b := f.read(1)) and b != b"\x00":
                nm.extend(b)
            if nm.decode("latin1").lower() == t:
                f.seek(off)
                return f.read(sz)
    raise FileNotFoundError(f"{target} not found in {arc_path}")


def decompress_refpack(data):
    if data[:4] != b"EAR\x00":
        return data
    src = data[8:]
    assert src[1] == 0xFB, f"Unexpected RefPack magic: {src[1]:#x}"
    pos = 2 + (4 if (src[0] & 0x80) else 3)
    out = bytearray()
    while pos < len(src):
        b0 = src[pos]
        pos += 1
        if not (b0 & 0x80):
            b1 = src[pos]
            pos += 1
            plain = b0 & 3
            clen = ((b0 & 0x1C) >> 2) + 3
            dist = (((b0 & 0x60) << 3) | b1) + 1
        elif not (b0 & 0x40):
            b1, b2 = src[pos], src[pos + 1]
            pos += 2
            plain = (b1 >> 6) & 3
            clen = (b0 & 0x3F) + 4
            dist = (((b1 & 0x3F) << 8) | b2) + 1
        elif not (b0 & 0x20):
            b1, b2, b3 = src[pos], src[pos + 1], src[pos + 2]
            pos += 3
            plain = b0 & 3
            clen = (((b0 & 0x0C) << 6) | b3) + 5
            dist = (((b0 & 0x10) << 12) | (b1 << 8) | b2) + 1
        else:
            if b0 >= 0xFC:
                plain = b0 & 3
                out.extend(src[pos : pos + plain])
                break
            plain = ((b0 & 0x1F) + 1) * 4
            out.extend(src[pos : pos + plain])
            pos += plain
            continue
        out.extend(src[pos : pos + plain])
        pos += plain
        for _ in range(clen):
            out.append(out[-dist])
    return bytes(out)


def remap_u16_strings(payload, remap_bytes, stats):
    """Replace exact uint16-length-prefixed occurrences of keys in remap_bytes."""
    out = bytearray()
    i = 0
    n = len(payload)
    while i < n:
        matched = False
        if i + 2 <= n:
            slen = struct.unpack_from("<H", payload, i)[0]
            if 4 <= slen <= 64 and i + 2 + slen <= n:
                raw = payload[i + 2 : i + 2 + slen]
                repl = remap_bytes.get(raw)
                if repl is not None:
                    out.extend(struct.pack("<H", len(repl)))
                    out.extend(repl)
                    stats[raw.decode("latin1")] = stats.get(raw.decode("latin1"), 0) + 1
                    i += 2 + slen
                    matched = True
        if not matched:
            out.append(payload[i])
            i += 1
    return bytes(out)


def transform_chunks(buf, start, end, str_table, remap_bytes, stats):
    out = bytearray()
    p = start
    while p + 10 <= end:
        cid, cver, csz = struct.unpack_from("<IHI", buf, p)
        p += 10
        cname = str_table.get(cid, "")
        payload = buf[p : p + csz]
        if cname in CONTAINER_CHUNKS:
            new_payload = transform_chunks(buf, p, p + csz, str_table, remap_bytes, stats)
        elif cname in ("Object", "SidesList", "ScriptAction", "ScriptActionFalse", "Condition"):
            new_payload = remap_u16_strings(payload, remap_bytes, stats)
        else:
            new_payload = payload
        out.extend(struct.pack("<IHI", cid, cver, len(new_payload)))
        out.extend(new_payload)
        p += csz
    if p < end:
        out.extend(buf[p:end])
    return bytes(out)


def verify_targets_exist():
    sys.path.insert(0, str(GAME_DIR / "Contra_S" / "Tools"))
    import build_worker_marker as bwm

    ef = bwm.effective_ini()
    defined = set()
    for k, v in ef.items():
        if k.endswith(".ini"):
            txt = bwm.read(v)
            for m in re.finditer(r"^\s*(?:Object|ObjectReskin)\s+(\S+)", txt, re.M):
                defined.add(m.group(1).lower())
    missing = [dst for dst in OBJECT_REMAP.values() if dst.lower() not in defined]
    if missing:
        raise RuntimeError(f"Remap targets missing in Contra INI: {missing}")


def main():
    verify_targets_exist()
    raw = read_big_entry(GAME_DIR / "MapsZH.big", r"Maps\ShellMapMD\ShellMapMD.map")
    dec = decompress_refpack(raw)
    assert dec[:4] == b"CkMp"

    pos = 4
    num_strs = struct.unpack_from("<I", dec, pos)[0]
    pos += 4
    str_table = {}
    for _ in range(num_strs):
        slen = dec[pos]
        pos += 1
        s = dec[pos : pos + slen].decode("latin1")
        pos += slen
        sid = struct.unpack_from("<I", dec, pos)[0]
        pos += 4
        str_table[sid] = s

    header = dec[:pos]
    remap_bytes = {k.encode("latin1"): v.encode("latin1") for k, v in OBJECT_REMAP.items()}
    stats = {}
    body = transform_chunks(dec, pos, len(dec), str_table, remap_bytes, stats)
    final_map = header + body

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    map_path = OUT_DIR / "ShellMapMD.map"
    ini_path = OUT_DIR / "map.ini"
    map_path.write_bytes(final_map)
    ini_path.write_text("; Contra SX: override Contra golden statue weather/fog for live battle ShellMapMD\r\n", encoding="ascii")

    print(f"Wrote {map_path} ({len(final_map)} bytes), remapped {sum(stats.values())} refs across {len(stats)} templates:")
    for k in sorted(stats):
        print(f"  {k} -> {OBJECT_REMAP[k]} ({stats[k]}x)")
    print(f"Wrote {ini_path}")


if __name__ == "__main__":
    main()
