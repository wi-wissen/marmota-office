#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Look for a newer ElixirOffice and a newer Electron, and write them to upstream.json.

  scripts/updates.py [--electron <version>]

Prints the name of the branch, the title and the text for the issue as lines for GITHUB_OUTPUT; no branch
if everything is current. Electron stays in the major version ElixirOffice uses: its newest patch has the
security fixes of Chromium. See UPDATING.md."""
import argparse, json, os, pathlib, re, subprocess, tempfile, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPOSITORY = 'leag1234/elixiroffice'


def get(url):
    headers = {'User-Agent': 'marmota-office-updates'}
    if url.startswith('https://api.github.com/') and os.environ.get('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as answer:
        return answer.read().decode()


def number(version):
    return tuple(int(part) for part in version.split('.'))


def newest_release():
    """The newest release with the app for Linux: releases for the server alone have none."""
    found = []
    for release in json.loads(get(f'https://api.github.com/repos/{REPOSITORY}/releases?per_page=30')):
        if release['draft'] or release['prerelease']:
            continue
        for asset in release['assets']:
            match = re.fullmatch(r'ElixirOffice-(\d+(?:\.\d+)+)-x86_64\.AppImage', asset['name'])
            if match:
                found.append((number(match[1]), match[1], release['tag_name'], asset))
    _, version, tag, asset = max(found, key=lambda entry: entry[0])
    digest = asset.get('digest') or ''
    if not digest.startswith('sha256:'):
        raise SystemExit(f'No checksum for {asset["name"]}')
    return version, tag, asset['browser_download_url'], digest.removeprefix('sha256:')


def commit_of(repository, tag):
    lines = subprocess.check_output(['git', 'ls-remote', repository, f'refs/tags/{tag}', f'refs/tags/{tag}^{{}}'], text=True).split('\n')
    return [line.split('\t')[0] for line in lines if line][-1]  # the line with ^{} is the commit of an annotated tag


def interface_commit(repository, version):
    """The interface has no tags. Its branch gets one commit per release, named after it."""
    with tempfile.TemporaryDirectory() as folder:
        subprocess.check_call(['git', 'clone', '-q', '--bare', '--filter=tree:0', '--single-branch', '--branch', 'elixiroffice', '--depth', '100', repository, folder])
        log = subprocess.check_output(['git', '-C', folder, 'log', '--format=%H %s', 'elixiroffice'], text=True).splitlines()
    for line in log:
        commit, subject = line.split(' ', 1)
        if subject.strip() == f'ElixirOffice {version}':
            return commit, True
    return log[0].split(' ', 1)[0], False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--electron', help='try this version of Electron')
    wanted = parser.parse_args().electron
    path = ROOT / 'upstream.json'
    pins = json.loads(path.read_text())
    before = json.dumps(pins)
    raw = lambda commit, file: get(f'https://raw.githubusercontent.com/{REPOSITORY}/{commit}/{file}')
    branch, title, text = [], [], []

    version, tag, url, checksum = newest_release()
    if number(version) > number(pins['release']['version']):
        old = pins['release']['version']
        product, web = pins['product'], pins['web-apps']
        product['commit'] = commit_of(product['repository'], tag)
        web['commit'], certain = interface_commit(web['repository'], version)
        numbers = re.search(r'PRODUCT_VERSION=(\S+) BUILD_NUMBER=(\d+)', raw(product['commit'], 'tools/desktop/compile.sh'))
        if numbers:
            web['productVersion'], web['buildNumber'] = numbers[1], int(numbers[2])
        pins['release'] = {'version': version, 'url': url, 'sha256': checksum}
        branch.append(f'elixir-{version}')
        title.append(f'ElixirOffice {version}')
        text.append(f'- ElixirOffice {old} → [{version}](https://github.com/{REPOSITORY}/releases/tag/{tag})')
        if not certain:
            text.append(f'- **Check the commit of web-apps:** no commit is named "ElixirOffice {version}", so this is the newest of the branch.')
        if not numbers:
            text.append('- **Check productVersion and buildNumber of web-apps:** not found in tools/desktop/compile.sh.')

    own = json.loads(raw(pins['product']['commit'], 'desktop/package.json'))['devDependencies']['electron']
    used = pins.get('electron', {}).get('version', own)
    used = max(used, own, key=number)
    tags = json.loads(get('https://registry.npmjs.org/-/package/electron/dist-tags'))
    major = number(own)[0]
    newest = wanted or max(tags.get(f'{major}-x-y', used), used, key=number)
    if newest == own:
        pins.pop('electron', None)
    else:
        pins['electron'] = {'version': newest}
    if newest != used:
        branch.append(f'electron-{newest}')
        title.append(f'Electron {newest}')
        text.append(f'- Electron {used} → [{newest}](https://github.com/electron/electron/releases/tag/v{newest})')
    latest = number(tags['latest'])[0]
    if major < latest - 2: # Electron supports its three newest major versions
        text.append(f'- **Electron {major} gets no more security fixes** (supported: {latest - 2} to {latest}). ElixirOffice has to move on, or we do.')

    if not branch or json.dumps(pins) == before:
        print('branch=')
        return
    path.write_text(json.dumps(pins, indent=2) + '\n')
    print('branch=update/' + '-'.join(branch))
    print('title=Update: ' + ' and '.join(title))
    print('text<<END-OF-TEXT\n' + '\n'.join(text) + '\nEND-OF-TEXT')


main()
