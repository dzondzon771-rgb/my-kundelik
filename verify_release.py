"""Compare a Python source checkout with the published GitHub Pages branch."""
from subprocess import check_output
from app import PUBLIC, ROOT
from build import render


def compare(ref='origin/main'):
    changed = []
    for name in sorted(PUBLIC):
        if name == 'index.html':
            source = render().encode('utf-8')
        else:
            source = (ROOT / name).read_bytes()
        published = check_output(['git', 'show', f'{ref}:{name}'], cwd=ROOT)
        if name.endswith(('.js', '.py', '.css', '.json', '.html')):
            source = source.replace(b'\r\n', b'\n')
            published = published.replace(b'\r\n', b'\n')
        if source != published:
            changed.append(name)
    return changed


if __name__ == '__main__':
    differences = compare()
    if differences:
        raise SystemExit('Changed files: ' + ', '.join(differences))
    print(f'{len(PUBLIC)} files match origin/main.')
