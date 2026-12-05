"""Write a vbaProject.bin from VBA source, following [MS-OVBA] and [MS-CFB].

The project carries source only: _VBA_PROJECT has version 0xFFFF and no performance
cache, so Office compiles the modules from source when the workbook is opened.
Source must be ASCII (the project code page is 1252).
"""
import random
import struct
import uuid

ENDOFCHAIN, FREESECT, FATSECT, NOSTREAM = 0xFFFFFFFE, 0xFFFFFFFF, 0xFFFFFFFD, 0xFFFFFFFF


# ---------------------------------------------------------------- compression (2.4.1)
def _copy_token_help(diff):
    bit_count = max(4, (diff - 1).bit_length())
    length_mask = 0xFFFF >> bit_count
    return bit_count, length_mask + 3


def _compress_chunk(data, start, end):
    body = bytearray()
    pos = start
    index = {}                      # 3-byte prefix -> positions inside this chunk
    def remember(p):
        if p + 3 <= end:
            index.setdefault(data[p:p + 3], []).append(p)
    while pos < end:
        flag_at = len(body)
        body.append(0)
        flags = 0
        for bit in range(8):
            if pos >= end:
                break
            best_len, best_off = 0, 0
            bit_count, max_len = _copy_token_help(pos - start)
            if pos - start > 0 and pos + 3 <= end:
                for cand in reversed(index.get(data[pos:pos + 3], [])):
                    length = 0
                    while pos + length < end and length < max_len and data[cand + length] == data[pos + length]:
                        length += 1
                    if length > best_len:
                        best_len, best_off = length, pos - cand
                        if length == max_len:
                            break
            if best_len >= 3:
                token = ((best_off - 1) << (16 - bit_count)) | (best_len - 3)
                body += struct.pack('<H', token)
                flags |= 1 << bit
                for p in range(pos, pos + best_len):
                    remember(p)
                pos += best_len
            else:
                body.append(data[pos])
                remember(pos)
                pos += 1
        body[flag_at] = flags
    if len(body) > 4096:
        if end - start != 4096:
            raise ValueError('chunk does not compress')
        return struct.pack('<H', 0x0FFF | (0b011 << 12)) + bytes(data[start:end])
    return struct.pack('<H', ((len(body) - 1) & 0x0FFF) | (0b011 << 12) | 0x8000) + bytes(body)


def compress(data):
    out = bytearray(b'\x01')
    for start in range(0, len(data), 4096):
        out += _compress_chunk(data, start, min(start + 4096, len(data)))
    return bytes(out)


def decompress(buf):
    assert buf[0] == 1
    out = bytearray()
    pos = 1
    while pos < len(buf):
        header = struct.unpack_from('<H', buf, pos)[0]
        size = (header & 0x0FFF) + 3
        compressed = header & 0x8000
        chunk = buf[pos + 2:pos + size]
        pos += size
        start = len(out)
        if not compressed:
            out += chunk
            continue
        i = 0
        while i < len(chunk):
            flags = chunk[i]; i += 1
            for bit in range(8):
                if i >= len(chunk):
                    break
                if flags & (1 << bit):
                    token = struct.unpack_from('<H', chunk, i)[0]; i += 2
                    bit_count, _ = _copy_token_help(len(out) - start)
                    length = (token & (0xFFFF >> bit_count)) + 3
                    offset = (token >> (16 - bit_count)) + 1
                    for _ in range(length):
                        out.append(out[-offset])
                else:
                    out.append(chunk[i]); i += 1
    return bytes(out)


# ---------------------------------------------------------------- project parts
def _rec(rid, data=b''):
    return struct.pack('<HI', rid, len(data)) + data


def _dir_stream(modules, codepage=1252):
    b = bytearray()
    b += _rec(0x0001, struct.pack('<I', 1))                    # syskind win32
    b += _rec(0x0002, struct.pack('<I', 0x409))                # lcid
    b += _rec(0x0014, struct.pack('<I', 0x409))                # lcid invoke
    b += _rec(0x0003, struct.pack('<H', codepage))             # code page
    b += _rec(0x0004, b'VBAProject')                           # name
    b += _rec(0x0005) + struct.pack('<HI', 0x0040, 0)          # docstring
    b += _rec(0x0006) + struct.pack('<HI', 0x003D, 0)          # help file
    b += _rec(0x0007, struct.pack('<I', 0))                    # help context
    b += _rec(0x0008, struct.pack('<I', 0))                    # lib flags
    b += struct.pack('<HIIH', 0x0009, 4, 0x5B4E2A1C & 0xFFFF, 1)  # version
    b += _rec(0x000C) + struct.pack('<HI', 0x003C, 0)          # constants
    # reference: OLE Automation (stdole)
    name = b'stdole'
    name_u = 'stdole'.encode('utf-16-le')
    b += _rec(0x0016, name) + struct.pack('<HI', 0x003E, len(name_u)) + name_u
    libid = rb'*\G{00020430-0000-0000-C000-000000000046}#2.0#0#C:\Windows\System32\stdole2.tlb#OLE Automation'
    b += _rec(0x000D, struct.pack('<I', len(libid)) + libid + struct.pack('<IH', 0, 0))
    b += struct.pack('<HIH', 0x000F, 2, len(modules))          # module count
    b += struct.pack('<HIH', 0x0013, 2, 0xFFFF)                # project cookie
    for m in modules:
        n = m['name'].encode('ascii')
        nu = m['name'].encode('utf-16-le')
        b += _rec(0x0019, n)
        b += _rec(0x0047, nu)
        b += _rec(0x001A, n) + struct.pack('<HI', 0x0032, len(nu)) + nu
        b += _rec(0x001C) + struct.pack('<HI', 0x0048, 0)
        b += _rec(0x0031, struct.pack('<I', 0))                # text offset: source starts the stream
        b += _rec(0x001E, struct.pack('<I', 0))
        b += _rec(0x002C, struct.pack('<H', 0xFFFF))
        b += struct.pack('<HI', 0x0021 if m['kind'] == 'std' else 0x0022, 0)
        b += struct.pack('<HI', 0x002B, 0)                     # module terminator
    b += struct.pack('<HI', 0x0010, 0)                         # dir terminator
    return bytes(b)


def _encrypt(data, project_id, rng):
    """[MS-OVBA] 2.4.3.2 data encryption, returned as upper-case hex."""
    seed = rng.randrange(256)
    version, proj_key = 2, sum(project_id.encode('ascii')) & 0xFF
    out = [seed, seed ^ version, seed ^ proj_key]
    unenc1, enc1, enc2 = proj_key, seed ^ proj_key, seed ^ version
    for _ in range((seed & 6) // 2):
        temp = rng.randrange(256)
        e = temp ^ ((enc2 + unenc1) & 0xFF)
        out.append(e); enc2, enc1, unenc1 = enc1, e, temp
    for byte in struct.pack('<I', len(data)) + data:
        e = byte ^ ((enc2 + unenc1) & 0xFF)
        out.append(e); enc2, enc1, unenc1 = enc1, e, byte
    return ''.join('%02X' % x for x in out)


def _project_stream(modules, project_id, rng):
    lines = [f'ID="{project_id}"']
    for m in modules:
        if m['kind'] == 'doc':
            lines.append(f"Document={m['name']}/&H00000000")
    for m in modules:
        if m['kind'] == 'std':
            lines.append(f"Module={m['name']}")
    cmg = _encrypt(b'\x00\x00\x00\x00', project_id, rng)   # protection state: none
    dpb = _encrypt(b'\x00', project_id, rng)                # no password
    gc = _encrypt(b'\xff', project_id, rng)                 # project visible
    lines += ['Name="VBAProject"', 'HelpContextID="0"', 'VersionCompatible32="393222000"',
              f'CMG="{cmg}"', f'DPB="{dpb}"', f'GC="{gc}"',
              '', '[Host Extender Info]',
              '&H00000001={3832D640-CF90-11CF-8E43-00A0C911005A};VBE;&H00000000',
              '', '[Workspace]']
    lines += [f"{m['name']}=0, 0, 0, 0, C" for m in modules]
    return ('\r\n'.join(lines) + '\r\n').encode('cp1252')


def _projectwm(modules):
    b = bytearray()
    for m in modules:
        b += m['name'].encode('ascii') + b'\x00' + m['name'].encode('utf-16-le') + b'\x00\x00'
    return bytes(b + b'\x00\x00')


DOC_ATTRS = {
    'workbook': '0{00020819-0000-0000-C000-000000000046}',
    'sheet': '0{00020820-0000-0000-C000-000000000046}',
}


def module_source(m):
    if m['kind'] == 'std':
        head = [f'Attribute VB_Name = "{m["name"]}"']
    else:
        head = [f'Attribute VB_Name = "{m["name"]}"', f'Attribute VB_Base = "{DOC_ATTRS[m["base"]]}"',
                'Attribute VB_GlobalNameSpace = False', 'Attribute VB_Creatable = False',
                'Attribute VB_PredeclaredId = True', 'Attribute VB_Exposed = True',
                'Attribute VB_TemplateDerived = False', 'Attribute VB_Customizable = True']
    text = '\r\n'.join(head + m['code'].replace('\r\n', '\n').split('\n'))
    if not text.endswith('\r\n'):
        text += '\r\n'
    return text.encode('ascii')          # raises on any non-ASCII character


# ---------------------------------------------------------------- compound file (MS-CFB v3)
def _cfb(root_children):
    """root_children: list of (name, bytes) streams or (name, [children]) storages."""
    entries = [{'name': 'Root Entry', 'type': 5, 'children': []}]
    def add(parent, items):
        for name, payload in items:
            e = {'name': name}
            entries.append(e)
            parent['children'].append(len(entries) - 1)
            if isinstance(payload, list):
                e.update(type=1, children=[])
                add(e, payload)
            else:
                e.update(type=2, data=payload)
    add(entries[0], root_children)

    def key(i):
        n = entries[i]['name']
        return (len(n), n.upper())
    for e in entries:
        e.setdefault('left', NOSTREAM); e.setdefault('right', NOSTREAM)
        e.setdefault('child', NOSTREAM); e.setdefault('color', 1)
    for e in entries:
        if e['type'] in (1, 5) and e['children']:
            kids = sorted(e['children'], key=key)
            depth = {}
            def build(lst, d):
                if not lst:
                    return NOSTREAM
                mid = len(lst) // 2
                node = lst[mid]; depth[node] = d
                entries[node]['left'] = build(lst[:mid], d + 1)
                entries[node]['right'] = build(lst[mid + 1:], d + 1)
                return node
            e['child'] = build(kids, 1)
            deepest = max(depth.values())
            perfect = len(kids) == 2 ** deepest - 1
            for node, d in depth.items():
                entries[node]['color'] = 0 if (d == deepest and not perfect) else 1

    # place stream data
    mini, minifat, big = bytearray(), [], []
    for e in entries:
        if e['type'] != 2:
            continue
        data = e['data']
        if len(data) < 4096:
            if not data:
                e['start'] = ENDOFCHAIN
                continue
            first = len(mini) // 64
            n = (len(data) + 63) // 64
            minifat += [first + k + 1 for k in range(n - 1)] + [ENDOFCHAIN]
            mini += data + b'\x00' * (n * 64 - len(data))
            e['start'] = first
        else:
            big.append(e)
    n_dir = (len(entries) * 128 + 511) // 512
    n_minifat = (len(minifat) * 4 + 511) // 512
    n_mini = (len(mini) + 511) // 512
    n_big = sum((len(e['data']) + 511) // 512 for e in big)
    others = n_dir + n_minifat + n_mini + n_big
    n_fat = 1
    while (others + n_fat + 127) // 128 > n_fat:
        n_fat += 1
    assert n_fat <= 109
    fat = [FATSECT] * n_fat
    def chain(count):
        start = len(fat)
        fat.extend(start + k + 1 for k in range(count - 1))
        fat.append(ENDOFCHAIN)
        return start
    dir_start = chain(n_dir)
    minifat_start = chain(n_minifat) if n_minifat else ENDOFCHAIN
    mini_start = chain(n_mini) if n_mini else ENDOFCHAIN
    for e in big:
        e['start'] = chain((len(e['data']) + 511) // 512)
    fat += [FREESECT] * (n_fat * 128 - len(fat))
    entries[0]['start'], entries[0]['size'] = mini_start, len(mini)

    def dirent(e):
        name = e['name'].encode('utf-16-le')
        size = e.get('size', len(e.get('data', b'')))
        start = e.get('start', 0) if e['type'] != 1 else 0
        return (name + b'\x00' * (64 - len(name)) + struct.pack('<HBB', len(name) + 2, e['type'], e['color'])
                + struct.pack('<III', e['left'], e['right'], e['child']) + b'\x00' * 16 + struct.pack('<I', 0)
                + b'\x00' * 16 + struct.pack('<IQ', start, size if e['type'] != 1 else 0))
    empty = (b'\x00' * 64 + struct.pack('<HBB', 0, 0, 0) + struct.pack('<III', NOSTREAM, NOSTREAM, NOSTREAM)
             + b'\x00' * 36 + struct.pack('<IQ', 0, 0))
    dirs = b''.join(dirent(e) for e in entries)
    dirs += empty * (n_dir * 4 - len(entries))

    header = bytearray(b'\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1' + b'\x00' * 16)
    header += struct.pack('<HHHHH', 0x003E, 0x0003, 0xFFFE, 9, 6) + b'\x00' * 6
    header += struct.pack('<IIIIIIIII', 0, n_fat, dir_start, 0, 4096, minifat_start, n_minifat, ENDOFCHAIN, 0)
    difat = list(range(n_fat)) + [FREESECT] * (109 - n_fat)
    header += struct.pack('<109I', *difat)
    assert len(header) == 512

    def pad(b):
        return b + b'\x00' * (-len(b) % 512)
    body = struct.pack(f'<{len(fat)}I', *fat) + pad(dirs)
    if n_minifat:
        slots = n_minifat * 128
        body += struct.pack(f'<{slots}I', *(minifat + [FREESECT] * (slots - len(minifat))))
    if n_mini:
        body += pad(bytes(mini))
    for e in big:
        body += pad(e['data'])
    return bytes(header) + body


def build_vba_project(modules, seed=7):
    """modules: [{'name': 'Module1', 'kind': 'std'|'doc', 'base': 'workbook'|'sheet', 'code': str}]"""
    rng = random.Random(seed)
    project_id = '{' + str(uuid.UUID(int=rng.getrandbits(128))).upper() + '}'
    vba = [('_VBA_PROJECT', b'\xCC\x61\xFF\xFF\x00\x03\x00'),
           ('dir', compress(_dir_stream(modules)))]
    for m in modules:
        vba.append((m['name'], compress(module_source(m))))
    return _cfb([('VBA', vba), ('PROJECT', _project_stream(modules, project_id, rng)),
                 ('PROJECTwm', _projectwm(modules))])
