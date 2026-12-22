"""Build the standalone HTML shell, including the original offline export assets."""
from pathlib import Path
import json
from translations import TEXT

ROOT = Path(__file__).resolve().parent


def render():
    page = (ROOT / 'layout.html').read_text(encoding='utf-8')
    for name in ('theme.css', 'react-ui.js', 'language.js'):
        source = (ROOT / 'assets' / name).read_text(encoding='utf-8')
        page = page.replace('{{' + name + '}}', source)
    return page.replace('{{translations}}', json.dumps(TEXT, ensure_ascii=False).replace('<', r'\u003c'))


if __name__ == '__main__':
    (ROOT / 'index.html').write_bytes(render().encode('utf-8'))
