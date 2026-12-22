#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Adds the words of words/de.txt to the German dictionaries.   words.py <assets folder> <words folder>"""
import pathlib, sys

assets, words = (pathlib.Path(a).resolve() for a in sys.argv[1:3])
wanted = [line.split() for line in (words / 'de.txt').read_text('utf8').splitlines() if line and line[0] != '#']
for place in ('de_DE', 'de_AT', 'de_CH'):
    file = assets / 'dictionaries' / place / (place + '.dic')
    lines = file.read_text('utf8').splitlines()
    flags = {}
    for line in lines[1:]:
        word, _, rest = line.partition('/')
        flags.setdefault(word, []).append(rest)
    new = []
    for word, *model in wanted:
        if not model: new.append(word); continue
        model = model[0]
        forms = [(word, flags[model])]
        if model[0].isupper(): forms.append((word[0].lower() + word[1:], flags.get(model[0].lower() + model[1:], [])))
        new += [form + '/' * bool(rest) + rest for form, entries in forms for rest in entries]
    new = [line for line in dict.fromkeys(new) if line not in set(lines)]
    file.write_text('\n'.join([str(len(lines) - 1 + len(new))] + lines[1:] + new) + '\n', 'utf8')
    print('%s: %d entries added' % (place, len(new)))
