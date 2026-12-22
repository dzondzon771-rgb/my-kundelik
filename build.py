"""Build the standalone HTML shell, including the original offline export assets."""
from pathlib import Path
from subprocess import check_output
import argparse
import json
from translations import TEXT

ROOT = Path(__file__).resolve().parent
WEB = set("""manifest.json icon-192.png icon-512.png sw.js brython.js brython_stdlib.js
firebase.js head-dashboard.css head-dashboard.js ai-assistant.css ai-assistant.js report-excel.js""".split())
PUBLIC = WEB | {'index.html', 'client.py', 'diary.py', 'journal.py', 'workbooks.py', 'dashboard.py'}


def render():
    page = (ROOT / 'assets/layout.html').read_text(encoding='utf-8')
    for name in ('theme.css', 'react-ui.js', 'language.js'):
        source = (ROOT / 'assets' / name).read_text(encoding='utf-8')
        page = page.replace('{{' + name + '}}', source)
    return page.replace('{{translations}}', json.dumps(TEXT, ensure_ascii=False).replace('<', r'\u003c'))


def content(name):
    if name not in PUBLIC:
        raise ValueError(name)
    if name == 'index.html':
        return render().encode('utf-8')
    path = ROOT / 'web' / name if name in WEB else ROOT / name
    data = path.read_bytes()
    return data if name.endswith('.png') else data.replace(b'\r\n', b'\n')


def verify():
    differences = []
    for name in sorted(PUBLIC):
        published = check_output(['git', 'show', 'origin/main:' + name], cwd=ROOT)
        if content(name) != published:
            differences.append(name)
    if differences:
        raise SystemExit('Changed files: ' + ', '.join(differences))
    print(f'{len(PUBLIC)} files match origin/main.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        verify()
    else:
        target = ROOT / 'dist'
        target.mkdir(exist_ok=True)
        for name in PUBLIC:
            (target / name).write_bytes(content(name))
        license_name = 'BRYTHON-LICENSE.txt'
        (target / license_name).write_bytes((ROOT / license_name).read_bytes())
