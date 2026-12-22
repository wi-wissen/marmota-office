#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Ships Intos (https://github.com/muglug/intos), so that documents set in Aptos keep their line breaks.

The release already replaces Arial, Times New Roman, Courier New (Liberation), Arial Narrow (Liberation Sans Narrow),
Calibri (Carlito) and Cambria (Caladea) by fonts with the same widths. For Aptos it only has a similar one.

fonts.py <assets folder> <Intos folder with fonts/ and LICENSE.txt>   (files are checked in build.sh, see intos.sha256)
"""
import base64, json, pathlib, re, shutil, struct, sys

FAMILIES = {'Intos': 'Intos', 'Intos Display': 'IntosDisplay', 'Intos Narrow': 'IntosNarrow', 'Intos Serif': 'IntosSerif'}
# Weights that Intos does not have get the nearest one it has.
SUBSTITUTES = {'Aptos': 'Intos', 'Aptos Display': 'Intos Display', 'Aptos Narrow': 'Intos Narrow', 'Aptos Serif': 'Intos Serif',
               'Aptos SemiBold': 'Intos Semibold', 'Aptos Light': 'Intos', 'Aptos ExtraBold': 'Intos Semibold', 'Aptos Black': 'Intos Semibold'}
KEY = bytes([160, 102, 214, 32, 20, 150, 71, 250, 149, 105, 184, 80, 176, 65, 73, 72])  # the editor stores fonts like this


def store(data):
    head = bytes(b ^ KEY[i % 16] for i, b in enumerate(data[:32]))
    return head + data[32:]


def selection_record(data, family, path):
    """What the font selection of the editor knows about a font (CFontSelect.fromStream, version 2)."""
    count = struct.unpack_from('>H', data, 4)[0]
    tables = {data[12 + i * 16:16 + i * 16]: struct.unpack_from('>II', data, 20 + i * 16)[0] for i in range(count)}
    os2, hhea, post = tables[b'OS/2'], tables[b'hhea'], tables[b'post']
    average, weight, width, embedding = struct.unpack_from('>hHHH', data, os2 + 2)
    family_class = struct.unpack_from('>h', data, os2 + 30)[0]
    ranges, flags = struct.unpack_from('>4I', data, os2 + 42), struct.unpack_from('>H', data, os2 + 62)[0]
    ascent, descent, gap = struct.unpack_from('>3h', data, os2 + 68)
    pages, heights = struct.unpack_from('>2I', data, os2 + 78), struct.unpack_from('>2h', data, os2 + 86)
    units = struct.unpack_from('>H', data, tables[b'head'] + 18)[0]
    average, ascent, descent, gap, *heights = (int(v * 1000 / units) for v in (average, ascent, descent, gap, *heights))
    fixed = struct.unpack_from('>I', data, post + 12)[0] != 0
    text = lambda s: struct.pack('<i', len(s.encode())) + s.encode()
    body = (text(family) + struct.pack('<i', 0) + text(path) + struct.pack('<4i', 0, flags & 1, flags >> 5 & 1, fixed) +
            struct.pack('<i', 10) + data[os2 + 32:os2 + 42] + struct.pack('<6I', *ranges, *pages) +
            struct.pack('<2H8h', weight, width, family_class, 1, average, ascent, descent, gap, *heights) + struct.pack('<H', embedding))
    return struct.pack('<i', len(body) + 4) + body


def main(assets, intos):
    index = assets / 'sdkjs/common/AllFonts.js'
    text = index.read_text('utf8')
    assert '"Intos"' not in text and 'window["__all_fonts_js_version__"] = 2;' in text
    pattern = lambda name: re.compile(r'(window\["%s"\]\s*=\s*)(\[.*?\]);' % name, re.S)
    files, infos = (json.loads(pattern(n).search(text)[2]) for n in ('__fonts_files', '__fonts_infos'))
    selection_text = re.compile(r'(window\["g_fonts_selection_bin"\]\s*=\s*")([^"]*)"')
    selection = base64.b64decode(selection_text.search(text)[2])
    records = []

    def add(family, name):
        source = intos / 'fonts' / (name + '.ttf')
        if not source.exists(): return [-1, -1]
        data, number = source.read_bytes(), '%03d' % len(files)
        target = assets / 'fonts' / number
        assert not target.exists(), target
        target.write_bytes(store(data)); files.append(number)
        records.append(selection_record(data, family, '/intos/%s.ttf' % name))
        return [int(number), 0]

    for family, name in FAMILIES.items():
        infos.append([family] + sum((add(family, name + '-' + s) for s in ('Regular', 'Italic', 'Bold', 'BoldItalic')), []))
    infos.append(['Intos Semibold', *add('Intos Semibold', 'Intos-Semibold'), *add('Intos Semibold', 'Intos-SemiboldItalic'), -1, -1, -1, -1])
    selection = struct.pack('<i', struct.unpack_from('<i', selection)[0] + len(records)) + selection[4:] + b''.join(records)

    dump = lambda value: json.dumps(value, separators=(',', ':'), ensure_ascii=False)
    text = pattern('__fonts_files').sub(lambda m: m[1] + dump(files) + ';', text)
    text = pattern('__fonts_infos').sub(lambda m: m[1] + dump(infos) + ';', text)
    text = selection_text.sub(lambda m: m[1] + base64.b64encode(selection).decode() + '"', text)
    index.write_text(text, 'utf8', newline='')

    old = 'Aptos:["Roboto Metric"],"Aptos Display":["Roboto Metric"],'
    new = ''.join('%s:["%s"],' % (json.dumps(a), b) for a, b in SUBSTITUTES.items())
    for file in assets.glob('sdkjs/*/sdk-all*.js'):
        code = file.read_text('utf8')
        if 'FD_Substitutes={' not in code: continue
        assert code.count(old) == 1, file
        file.write_text(code.replace(old, new), 'utf8', newline='')
    licence = assets / 'licenses/fonts/intos/LICENSE.txt'
    licence.parent.mkdir(parents=True)
    shutil.copyfile(intos / 'LICENSE.txt', licence)
    print('fonts added: %d' % len(records))


if __name__ == '__main__': main(*(pathlib.Path(a).resolve() for a in sys.argv[1:3]))
