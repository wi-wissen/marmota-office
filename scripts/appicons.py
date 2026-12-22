#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Icons of the windows: suite, documents, spreadsheets, presentations (see desktop/kinds.cjs).

appicons.py <icons/app> <target>    writes <kind>.png (Linux, from gnome/) and <kind>.ico (Windows)
"""
import pathlib, struct, sys, zlib


def read(data):
    """Rows of (r, g, b, a) from an 8-bit RGBA PNG."""
    width, height, depth, colour, _, _, interlace = struct.unpack('>IIBBBBB', data[16:29])
    assert (depth, colour, interlace) == (8, 6, 0), 'expected an 8-bit RGBA PNG'
    at, packed = 8, b''
    while at < len(data):
        size, kind = struct.unpack('>I4s', data[at:at + 8])
        if kind == b'IDAT': packed += data[at + 8:at + 8 + size]
        at += size + 12
    raw, stride, before, rows = zlib.decompress(packed), width * 4, bytearray(width * 4), []
    for y in range(height):
        start = y * (stride + 1); rule, line = raw[start], bytearray(raw[start + 1:start + 1 + stride])
        for i in range(stride):
            a, b, c = line[i - 4] if i > 3 else 0, before[i], before[i - 4] if i > 3 else 0
            if rule == 1: line[i] = line[i] + a & 255
            elif rule == 2: line[i] = line[i] + b & 255
            elif rule == 3: line[i] = line[i] + (a + b >> 1) & 255
            elif rule == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c) & 255
        rows.append([tuple(line[i:i + 4]) for i in range(0, stride, 4)]); before = line
    return rows


def half(rows):
    def mix(*pixels):
        alpha = sum(p[3] for p in pixels)
        return (*(sum(p[n] * p[3] for p in pixels) // alpha if alpha else 0 for n in range(3)), alpha // 4)
    return [[mix(up[x], up[x + 1], down[x], down[x + 1]) for x in range(0, len(up), 2)] for up, down in zip(rows[::2], rows[1::2])]


def png(rows):
    chunk = lambda kind, data: struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    raw = b''.join(b'\0' + b''.join(bytes(p) for p in row) for row in rows)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', len(rows[0]), len(rows), 8, 6, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def ico(data):
    images, rows = [], read(data)
    while len(rows) > 16: rows = half(rows); images.append((len(rows), png(rows)))
    head, at = struct.pack('<HHH', 0, 1, len(images)), 6 + 16 * len(images)
    for size, image in images:
        head += struct.pack('<BBBBHHII', size & 255, size & 255, 0, 0, 1, 32, len(image), at); at += len(image)
    return head + b''.join(image for _, image in images)


def write(source, target):
    target.mkdir(parents=True, exist_ok=True)
    for kind in ('suite', 'documents', 'spreadsheets', 'presentations'):
        (target / (kind + '.png')).write_bytes((source / 'gnome' / (kind + '-512.png')).read_bytes())
        (target / (kind + '.ico')).write_bytes(ico((source / (kind + '-512.png')).read_bytes()))


if __name__ == '__main__': write(*map(pathlib.Path, sys.argv[1:3]))
