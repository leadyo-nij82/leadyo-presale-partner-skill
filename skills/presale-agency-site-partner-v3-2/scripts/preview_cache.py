"""Identify which source files produced an editor preview."""
import hashlib


FINGERPRINT_FILE = 'preview-source.sha256'


def source_fingerprint(root):
    digest = hashlib.sha256()
    sources = [root / 'VERSION']
    for folder in ('assets', 'scripts', 'examples/second-property'):
        sources.extend(
            path for path in (root / folder).rglob('*')
            if path.is_file() and '__pycache__' not in path.parts and 'history' not in path.parts
            and path.suffix != '.pyc' and not path.name.startswith('.')
        )
    for path in sorted(sources):
        digest.update(path.relative_to(root).as_posix().encode() + b'\0')
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def is_current(preview, root, version):
    if not all((preview / name).is_file() for name in (
        'preview-version.txt', FINGERPRINT_FILE, 'index.html', 'catalog.js'
    )):
        return False
    return (
        (preview / 'preview-version.txt').read_text().strip() == version
        and (preview / FINGERPRINT_FILE).read_text().strip() == source_fingerprint(root)
    )
