# Print the chunk tree of a W3D model. Read-only.
#     python Contra_S\Tools\w3d_dump.py CSWRKMARK.w3d          (looked up in Contra_S\Gameplay, then in game archives)
#     python Contra_S\Tools\w3d_dump.py path\to\file.w3d
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_worker_marker as b

NAMES = {0x0: 'MESH', 0x2: 'VERTICES', 0x3: 'VERTEX_NORMALS', 0xC: 'MESH_USER_TEXT', 0xE: 'VERTEX_INFLUENCES',
         0x1F: 'MESH_HEADER3', 0x20: 'TRIANGLES', 0x22: 'VERTEX_SHADE_INDICES', 0x23: 'PRELIT_UNLIT',
         0x28: 'MATERIAL_INFO', 0x29: 'SHADERS', 0x2A: 'VERTEX_MATERIALS', 0x2B: 'VERTEX_MATERIAL',
         0x2C: 'VERTEX_MATERIAL_NAME', 0x2D: 'VERTEX_MATERIAL_INFO', 0x30: 'TEXTURES', 0x31: 'TEXTURE',
         0x32: 'TEXTURE_NAME', 0x33: 'TEXTURE_INFO', 0x38: 'MATERIAL_PASS', 0x39: 'VERTEX_MATERIAL_IDS',
         0x3A: 'SHADER_IDS', 0x3B: 'DCG', 0x48: 'TEXTURE_STAGE', 0x49: 'TEXTURE_IDS', 0x4A: 'STAGE_TEXCOORDS',
         0x90: 'AABTREE', 0x100: 'HIERARCHY', 0x101: 'HIERARCHY_HEADER', 0x102: 'PIVOTS', 0x103: 'PIVOT_FIXUPS',
         0x200: 'ANIMATION', 0x700: 'HLOD', 0x701: 'HLOD_HEADER', 0x702: 'HLOD_LOD_ARRAY',
         0x703: 'HLOD_SUB_OBJECT_ARRAY_HEADER', 0x704: 'HLOD_SUB_OBJECT', 0x740: 'BOX'}

def cstr(b_):
    return b_.split(b'\0')[0].decode('latin1')

def walk(data, off, end, depth, out):
    while off + 8 <= end:
        cid, size = struct.unpack('<II', data[off:off + 8])
        sub = bool(size & 0x80000000)
        size &= 0x7FFFFFFF
        body = data[off + 8: off + 8 + size]
        extra = ''
        if cid == 0x1F:
            attrs = struct.unpack('<I', body[4:8])[0]
            nt, nv = struct.unpack('<II', body[40:48])
            mn, mx = struct.unpack('<3f', body[76:88]), struct.unpack('<3f', body[88:100])
            extra = ' attrs=%08x mesh=%s cont=%s tris=%d verts=%d min=%s max=%s' % (
                attrs, cstr(body[8:24]), cstr(body[24:40]), nt, nv, mn, mx)
        elif cid in (0x32, 0x2C):
            extra = ' ' + cstr(body)
        elif cid == 0x701:
            extra = ' name=%s hierarchy=%s' % (cstr(body[8:24]), cstr(body[24:40]))
        elif cid == 0x704:
            extra = ' bone=%d name=%s' % (struct.unpack('<I', body[:4])[0], cstr(body[4:36]))
        elif cid == 0x101:
            extra = ' name=%s pivots=%d' % (cstr(body[4:20]), struct.unpack('<I', body[20:24])[0])
        elif cid == 0x102:
            extra = ' ' + ', '.join('%s<-%d @(%.1f,%.1f,%.1f)' % ((cstr(body[i:i + 16]), struct.unpack('<i', body[i + 16:i + 20])[0])
                                     + struct.unpack('<3f', body[i + 20:i + 32])) for i in range(0, len(body), 60))
        elif cid == 0x2:
            vs = [struct.unpack('<3f', body[i:i + 12]) for i in range(0, len(body), 12)]
            extra = ' ' + ' '.join('(%.1f,%.1f,%.1f)' % v for v in vs[:8]) + (' ...' if len(vs) > 8 else '')
        elif cid in (0x29, 0x2D):
            extra = ' ' + body.hex()
        out.append('  ' * depth + '%s 0x%x %d%s' % (NAMES.get(cid, '?'), cid, size, extra))
        if sub:
            walk(data, off + 8, off + 8 + size, depth + 1, out)
        off += 8 + size

def load(arg):
    if os.path.exists(arg):
        return open(arg, 'rb').read()
    local = os.path.join(b.OUT, 'Art', 'W3D', arg)
    if os.path.exists(local):
        return open(local, 'rb').read()
    want = ('art' + b.BS + 'w3d' + b.BS + arg).lower()
    for f in sorted(os.listdir(b.GAME)):
        if f.lower().endswith(('.big', '.ctr')) and not f.startswith('!!!'):
            for n, o, s in b.entries(os.path.join(b.GAME, f)):
                if n.lower() == want:
                    with open(os.path.join(b.GAME, f), 'rb') as h:
                        h.seek(o)
                        return h.read(s)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    for arg in sys.argv[1:]:
        d = load(arg)
        print('=====', arg, len(d) if d else 'NOT FOUND')
        if d:
            out = []
            walk(d, 0, len(d), 0, out)
            print('\n'.join(out))
