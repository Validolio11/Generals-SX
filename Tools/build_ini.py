# Generals SX v1.0: modular INI validator & builder (Contra_S\Src_INI -> Contra_S\Gameplay\Data\INI).
#
# Never writes into loose GAME\Data\INI\ (Contra_S rule: all gameplay INI go into Contra_S\Gameplay\ and are packed
# into !!!Contra_S.big by python Contra_S\Tools\build_all.py).
#
# Usage:
#   python Contra_S\Tools\build_ini.py              validate and write changed files into Contra_S\Gameplay\
#   python Contra_S\Tools\build_ini.py --check      validate only and print what would change
#   python Contra_S\Tools\build_ini.py --validate-gameplay   also validate existing SAGE INI in Contra_S\Gameplay\Data\INI
#
# Category layout:
#   Contra_S\Src_INI\<Category>\_order.txt
#     # target: Data\INI\<out.ini>   (relative to Contra_S\Gameplay\; required)
#     # mode: sections | sage        (default: sage; "sections" for [Section] configs like ai_profiles.ini)
#     # base: Data\INI\<base.ini>    (optional: prepend effective_ini() from Contra archives before fragments)
#     file1.ini
#     file2.ini
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.normpath(os.path.join(HERE, '..', '..'))
CS = os.path.join(GAME, 'Contra_S')
SRC_INI = os.path.join(CS, 'Src_INI')
GAMEPLAY = os.path.join(CS, 'Gameplay')

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Top-level SAGE block openers that close with `End`.
SAGE_TOP_BLOCKS = {
    'object', 'objectreskin', 'objectextend', 'childobject',
    'weapon', 'armor', 'upgrade', 'commandbutton', 'commandset',
    'specialpower', 'locomotor', 'objectcreationlist', 'fxlist',
    'particlesystem', 'science', 'rank', 'playertemplate', 'aidata',
    'gamedata', 'multiplayersettings', 'crate', 'mappedimage', 'road',
    'terrain', 'watertransparency', 'weather', 'animation', 'audioevent',
    'dialogevent', 'musictrack', 'modifierlist', 'commandmap',
}

# Nested sub-blocks inside SAGE Object / FXList / OCL / etc. that also close with `End`.
SAGE_SUB_BLOCKS = {
    'draw', 'body', 'behavior', 'clientupdate', 'conditionstate',
    'defaultconditionstate', 'transitionstate', 'modelconditionstate',
    'defaultmodelconditionstate', 'animationstate', 'idleanimationstate',
    'transitionstate', 'weaponset', 'armorset', 'prerequisites',
    'unitcategories', 'locomotor', 'addmodule', 'replacemodule',
    'removemodule', 'inheritablemodule', 'createobject', 'fireweapon',
    'deliverpayload', 'sound', 'particlesystem', 'viewshake', 'lightpulse',
    'terrainscorch', 'tracerfx', 'buffnugget', 'attachupdate',
    'defaultstates', 'nugget', 'firefx', 'damagenugget', 'metaimpactnugget',
}


def strip_comment(line):
    # SAGE and section INI both use ';' and '//' for comments.
    out = []
    in_quotes = False
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch == '"':
            in_quotes = not in_quotes
            out.append(ch)
            i += 1
            continue
        if not in_quotes:
            if ch == ';':
                break
            if ch == '/' and i + 1 < n and line[i + 1] == '/':
                break
        out.append(ch)
        i += 1
    return ''.join(out).strip()


def decode_ini_bytes(raw, label, errors):
    if b'\x00' in raw:
        errors.append(f'{label}: contains NUL byte (binary file?)')
        return None
    if raw.startswith(b'\xff\xfe') or raw.startswith(b'\xfe\xff'):
        errors.append(f'{label}: UTF-16 BOM is not supported by SAGE INI parser (use UTF-8/ASCII/CP1252)')
        return None
    if raw.startswith(b'\xef\xbb\xbf'):
        errors.append(f'{label}: UTF-8 BOM can break first token in SAGE INI parser (save without BOM)')
        return None
    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError:
        try:
            return raw.decode('cp1252')
        except UnicodeDecodeError as exc:
            errors.append(f'{label}: invalid text encoding ({exc})')
            return None


def validate_sections(text, label, seen_sections, errors):
    cur_section = None
    cur_keys = {}
    for lineno, raw_line in enumerate(text.splitlines(), 1):
        line = strip_comment(raw_line)
        if not line:
            continue
        m_sec = re.match(r'^\[([A-Za-z0-9_.\-]+)\]$', line)
        if m_sec:
            sec = m_sec.group(1)
            sec_key = sec.lower()
            if sec_key in seen_sections:
                errors.append(f'{label}:{lineno}: duplicate section [{sec}] (first seen in {seen_sections[sec_key]})')
            else:
                seen_sections[sec_key] = f'{label}:{lineno}'
            cur_section = sec
            cur_keys = {}
            continue
        if line.startswith('['):
            errors.append(f'{label}:{lineno}: malformed section header: {line}')
            continue
        if cur_section is None:
            errors.append(f'{label}:{lineno}: key-value outside any [Section]: {line}')
            continue
        if '=' not in line:
            errors.append(f'{label}:{lineno}: expected Key = Value inside [{cur_section}]: {line}')
            continue
        k, v = line.split('=', 1)
        k = k.strip()
        v = v.strip()
        if not re.match(r'^[A-Za-z0-9_.\-]+$', k):
            errors.append(f'{label}:{lineno}: invalid key name "{k}" in [{cur_section}]')
            continue
        if not v:
            errors.append(f'{label}:{lineno}: empty value for "{k}" in [{cur_section}]')
            continue
        kl = k.lower()
        if kl in cur_keys:
            errors.append(f'{label}:{lineno}: duplicate key "{k}" in [{cur_section}] (first at line {cur_keys[kl]})')
        else:
            cur_keys[kl] = lineno


def validate_sage(text, label, seen_defs, errors):
    stack = []  # list of (block_type, name, lineno)
    for lineno, raw_line in enumerate(text.splitlines(), 1):
        line = strip_comment(raw_line)
        if not line:
            continue
        parts = line.split()
        head = parts[0].lower()

        if head == 'end':
            if len(parts) != 1:
                errors.append(f'{label}:{lineno}: unexpected tokens after End: {line}')
            if not stack:
                errors.append(f'{label}:{lineno}: unmatched End (block depth is already 0)')
            else:
                stack.pop()
            continue

        if not stack:
            if head in SAGE_TOP_BLOCKS:
                name = parts[1] if len(parts) >= 2 else '<anonymous>'
                if head not in ('objectreskin', 'objectextend', 'aidata', 'gamedata', 'multiplayersettings', 'weather', 'watertransparency'):
                    key = (head, name.lower())
                    if key in seen_defs:
                        errors.append(f'{label}:{lineno}: duplicate {parts[0]} "{name}" (first seen in {seen_defs[key]})')
                    else:
                        seen_defs[key] = f'{label}:{lineno}'
                stack.append((parts[0], name, lineno))
            continue

        # Inside a top-level block: detect nested End-terminated sub-blocks.
        # Ignore `Key = Value` assignments unless the LHS is a module/sub-block declaration (`Draw = ...`, `Body = ...`,
        # `Behavior = ...`, `ClientUpdate = ...`, `InheritableModule = ...`, `ReplaceModule ...`).
        if '=' in line:
            lhs = line.split('=', 1)[0].strip().lower()
            if lhs in ('draw', 'body', 'behavior', 'clientupdate', 'addmodule'):
                stack.append((lhs, line.split('=', 1)[1].strip(), lineno))
            continue

        if head in ('conditionstate', 'defaultconditionstate', 'transitionstate',
                    'modelconditionstate', 'defaultmodelconditionstate',
                    'animationstate', 'idleanimationstate', 'weaponset',
                    'armorset', 'prerequisites', 'unitcategories',
                    'replacemodule', 'addmodule', 'createobject',
                    'deliverpayload', 'fireweapon', 'sound', 'particlesystem',
                    'viewshake', 'lightpulse', 'terrainscorch', 'tracerfx',
                    'damagenugget', 'metaimpactnugget'):
            # Single-line forms like `Prerequisites = ...` were already handled above; multi-line block header here.
            if head == 'prerequisites' and len(parts) > 1:
                continue
            stack.append((parts[0], parts[1] if len(parts) > 1 else '', lineno))

    for blk, name, start_line in stack:
        errors.append(f'{label}:{start_line}: unclosed block {blk} {name} (missing End)')


def parse_order_file(order_path, errors):
    raw = open(order_path, 'rb').read()
    text = decode_ini_bytes(raw, order_path, errors)
    if text is None:
        return None
    target = None
    mode = 'sage'
    base = None
    files = []
    for lineno, raw_line in enumerate(text.splitlines(), 1):
        s = raw_line.strip()
        if not s:
            continue
        if s.startswith('#') or s.startswith(';'):
            m = re.match(r'^[#;]\s*(target|mode|base)\s*:\s*(.+?)\s*$', s, re.I)
            if m:
                k, v = m.group(1).lower(), m.group(2).strip()
                if k == 'target':
                    target = v
                elif k == 'mode':
                    mode = v.lower()
                elif k == 'base':
                    base = v
            continue
        files.append((lineno, s))

    if not target:
        errors.append(f'{order_path}: missing "# target: Data\\INI\\..." header')
        return None
    norm_target = os.path.normpath(target)
    if os.path.isabs(norm_target) or norm_target.startswith('..'):
        errors.append(f'{order_path}: target must be a safe relative path under Contra_S\\Gameplay\\: {target}')
        return None
    if mode not in ('sections', 'sage'):
        errors.append(f'{order_path}: unsupported mode "{mode}" (expected "sections" or "sage")')
        return None
    if not files:
        errors.append(f'{order_path}: no input INI files listed')
        return None
    return {'target': norm_target, 'mode': mode, 'base': base, 'files': files}


def write_if_changed(path, data, check):
    rel = os.path.relpath(path, GAME)
    if os.path.exists(path) and open(path, 'rb').read() == data:
        print(f'unchanged  {rel}')
        return
    print(('would write ' if check else 'write      ') + rel)
    if check:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, path)


def build_categories(check, errors):
    if not os.path.isdir(SRC_INI):
        print(f'INFO       {os.path.relpath(SRC_INI, GAME)} not found - nothing to build')
        return 0

    built = 0
    for cat in sorted(os.listdir(SRC_INI), key=str.lower):
        cat_dir = os.path.join(SRC_INI, cat)
        if not os.path.isdir(cat_dir):
            continue
        order_path = os.path.join(cat_dir, '_order.txt')
        if not os.path.exists(order_path):
            errors.append(f'{os.path.relpath(cat_dir, GAME)}: missing _order.txt')
            continue
        meta = parse_order_file(order_path, errors)
        if meta is None:
            continue

        chunks = []
        seen_names = {}
        seen_files = set()

        if meta['base']:
            sys.path.insert(0, HERE)
            from build_worker_marker import effective_ini
            base_raw = effective_ini(meta['base'])
            if base_raw is None:
                errors.append(f'{order_path}: base "{meta["base"]}" not found in game archives')
                continue
            base_text = decode_ini_bytes(base_raw, f'archive:{meta["base"]}', errors)
            if base_text is None:
                continue
            if meta['mode'] == 'sage':
                validate_sage(base_text, f'archive:{meta["base"]}', seen_names, errors)
            chunks.append(base_text.rstrip('\r\n'))

        for lineno, fname in meta['files']:
            if fname.lower() in seen_files:
                errors.append(f'{order_path}:{lineno}: duplicate entry "{fname}" in _order.txt')
                continue
            seen_files.add(fname.lower())
            fpath = os.path.join(cat_dir, fname)
            rel_f = os.path.relpath(fpath, GAME)
            if not os.path.isfile(fpath):
                errors.append(f'{order_path}:{lineno}: missing file "{rel_f}"')
                continue
            text = decode_ini_bytes(open(fpath, 'rb').read(), rel_f, errors)
            if text is None:
                continue
            if meta['mode'] == 'sections':
                validate_sections(text, rel_f, seen_names, errors)
            else:
                validate_sage(text, rel_f, seen_names, errors)
            chunks.append(text.rstrip('\r\n'))

        # Warn if there are stray .ini files in the category folder not listed in _order.txt
        for name in sorted(os.listdir(cat_dir), key=str.lower):
            if name.lower().endswith('.ini') and name.lower() not in seen_files:
                print(f'WARNING    unlisted file in {os.path.relpath(cat_dir, GAME)}: {name}')

        if errors:
            continue

        out_text = '\r\n\r\n'.join(chunks) + '\r\n'
        out_bytes = out_text.encode('utf-8')
        out_path = os.path.join(GAMEPLAY, meta['target'])
        write_if_changed(out_path, out_bytes, check)
        built += 1

    return built


def main():
    check = '--check' in sys.argv
    errors = []
    built = build_categories(check, errors)

    if errors:
        print(f'ERROR: INI validation failed ({len(errors)} issue(s)):', file=sys.stderr)
        for e in errors:
            print('  ' + e, file=sys.stderr)
        sys.exit(1)

    print(f'OK: {built} category file(s) validated' + (' (check only)' if check else ' -> Contra_S\\Gameplay\\'))


if __name__ == '__main__':
    main()
