# Contra_S: marker above GLA workers and dozers ("щоб не втрачати з поля зору робочих"),
# visible only to their owner ("на ворожій техніці цього трикутника не має бути").
#
# Reads the ORIGINAL Contra INI files from the game archives (they are never changed) and writes
# modified copies into Contra_S\Gameplay\, plus the marker model. Run again after a Contra update:
#     python Contra_S\Tools\build_worker_marker.py
#
# How it works: every target object gets a second draw module
#     Draw = W3DScienceModelDraw ModuleTag_ContraS_Marker
#       RequiredScience = SCIENCE_<its general>
# The engine draws that module only for a local player who has that science (W3DScienceModelDraw,
# same trick Contra uses for GLA salvage crates). Every playable general has its own science
# (SCIENCE_DEMO, SCIENCE_TANK, ...), so an enemy sees no marker unless he plays the same general.
# The model is a flat hammer + wrench picture that always faces the camera (own W3D + TGA written below).
#
# The same object files also get the China Infantry General's "protective gear" upgrade (contra_hazmat.py), so this
# script writes both changes; run it after a change in either.
import os, re, struct, sys

import contra_hazmat

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(GAME, 'Contra_S', 'Gameplay')
BS = chr(92)

MODEL_PREFIX = 'CSWRKMK'     # W3D model / file name = prefix + GeometryHeight*10, e.g. CSWRKMK120
ICON_SIZE = 9.0              # icon width = height (world units)
# The engine draws the health bar at GeometryHeight + 10 above the unit (Object::getHealthBoxPosition),
# so each unit gets the icon GAP units above its own health bar: it never covers the bar.
BAR_ABOVE = 10.0
GAP = 5.0                    # health bar -> bottom edge of the icon (world units)
DEFAULT_HEIGHT = 15.0        # used only if an object has no GeometryHeight of its own
TEXTURE = 'ContraS_HammerWrench.tga'   # hammer + wrench picture, Art\Textures (make_texture below)

# object -> science of the general that owns it (AI-only Boss general is left out on purpose:
# its units would be marked for every player of the same faction)
TARGETS = {
    'Aslt_GLAInfantryWorker': 'SCIENCE_ASLT',
    'Chem_GLAInfantryWorker': 'SCIENCE_CHEM',
    'Demo_GLAInfantryWorker': 'SCIENCE_DEMO',
    'Slth_GLAInfantryWorker': 'SCIENCE_SLTH',
    'AirF_AmericaVehicleDozer': 'SCIENCE_AIRF',
    'Cybr_AmericaVehicleDozer': 'SCIENCE_CYBR',
    'Lazr_AmericaVehicleDozer': 'SCIENCE_LAZR',
    'SupW_AmericaVehicleDozer': 'SCIENCE_SUPW',
    'SupW_AmericaVehicleHeavyDozer': 'SCIENCE_SUPW',
    'Flam_ChinaVehicleDozer': 'SCIENCE_FLAM',
    'Infa_ChinaVehicleDozer': 'SCIENCE_INFA',
    'Nuke_ChinaVehicleDozer': 'SCIENCE_NUKE',
    'Tank_ChinaVehicleDozer': 'SCIENCE_TANK',
}

# files produced by older versions of this script (particle marker) - removed on every run
OBSOLETE = [os.path.join(OUT, 'Data', 'INI', 'ParticleSystem.ini'),
            os.path.join(OUT, 'Art', 'Textures', 'ContraS_WorkerMarker.tga'),
            os.path.join(OUT, 'Art', 'W3D', 'CSWRKMARK.w3d')]

# ------------------------------------------------------------------ archives (first one wins)
ORDER = ['!!ContraXBeta2_Patch1', '!ContraXBeta2_AI', '!ContraXBeta2_GameData', '!ContraXBeta2_INI', 'INIZH']

def pick(base):
    for ext in ('.big', '.ctr'):
        p = os.path.join(GAME, base + ext)
        if os.path.exists(p):
            return p

def entries(path):
    with open(path, 'rb') as h:
        hd = h.read(16)
        n, hs = struct.unpack('>II', hd[8:16])
        data = h.read(hs - 16)
    p = 0
    for _ in range(n):
        off, sz = struct.unpack('>II', data[p:p + 8]); p += 8
        e = data.index(b'\0', p)
        yield data[p:e].decode('latin1'), off, sz
        p = e + 1

def effective_ini():
    seen = {}
    for base in ORDER:
        path = pick(base)
        if not path:
            continue
        for name, off, sz in entries(path):
            k = name.lower()
            if k.startswith('data' + BS + 'ini' + BS) and k.endswith('.ini') and k not in seen:
                seen[k] = (path, name, off, sz)
    return seen

def read(rec):
    with open(rec[0], 'rb') as h:
        h.seek(rec[2])
        return h.read(rec[3]).decode('latin1')

def write(rel, data):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)

# ------------------------------------------------------------------ object INI patching
def marker_module(science, model):
    lines = ['',
             '  ; Contra_S: marker above the worker, drawn only for players who have ' + science,
             '  Draw = W3DScienceModelDraw ModuleTag_ContraS_Marker',
             '    RequiredScience = ' + science,
             '    DefaultConditionState',
             '      Model = ' + model,
             '    End',
             '  End']
    return lines

def model_for(block):
    # icon model matching the object's own GeometryHeight (first one = main geometry)
    m = re.search(r'^\s*GeometryHeight\s*=\s*([0-9.]+)', '\n'.join(block), re.M)
    height = float(m.group(1)) if m else DEFAULT_HEIGHT
    return MODEL_PREFIX + str(round(height * 10)), height + BAR_ABOVE + GAP + ICON_SIZE / 2

MODELS = {}                  # model name -> icon centre height, filled while patching

def patch_file(text, wanted):
    nl = '\r\n' if '\r\n' in text else '\n'
    lines = text.split(nl)
    done = []
    i = 0
    while i < len(lines):
        m = re.match(r'^(Object|ObjectReskin)\s+(\S+)', lines[i])
        if m and m.group(2) in wanted:
            name = m.group(2)
            j = i + 1
            while j < len(lines) and not re.match(r'^End\b', lines[j]):
                j += 1
            if any('ModuleTag_ContraS_Marker' in l for l in lines[i:j]):
                raise SystemExit('already patched: ' + name)
            # insert right before the object's own End
            model, icon_z = model_for(lines[i:j])
            MODELS[model] = icon_z
            new = marker_module(wanted[name], model)
            lines[j:j] = new
            done.append(name)
            i = j + len(new) + 1
            continue
        i += 1
    return nl.join(lines), done

# ------------------------------------------------------------------ W3D model writer
def chunk(cid, payload, container=False):
    size = len(payload) | (0x80000000 if container else 0)
    return struct.pack('<II', cid, size) + payload

def name16(s):
    b = s.encode('ascii')[:15]
    return b + b'\0' * (16 - len(b))

def make_model(MODEL, ICON_Z):
    # One square plate that always faces the camera (W3D CAMERA_ALIGNED mesh: local +X points at
    # the camera, +Y = screen right, +Z = screen up), carrying the hammer + wrench texture.
    h = ICON_SIZE / 2
    verts = [(0.0, -h, -h), (0.0, h, -h), (0.0, h, h), (0.0, -h, h)]
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]     # file V = 1 is the top of the picture
    n = (1.0, 0.0, 0.0)
    tris = [((0, 1, 2), n, 0.0), ((0, 2, 3), n, 0.0)]
    vmin, vmax = (0.0, -h, -h), (0.0, h, h)
    radius = h * 2 ** 0.5

    mesh_name, cont = 'MARK', MODEL
    header = struct.pack('<II', 0x00040002, 0x00010000 | 0x00002000)   # version 4.2, CAMERA_ALIGNED + TWO_SIDED
    header += name16(mesh_name) + name16(cont)
    header += struct.pack('<9I', len(tris), len(verts), 1, 0, 0, 0, 0, 7, 1)   # channels: pos, normal, uv
    header += struct.pack('<3f3f3ff', *vmin, *vmax, 0.0, 0.0, 0.0, radius)
    assert len(header) == 116

    body = chunk(0x1F, header)
    body += chunk(0x02, b''.join(struct.pack('<3f', *v) for v in verts))
    body += chunk(0x03, b''.join(struct.pack('<3f', *n) for _ in verts))
    body += chunk(0x20, b''.join(struct.pack('<3II3ff', *t[0], 0, *t[1], t[2]) for t in tris))
    body += chunk(0x22, b''.join(struct.pack('<I', i) for i in range(len(verts))))
    body += chunk(0x28, struct.pack('<4I', 1, 1, 1, 1))          # passes, vertex materials, shaders, textures
    # unlit: black ambient/diffuse + white emissive, so the texture shows its own colours day and night
    vm_info = struct.pack('<I', 0)
    vm_info += bytes((0, 0, 0, 0)) + bytes((0, 0, 0, 0))          # ambient, diffuse
    vm_info += bytes((0, 0, 0, 0)) + bytes((255, 255, 255, 0))    # specular, emissive
    vm_info += struct.pack('<3f', 0.0, 1.0, 0.0)                  # shininess, opacity, translucency
    vmat = chunk(0x2C, b'ContraS icon\0') + chunk(0x2D, vm_info)
    body += chunk(0x2A, chunk(0x2B, vmat, True), True)
    # depth tested, no depth write, alpha blend (SRC_ALPHA, ONE_MINUS_SRC_ALPHA), textured
    body += chunk(0x29, bytes.fromhex('03000005000100020100000000000000'))
    body += chunk(0x30, chunk(0x31, chunk(0x32, TEXTURE.encode('ascii') + b'\0'), True), True)
    stage = chunk(0x49, struct.pack('<I', 0)) + chunk(0x4A, b''.join(struct.pack('<2f', *uv) for uv in uvs))
    mpass = chunk(0x39, struct.pack('<I', 0)) + chunk(0x3A, struct.pack('<I', 0)) + chunk(0x48, stage, True)
    body += chunk(0x38, mpass, True)
    mesh = chunk(0x00, body, True)

    # hierarchy: RootTransform + pivot for the plate at ICON_Z
    hh = struct.pack('<I', 0x00040001) + name16(MODEL) + struct.pack('<I3f', 2, 0, 0, 0)
    def pivot(name, parent, t):
        return name16(name) + struct.pack('<i3f3f4f', parent, *t, 0, 0, 0, 0, 0, 0, 1)
    piv = pivot('ROOTTRANSFORM', -1, (0, 0, 0)) + pivot(mesh_name, 0, (0, 0, ICON_Z))
    ident = struct.pack('<12f', 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0)
    hier = chunk(0x100, chunk(0x101, hh) + chunk(0x102, piv) + chunk(0x103, ident * 2), True)

    # HLOD binding the mesh to pivot 1
    hl = struct.pack('<II', 0x00010000, 1) + name16(MODEL) + name16(MODEL)
    sub_name = (cont + '.' + mesh_name).encode('ascii')
    sub_obj = struct.pack('<I', 1) + sub_name + b'\0' * (32 - len(sub_name))
    lod = chunk(0x703, struct.pack('<If', 1, 3.4028234663852886e38)) + chunk(0x704, sub_obj)
    hlod = chunk(0x700, chunk(0x701, hl) + chunk(0x702, lod, True), True)
    return hier + mesh + hlod

# ------------------------------------------------------------------ texture: sledge hammer over a wrench
# Shapes are signed distance fields on a 128 grid (y down); the user picked this design (concept 2).
FILL = (118, 232, 64)        # icon green
INK = (10, 26, 6)            # outline
INK_W = 3.5                  # outline width on the 128 grid
R2 = 1 / 2 ** 0.5

def _box(p, c, ax, hl, hw, r=0.0):
    dx, dy = p[0] - c[0], p[1] - c[1]
    a = dx * ax[0] + dy * ax[1]
    b = -dx * ax[1] + dy * ax[0]
    qx, qy = abs(a) - hl + r, abs(b) - hw + r
    return (max(qx, 0) ** 2 + max(qy, 0) ** 2) ** 0.5 + min(max(qx, qy), 0) - r

def _seg(p, a, b, hw, r=0.0):
    ln = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
    return _box(p, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), ((b[0] - a[0]) / ln, (b[1] - a[1]) / ln), ln / 2, hw, r)

def _circ(p, c, r):
    return ((p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2) ** 0.5 - r

def _at(c, ax, t):
    return (c[0] + ax[0] * t, c[1] + ax[1] * t)

def _wrench(p):
    top, bot, out = (34, 34), (100, 100), (-R2, -R2)
    handle = _seg(p, _at(top, (R2, R2), 14), _at(bot, out, 8), 6.5, 3)
    # open jaw: the slot runs well past the head so its mouth is cut clean (no line across it)
    jaw = max(_circ(p, top, 19), -_box(p, _at(top, out, 19), out, 23, 7))
    ring = max(_circ(p, bot, 13), -_circ(p, bot, 6))
    return min(handle, jaw, ring)

def _hammer(p):
    bot, top, up, side = (24, 104), (86, 42), (R2, -R2), (R2, R2)
    hc = _at(top, up, 2)
    return min(_seg(p, bot, top, 7, 3), _box(p, hc, side, 27, 14, 3), _box(p, hc, side, 7, 15.5, 1.5))

def icon_pixels(size=128):
    k, S = 128 / size, 4
    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            acc = [0.0, 0.0, 0.0, 0.0]
            for sy in range(S):
                for sx in range(S):
                    p = ((x + (sx + 0.5) / S) * k, (y + (sy + 0.5) / S) * k)
                    col, a = INK, 0.0
                    for shape in (_wrench, _hammer):              # back to front
                        d = shape(p)
                        for c, w in ((INK, d - INK_W), (FILL, d)):
                            w = min(1.0, max(0.0, 0.5 - w / k))
                            if w > 0:
                                col = tuple(col[i] * (1 - w) + c[i] * w for i in range(3)) if a > 0 else c
                                a += w * (1 - a)
                    for i in range(3):
                        acc[i] += col[i] * a
                    acc[3] += a
            a = acc[3]
            # transparent pixels keep the outline colour, so filtering never adds a light fringe
            row.append(tuple(acc[i] / a for i in range(3)) + (a / (S * S),) if a else INK + (0.0,))
        rows.append(row)
    return rows                                                  # top row first

def make_texture():
    rows = icon_pixels(128)
    out = bytearray(struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, 128, 128, 32, 8))
    for row in reversed(rows):                                   # TGA: bottom row first
        for r, g, b, a in row:
            out += bytes((round(b), round(g), round(r), round(a * 255)))
    return bytes(out)

# ------------------------------------------------------------------ main
def main():
    for p in OBSOLETE:
        if os.path.exists(p):
            os.remove(p)
            print('removed old', os.path.relpath(p, GAME))
    db = effective_ini()
    wanted = dict(TARGETS)
    obj_dir = os.path.join(OUT, 'Data', 'INI', 'Object')
    for k, rec in sorted(db.items()):
        if not k.startswith('data' + BS + 'ini' + BS + 'object' + BS):
            continue
        text, hazmat = contra_hazmat.patch_text(read(rec))
        for name in hazmat:
            print('%-26s %-30s protective gear' % (rec[1].split(BS)[-1], name))
        if not hazmat and not any(re.search(r'^(Object|ObjectReskin)\s+' + re.escape(t) + r'\b', text, re.M) for t in wanted):
            # a file this script wrote earlier but no longer needs (e.g. Boss files)
            old = os.path.join(OUT, rec[1])
            if os.path.exists(old) and 'ContraS_' in open(old, encoding='latin1').read():
                os.remove(old)
                print('removed old', rec[1])
            continue
        new, done = patch_file(text, wanted)
        for name in done:
            print('%-26s %-30s %s' % (rec[1].split(BS)[-1], name, wanted[name]))
            del wanted[name]
        write(rec[1], new.encode('latin1'))
    if wanted:
        print('NOT FOUND:', sorted(wanted))
    for rel in contra_hazmat.support_files(db, read, OUT):
        print('protective gear', rel)
    w3d_dir = os.path.join(OUT, 'Art', 'W3D')
    if os.path.isdir(w3d_dir):
        for f in os.listdir(w3d_dir):                 # icon models no object uses any more
            if f.upper().startswith(MODEL_PREFIX) and f[:-4].upper() not in MODELS:
                os.remove(os.path.join(w3d_dir, f))
                print('removed old Art' + BS + 'W3D' + BS + f)
    for model, icon_z in sorted(MODELS.items()):
        write(os.path.join('Art', 'W3D', model + '.w3d'), make_model(model, icon_z))
        print('model Art' + BS + 'W3D' + BS + model + '.w3d  icon centre at %.1f' % icon_z)
    write(os.path.join('Art', 'Textures', TEXTURE), make_texture())
    print('texture Art' + BS + 'Textures' + BS + TEXTURE)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
