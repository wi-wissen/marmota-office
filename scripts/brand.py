#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Name and logos of Marmota Office. Copyright notices and attributions stay as they are.

brand.py theme <theme folder>                   before the interface is built
brand.py app <app folder> <built web-apps> <repository>   assembles the packaged app
"""
import hashlib, json, pathlib, re, shutil, subprocess, sys, zipfile
import appicons

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME, SLUG = 'Marmota Office', 'marmota-office'
APP_ID = 'net.wi7.MarmotaOffice'
KEEP = re.compile(r'copyright|contributors|SPDX|leag1234|based on|modified version|\(c\)', re.I)


def rename(text):
    """The product name wherever a user can read it."""
    return '\n'.join(l if KEEP.search(l) else l.replace('ElixirOffice-Desktopanwendung', 'Desktop-App von ' + NAME)
                     .replace('ElixirOffice', NAME) for l in text.split('\n'))


def edit(path, change):
    text = path.read_text('utf8'); new = change(text)
    if new != text: path.write_text(new, 'utf8', newline='')
    return new != text


def theme(folder):
    config = folder / 'meta/config.json'
    c = json.loads(config.read_text('utf8'))
    c.update(company_name=NAME, publisher_name=NAME, app_title=NAME,
             attribution='Marmota Office is based on ElixirOffice, itself based on Euro-Office, '
                         'itself based on ONLYOFFICE by Ascensio System SIA')
    config.write_text(json.dumps(c, indent=2) + '\n', 'utf8')
    about = folder / 'meta/about.json'
    a = json.loads(about.read_text('utf8'))
    a['sourceUrl'] = 'https://github.com/wi-wissen/marmota-office'
    a['blocks'][0]['text'] += '\nCopyright (C) 2026 Marmota Office contributors'
    a['blocks'][1]['text'] = ('Marmota Office is a modified version of ElixirOffice (https://github.com/leag1234/elixiroffice). '
                              'It is not affiliated with, endorsed by, or sponsored by the ElixirOffice project. ' + a['blocks'][1]['text'])
    about.write_text(json.dumps(a, indent=2, ensure_ascii=False) + '\n', 'utf8')
    logo = wordmark()
    for name in ('about/logo.svg', 'embed/logo.svg', 'header/logo_light.svg', 'header/header-logo_s.svg'):
        (folder / 'assets/img' / name).write_text(logo('#2b2b2b'), 'utf8')
    for name in ('header/logo_dark.svg', 'header/dark-logo_s.svg'):
        (folder / 'assets/img' / name).write_text(logo('#f4f4f4'), 'utf8')


def wordmark():
    icon = (ROOT / 'icons/app/suite.svg').read_text('utf8')
    inner = icon[icon.index('>', icon.index('<svg')) + 1:icon.rindex('</svg>')]
    return lambda ink: ('<svg xmlns="http://www.w3.org/2000/svg" width="100%%" height="100%%" viewBox="0 0 640 128"><g>%s</g>'
                        '<text x="152" y="83" font-family="Inter,system-ui,sans-serif" font-size="56" font-weight="600" fill="%s">%s</text></svg>\n'
                        % (inner, ink, NAME))


def scrollbars(file):
    """Document scrollbars like the rest of the desktop: slim, rounded, without arrow buttons.
    Three defaults of ScrollSettings in the released engine; the engine itself is not rebuilt for them."""
    text = file.read_text('utf8')
    start = text.find('function ScrollSettings(){')
    if start < 0: return
    end = text.index('}', text.index('isHorizontalScroll=', start))
    block = text[start:end]
    for old, new in (('showArrows=!0', 'showArrows=!1'), ('slimScroll=!1', 'slimScroll=!0'), ('cornerRadius=0', 'cornerRadius=3')):
        assert block.count(old) == 1, (file, old)
        block = block.replace(old, new)
    file.write_text(text[:start] + block + text[end:], 'utf8', newline='')


def snap_lines(file):
    """Spreadsheets: a line where a moved or resized object snaps to another one, like in the two other apps.
    The engine snaps there too, but draws the line for slides only."""
    text = file.read_text('utf8')
    after = 'controller.drawTracks(autoShapeTrack),autoShapeTrack.Graphics.put_GlobalAlpha(!0,1),'
    end = 'this.drawFrozenPaneBorders(autoShapeTrack);var oWatermark'
    for old, new, count in (
            ('else if(bIsSlide)for(nSnapPos', 'else for(nSnapPos', 2),
            ('this.drawingObjects.drawingObjects.cSld&&(AscFormat.isRealNumber(resize_coef.snapX)', '(AscFormat.isRealNumber(resize_coef.snapX)', 1),
            ('this.drawingObjects.getDrawingDocument().DrawVerAnchor(pageIndex,', 'marmotaSnapLine(this,0,', 2),
            ('this.drawingObjects.getDrawingDocument().DrawHorAnchor(pageIndex,', 'marmotaSnapLine(this,1,', 2),
            (after, after + 'marmotaDrawSnapLines(this.worksheet.objectRender.controller,autoShapeTrack,trackOverlay),', 1),
            (end, 'controller.marmotaSnapLines=null,' + end, 1)):
        assert text.count(old) == count, (file, old, text.count(old))
        text = text.replace(old, new)
    # Positions are millimetres of the sheet; the transformation of the pane being drawn turns them into pixels.
    text += """
function marmotaSnapLine(state,horizontal,position){var c=state.drawingObjects;(c.marmotaSnapLines=c.marmotaSnapLines||[]).push([horizontal,position])}
function marmotaDrawSnapLines(controller,track,overlay){var lines=controller.marmotaSnapLines,g=track.Graphics,ctx=overlay.m_oContext;if(!lines||!ctx)return;
var m=g.m_oFullTransform,width=ctx.canvas.width,height=ctx.canvas.height,line=Math.max(1,Math.round(AscCommon.AscBrowser.retinaPixelRatio));overlay.ClearAll=true;
ctx.save();ctx.setTransform(1,0,0,1,0,0);ctx.globalAlpha=1;ctx.strokeStyle="#FF0000";ctx.lineWidth=line;ctx.setLineDash([line,line]);ctx.beginPath();
lines.forEach(function(l){var p=Math.round(l[0]?m.TransformPointY(0,l[1]):m.TransformPointX(l[1],0))+line/2;l[0]?(ctx.moveTo(0,p),ctx.lineTo(width,p)):(ctx.moveTo(p,0),ctx.lineTo(p,height))});
ctx.stroke();ctx.restore()}
"""
    file.write_text(text, 'utf8', newline='')


def paper(assets):
    """Empty documents and workbooks in A4; the US Letter ones stay beside them for the regions that use it."""
    def convert(source, letter, part, change):
        letter.parent.mkdir(exist_ok=True)
        shutil.copyfile(source, letter)
        with zipfile.ZipFile(letter) as old, zipfile.ZipFile(source, 'w', zipfile.ZIP_DEFLATED) as new:
            for item in old.infolist():
                data = old.read(item)
                if item.filename == part:
                    data, count = change(data.decode('utf8'))
                    assert count == 1, (source, count)
                    data = data.encode('utf8')
                new.writestr(item, data)
    for file in sorted((assets / 'desktop-home/blanks').glob('*.docx')):
        convert(file, file.parent / 'letter' / file.name, 'word/document.xml',
                lambda text: re.subn(r'<w:pgSz w:w="12240" w:h="15840"/>', '<w:pgSz w:w="11906" w:h="16838"/>', text))
    convert(assets / 'templates/new.xlsx', assets / 'templates/letter.xlsx', 'xl/worksheets/sheet1.xml',
            lambda text: re.subn(r'paperSize="1"', 'paperSize="9"', text))


def spelling(file):
    """The first compound words after the start are not marked as wrong any more. The clock of the spelling
    engine began at 0, and Hunspell reads 0 as "time is up" while it takes a compound apart."""
    old = '(Date.now()-_clock.start)*(1e6/1e3)|0'
    text = file.read_text('utf8')
    assert text.count(old) == 1, file
    file.write_text(text.replace(old, '(Date.now()-_clock.start)*(1e6/1e3)+1|0'), 'utf8', newline='')


DESKTOP = ('main.cjs', 'menu.cjs', 'decisions.cjs', 'external.cjs', 'display-language-strings.cjs', 'errors.js', 'office-alert.js',
           'tabs.js', 'tabs-host.cjs', 'index.html', 'tabs.html', 'tab-strings.json', 'build-identity.cjs', 'update-strings.cjs',
           'capture.cjs', 'open-diagnostics.cjs', 'save-diagnostics.cjs', 'file-locks.cjs')


def patience(file):
    """A presentation with hundreds of pictures takes a slow computer longer than two minutes to turn into a PDF."""
    text = file.read_text('utf8')
    text, n = re.subn(r"\b(?:120000|12e4)\b", '900000', text)
    assert n == 1, (file, n)
    file.write_text(text, 'utf8', newline='')


def converter(assets):
    """The converter lacks the part that reads HEIF pictures. It asks this part about every picture it does not know, such
    as the SVG that is shown in place of an EMF, and gave up: a document with an EMF picture could not be saved at all."""
    for file in assets.glob('sdkjs/common/wasm-convert/runtime/*/x2t.js'):
        text = file.read_text('utf8')
        text, n = re.subn(r'abort\("missing function: heif_check_filetype"\)', 'return 0', text)  # heif_filetype_no
        assert n == 1, (file, n)
        file.write_text(text, 'utf8', newline='')
        manifest = file.with_name('manifest.json')
        info = json.loads(manifest.read_text('utf8'))
        for name in ('x2t.js.br', 'x2t.js.gz'):  # for web servers; the app reads the plain file
            file.with_name(name).unlink()
            del info['artifacts'][name]
        data = file.read_bytes()
        info['artifacts']['x2t.js'] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
        manifest.write_text(json.dumps(info, sort_keys=True, indent=2) + '\n', 'utf8')


def associations(folder):
    """File types on Windows. Templates get their own icon; the name is the class in the registry."""
    kinds = (('documents', 'Text Document', 'docx doc docm odt rtf'), ('documents-template', 'Text Template', 'dotx'),
             ('spreadsheets', 'Spreadsheet', 'xlsx xls xlsm ods csv'), ('spreadsheets-template', 'Spreadsheet Template', 'xltx'),
             ('presentations', 'Presentation', 'pptx ppt ppsx odp'), ('presentations-template', 'Presentation Template', 'potx'),
             ('pdf', 'PDF Document', 'pdf'), ('text', 'Plain Text', 'txt md markdown'))
    icons = folder / 'build/files'
    icons.mkdir(parents=True, exist_ok=True)
    for kind, _, _ in kinds: shutil.copy(ROOT / 'icons/files/windows' / (kind + '.ico'), icons)
    before = {e for a in json.loads((folder / 'package.json').read_text('utf8'))['build']['fileAssociations'] for e in a['ext']}
    assert before == {e for _, _, ext in kinds for e in ext.split()}, 'file types changed upstream'
    return [{'ext': ext.split(), 'name': NAME + ' ' + name, 'description': NAME + ' ' + name, 'role': 'Editor', 'icon': 'build/files/' + kind}
            for kind, name, ext in kinds]


def app(folder, built, repo):
    for name in DESKTOP: edit(folder / name, rename)
    edit(folder / 'main.cjs', lambda s: s.replace('org.elixiroffice.desktop', APP_ID))
    left = [(p.name, l.strip()[:120]) for p in folder.glob('*.*js') for l in p.read_text('utf8').split('\n')
            if 'ElixirOffice' in l and p.name in DESKTOP and not KEEP.search(l)]
    assert not left, left

    version = json.loads((repo / 'version.json').read_text())
    if '-rc.' in version['version'] and version['version'].split('-rc.')[1] != str(version['build']):
        sys.exit(f"version.json: the number after -rc. must be the build number ({version['build']})")
    upstream = json.loads((repo / 'upstream.json').read_text())
    pkg = json.loads((folder / 'package.json').read_text('utf8'))
    pkg.update(name=SLUG, version=version['version'], description='Texte, Tabellen und Präsentationen', author='Marmota Office contributors',
               homepage='https://github.com/wi-wissen/marmota-office', desktopName=APP_ID + '.desktop')
    b = pkg['build']
    b.update(appId=APP_ID, productName=NAME, artifactName='Marmota-Office-${version}-${os}-${arch}.${ext}',
             buildNumber=str(version['build']), buildVersion='%s.%d' % (version['version'].split('-')[0], version['build']))  # digits only on Windows
    b['linux'].update(executableName=SLUG, maintainer='Marmota Office contributors', extraFiles=[{'from': 'linux-files', 'to': '.'}])
    b['extraResources'].append({'from': 'apps', 'to': 'apps'})
    b['mac'].update(bundleShortVersion=version['version'].split('-')[0], bundleVersion=str(version['build']))
    b.pop('appImage', None)
    b['fileAssociations'] = associations(folder)
    b['nsis'].update(oneClick=False, perMachine=False, allowElevation=True, artifactName='Marmota-Office-${version}-Setup.${ext}')
    b['nsis'].pop('allowToChangeInstallationDirectory', None)
    b['nsis'].update(include='installer.nsh', installerSidebar='sidebar.bmp', uninstallerSidebar='sidebar.bmp')
    shutil.copy(repo / 'windows/sidebar.bmp', folder / 'sidebar.bmp')
    shutil.copy(repo / 'windows/installer.nsh', folder / 'installer.nsh')
    (folder / 'package.json').write_text(json.dumps(pkg, indent=2, ensure_ascii=False) + '\n', 'utf8')
    lock = folder / 'package-lock.json'
    if lock.exists():
        l = json.loads(lock.read_text('utf8')); l['name'] = l['packages']['']['name'] = SLUG
        l['version'] = l['packages']['']['version'] = version['version']
        lock.write_text(json.dumps(l, indent=2) + '\n', 'utf8')
    head = subprocess.run(['git', '-C', str(repo), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    identity = subprocess.run(['node', str(folder / 'build-identity.cjs'), 'create', json.dumps(
        [version['version'].split('-')[0], 'rc' if '-rc.' in version['version'] else 'final', version['build'], head, upstream['web-apps']['commit']])], capture_output=True, text=True, check=True).stdout
    (folder / 'build-info.json').write_text(json.dumps(json.loads(identity), indent=2) + '\n')
    shutil.copy(repo / 'icons/app/suite-512.png', folder / 'icon.png')
    appicons.write(repo / 'icons/app', folder / 'apps')

    assets = folder / 'assets'
    manifest_path = assets / 'desktop-manifest.json'
    manifest = json.loads(manifest_path.read_text('utf8'))
    # The help describes another product and an old version of it; without it the app is much smaller.
    (assets / manifest.pop('packed')['archive']).unlink()
    skip = re.compile(r'(^|/)(visioeditor|monaco)/|_ie\.js$|/resources/help/|/desktop-manifest')
    changed = added = 0
    for source in sorted(built.rglob('*')):
        if not source.is_file(): continue
        name = 'web-apps/' + source.relative_to(built).as_posix()
        if skip.search(name): continue
        target = assets / name
        if target.exists() and target.read_bytes() == source.read_bytes(): continue
        changed += target.exists(); added += not target.exists()
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    for file in [*(assets / 'web-apps').rglob('locale/*.json'), *(assets / 'desktop-home').rglob('*.json'), *(assets / 'desktop-home').rglob('*.js')]:
        edit(file, rename)
        if file.name == 'de.json':  # "Save As" is "Speichern unter" in German
            edit(file, lambda text: re.sub(r'(?<=peichern )als(?= ?\.\.\.|["\\])', 'unter', text))
    # The assets of the release were made before our patches: add the messages these brought along.
    texts = folder.parent / 'product/tools/desktop/i18n-extra.json'
    for language, extra in json.loads(rename(texts.read_text('utf8'))).items():
        file = assets / 'desktop-home/i18n' / (language + '.json')
        known = json.loads(file.read_text('utf8'))
        if extra.keys() - known.keys():
            file.write_text(json.dumps({**extra, **known}, ensure_ascii=False, sort_keys=True, indent=2) + '\n', 'utf8')
    for file in assets.glob('sdkjs/*/sdk-all*.js'): scrollbars(file)
    snap_lines(assets / 'sdkjs/cell/sdk-all.js')
    paper(assets)
    spelling(assets / 'sdkjs/common/spell/spell/spell.js')
    patience(assets / 'sdkjs/common/clientpdf/wasm-pdf.js')
    converter(assets)
    for system in ('gnome', 'windows'):  # the lists of recent files
        target = assets / 'desktop-home/files' / system
        target.mkdir(parents=True, exist_ok=True)
        for icon in (repo / 'icons/files' / system).glob('*.svg'):
            if not icon.stem.endswith(('-16', '-32')): shutil.copy(icon, target)
    shutil.copy(repo / 'icons/app/suite.svg', assets / 'desktop-home')  # the About window, the title bar on Windows
    (assets / 'desktop-home/apps').mkdir(exist_ok=True)
    for icon in ('documents', 'spreadsheets', 'presentations'): shutil.copy(repo / ('icons/app/%s.svg' % icon), assets / 'desktop-home/apps')
    files = {}
    for file in sorted(assets.rglob('*')):
        if file.is_file() and file != manifest_path:
            data = file.read_bytes()
            files[file.relative_to(assets).as_posix()] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    manifest['files'] = files
    manifest_path.write_text(json.dumps(manifest, sort_keys=True, indent=2) + '\n', 'utf8')
    print('interface files changed: %d, added: %d, total assets: %d' % (changed, added, len(files)))


if sys.argv[1] == 'theme': theme(pathlib.Path(sys.argv[2]))
else: app(*(pathlib.Path(a).resolve() for a in sys.argv[2:5]))
