"""Validate the reviewed static ZIP path using a fictional property."""
import json
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

import package_static as static
import site_factory as factory
from test_day_night import reject
from test_extended_options import configured_project


def run(root):
    data = configured_project(root)
    data.update(product='basic', delivery={'target': 'leadyo-upload', 'favicon': 'option_test_favicon'})
    project = root / 'project.json'
    project.write_text(json.dumps(data))
    _, files = factory.expected(project)
    phone = data['identity']['phone']
    source = root / 'source'
    staged = root / 'staged'
    for name, buf in files.items():
        if name.endswith('.html'):
            buf = buf.replace(b'{{PHONE}}', phone.encode()).replace(b'{{PHONE_TEL}}', phone.replace('-', '').encode())
        path = source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(buf)

    (source / '.DS_Store').write_bytes(b'ignored Finder metadata')
    result = static.prepare(source, staged, phone)
    assert phone.encode() in (source / 'index.html').read_bytes()
    assert b'{{PHONE}}' in (staged / 'index.html').read_bytes()
    assert b'tel:{{PHONE_TEL}}' in (staged / 'index.html').read_bytes()
    assert not (staged / '.DS_Store').exists()
    assert result == factory.fingerprint(staged)
    snapshot = static.read_site(staged)

    wrong = {**snapshot, 'index.html': snapshot['index.html'].replace(b'href="#main"', b'href="#missing"')}
    reject(lambda: static.check_static(wrong, phone), 'Broken anchor')
    missing = {**snapshot, 'index.html': snapshot['index.html'].replace(b'data-leadyo-form', b'data-missing-form')}
    reject(lambda: static.check_static(missing, phone), 'Home form marker required')
    reject(lambda: static.prepare(source, staged, phone), 'fresh upload staging directory')

    review = root / 'review.json'
    screenshot = root / 'test-only.png'
    Image.new('RGB', (1, 1), '#fff').save(screenshot)
    evidence = {
        'site_hash': 'stale',
        'result': 'pass',
        'reviewer': 'Synthetic regression fixture',
        'observations': ['Test the package handshake and stale evidence rejection.'],
        'views': [{'page': page, 'width': width, 'pass': True, 'screenshot': screenshot.name,
                   'sha256': factory.digest(screenshot.read_bytes())}
                  for page in snapshot if page.endswith('.html') for width in (360, 390, 1440)],
        'interactions': dict.fromkeys(static.review_interactions(snapshot), True),
    }
    archive = root / 'approved.zip'
    review.write_text(json.dumps(evidence))
    reject(lambda: static.package(staged, archive, review, phone), 'missing/stale')
    assert not archive.exists()
    evidence['site_hash'] = result
    review.write_text(json.dumps(evidence))
    assert static.package(staged, archive, review, phone) == result
    with zipfile.ZipFile(archive) as built:
        assert built.testzip() is None
        assert {name: built.read(name) for name in built.namelist()} == snapshot
    reject(lambda: static.package(staged, archive, review, phone), 'Refusing to replace')


if __name__ == '__main__':
    with TemporaryDirectory() as temp:
        run(Path(temp))
    print('PASS: static staging, contract, review, and ZIP integrity')
