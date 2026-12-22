#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Write the toolbar icons of the theme from Colibre (icons/map.json) and our own drawings (icons/own/).

Usage: icons.py <theme>/assets/icons/toolbar
Colours that carry no meaning (outline, paper, grey) become CSS variables, so that one icon works on
light and on dark backgrounds. Icons without an entry keep the upstream drawing (icons/missing.json).
"""
import json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent.parent / 'icons'
OUT = pathlib.Path(sys.argv[1])
VARS = {'#3a3a38': '--marmota-ink', '#fafafa': '--marmota-paper', '#fff': '--marmota-paper', '#ffffff': '--marmota-paper',
        '#797774': '--marmota-grey', '#c8c6c4': '--marmota-light'}
BOX = {'small': 24, 'big': 32, 'huge': 32}


def convert(text, prefix, size, note):
    text = re.sub(r'<\?xml.*?\?>|<!--.*?-->|<!DOCTYPE.*?>', '', text, flags=re.S).strip()
    head = re.match(r'<svg([^>]*)>', text, re.S)
    attrs = dict(re.findall(r'([\w:.-]+)\s*=\s*"([^"]*)"', head[1]))
    body = text[head.end():text.rindex('</svg>')]
    box = attrs.get('viewBox') or '0 0 %s %s' % tuple(attrs[k].removesuffix('px') for k in ('width', 'height'))
    x, y, w, h = (float(v) for v in re.split(r'[ ,]+', box.strip()))
    side = max(w, h)                                   # square box, artwork centred
    # small icons fill about two thirds of their button like in Microsoft Office: 16 px artwork stays 16 px (crisp),
    # 24 px artwork is drawn at 18 px
    art = side * 24 / (16 if side <= 18 else 18) if size == 'small' else max(side, 32 if side > 18 else side * 32 / 24)
    x, y = x - (art - w) / 2, y - (art - h) / 2
    # ids are global once all icons share one page
    for i in set(re.findall(r'\bid="([^"]+)"', body)):
        body = re.sub(r'(\bid="|url\(#|href="#)%s(?=["\)])' % re.escape(i), lambda m: m[1] + prefix + '-' + i, body)

    def colour(m):
        var = VARS.get(m[2].lower())
        return 'style="%s:var(%s,%s)"' % (m[1], var, m[2]) if var else m[0]

    def element(m):
        tag = m[0]
        if ' style="' in tag:                          # existing style: replace inside it
            return re.sub(r'(fill|stroke):(#[0-9a-fA-F]{3,6})\b',
                          lambda c: '%s:var(%s,%s)' % (c[1], VARS[c[2].lower()], c[2]) if c[2].lower() in VARS else c[0], tag)
        styles = []
        def take(c):
            var = VARS.get(c[2].lower())
            if not var: return c[0]
            styles.append('%s:var(%s,%s)' % (c[1], var, c[2])); return ''
        tag = re.sub(r'\s(fill|stroke)="(#[0-9a-fA-F]{3,6})"', lambda c: (lambda r: r if r else '')(take(c)), tag)
        if styles: tag = re.sub(r'(\s*/?>)$', ' style="%s"\\1' % ';'.join(styles), tag)
        return tag

    body = re.sub(r'<[a-zA-Z][^>]*>', element, body)
    extra = ''.join(' %s="%s"' % (k, v) for k, v in attrs.items() if k in ('fill', 'stroke', 'fill-rule', 'stroke-width'))
    xl = ' xmlns:xlink="http://www.w3.org/1999/xlink"' if 'xlink:' in body else ''
    return ('<svg xmlns="http://www.w3.org/2000/svg"%s viewBox="%g %g %g %g" width="%d" height="%d"%s><!-- %s -->%s</svg>\n'
            % (xl, x, y, art, art, BOX[size], BOX[size], extra, note, body))


def write(scope, size, name, source, note):
    folder = OUT / scope / ('' if size == 'small' else size)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / (name + '.svg')).write_text(convert(source.read_text('utf8'), name.replace('.', '-'), size, note), 'utf8')


n = 0
for key, src in json.load(open(HERE / 'map.json')).items():
    scope, size, name = key.split('/')
    write(scope, size, name, HERE / 'colibre' / src, 'LibreOffice Colibre: %s (CC0)' % src); n += 1
for file in sorted((HERE / 'own').glob('*/*/*.svg')):
    size, scope = file.parent.name, file.parent.parent.name
    write(scope, size, file.stem, file, 'Marmota Office'); n += 1
for lang, icons in json.load(open(HERE / 'localized.json')).items():
    for name, src in icons.items():
        write('common', 'small', '%s.%s' % (name, lang), HERE / 'colibre' / src, 'LibreOffice Colibre: %s (CC0)' % src); n += 1
print('icons:', n)
