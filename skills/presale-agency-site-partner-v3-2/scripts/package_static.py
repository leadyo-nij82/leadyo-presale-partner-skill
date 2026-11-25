"""Stage and package an approved, editable static Leadyo site copy."""

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup, Comment

from site_factory import (Page, check_visual_review, fingerprint_files, need,
                          read, sky_review_keys, write_zip)
from upload_contract import check_upload, local_ref


def read_site(root, *, ignore_finder_metadata=False):
    need(root.is_dir() and not root.is_symlink(), 'Site root must be a directory: ' + str(root))
    files = {}
    for path in sorted(root.rglob('*')):
        need(not path.is_symlink(), 'Symbolic link in site: ' + str(path.relative_to(root)))
        if ignore_finder_metadata and path.name == '.DS_Store':
            continue
        if path.is_file():
            files[path.relative_to(root).as_posix()] = path.read_bytes()
        else:
            need(path.is_dir(), 'Unsupported file type in site: ' + str(path.relative_to(root)))
    need('index.html' in files, 'Choose the site directory containing index.html')
    return files


def phone_pattern(phone):
    need(re.fullmatch(r'[0-9]+(?:-[0-9]+){1,2}', phone), 'Use the confirmed, hyphenated representative phone')
    return re.compile(r'(?<![\d-])(?:' + re.escape(phone) + '|' + phone.replace('-', '') + r')(?![\d-])')


def tokenize_html(source, phone, matcher):
    soup = BeautifulSoup(source, 'html.parser')
    for link in soup.select('[href^="tel:"]'):
        if link['href'][4:] in {phone, phone.replace('-', '')}:
            link['href'] = 'tel:{{PHONE_TEL}}'
    for node in soup.find_all(string=True):
        if not isinstance(node, Comment) and node.parent.name not in {'script', 'style'} and matcher.search(node):
            node.replace_with(matcher.sub('{{PHONE}}', node))
    return str(soup).encode()


def check_static(files, phone, delivery_fields=None):
    matcher = phone_pattern(phone)
    settings = dict(delivery_fields or {}, target='leadyo-upload')
    check_upload(files, {'identity': {'phone': phone}, 'delivery': settings})
    pages = {name: Page(buf.decode()) for name, buf in files.items() if name.endswith('.html')}
    for name, page in pages.items():
        need(len(page.ids) == len(set(page.ids)), 'Duplicate IDs: ' + name)
        for ref in page.refs:
            url = urlsplit(ref)
            if url.scheme in {'http', 'https', 'mailto', 'tel', 'data'}:
                continue
            target = local_ref(name, ref) if url.path else name
            need(target in files, f'Broken reference in {name}: {ref}')
            if url.fragment and target in pages:
                need(unquote(url.fragment) in pages[target].ids, f'Broken anchor in {name}: {ref}')
    for name, buf in files.items():
        if name.endswith(('.html', '.js', '.css')):
            source = buf.decode()
            need('@@' not in source, 'Unresolved template slot: ' + name)
            need(not matcher.search(source), 'Representative number remains in ' + name)
    return pages.keys()


def review_interactions(files):
    keys = ['no_horizontal_overflow', 'footer_variables', 'photo_framing']
    pages = [BeautifulSoup(buf, 'html.parser') for name, buf in files.items() if name.endswith('.html')]
    features = {
        '[data-leadyo-form]': ('leadyo_marker_visible', 'form_allocation'),
        '.unit-tabs': ('units', 'unit_tabs_wrapping'),
        '#building-select': ('buildings',),
        '[data-image-lightbox]': ('lightbox_image_close', 'lightbox_escape_focus'),
        '.faq-item': ('faq',),
        '.hd-menu-btn, .mobile-menu': ('menu',),
        '.bar-reserve': ('mobile_sticky',),
        '.community-tabs': ('community_tabs',),
        'script[src^="js/splash.js"]': ('splash_max_2800ms',),
    }
    for selector, interactions in features.items():
        if any(page.select_one(selector) for page in pages):
            keys.extend(interactions)
    return keys + sky_review_keys(files['index.html'])


def prepare(source, out, phone, delivery_fields=None):
    need(not out.exists(), 'Use a fresh upload staging directory')
    need(source.resolve() != out.resolve() and source.resolve() not in out.resolve().parents,
         'Stage outside the source site')
    files = read_site(source, ignore_finder_metadata=True)
    matcher = phone_pattern(phone)
    for name, buf in files.items():
        if name.endswith('.html'):
            files[name] = tokenize_html(buf.decode(), phone, matcher)
    check_static(files, phone, delivery_fields)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temporary:
        stage = Path(temporary) / 'site'
        stage.mkdir()
        for name, buf in files.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(buf)
        stage.rename(out)
    return fingerprint_files(files)


def package(out, dest, review, phone, delivery_fields=None):
    need(out.resolve() not in dest.resolve().parents, 'Save the archive outside the reviewed site')
    files = read_site(out)
    pages = check_static(files, phone, delivery_fields)
    site_hash = fingerprint_files(files)
    check_visual_review(review, site_hash, pages, review_interactions(files))
    write_zip(dest, files)
    return site_hash


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for command in ('prepare', 'package'):
        step = commands.add_parser(command)
        step.add_argument('--out', required=True, type=Path, help='Upload staging directory')
        step.add_argument('--phone', required=True, help='Confirmed representative phone')
        step.add_argument('--delivery', type=Path, help='Optional approved delivery settings JSON')
    commands.choices['prepare'].add_argument('--source', required=True, type=Path)
    commands.choices['package'].add_argument('--zip', required=True, type=Path)
    commands.choices['package'].add_argument('--review', required=True, type=Path)
    args = parser.parse_args()
    try:
        fields = read(args.delivery) if args.delivery else None
        if args.command == 'prepare':
            site_hash = prepare(args.source, args.out, args.phone, fields)
        else:
            site_hash = package(args.out, args.zip, args.review, args.phone, fields)
        print(json.dumps({'result': 'pass', 'stage': 'static-' + args.command, 'site_hash': site_hash}))
    except (ValueError, KeyError, TypeError, OSError) as error:
        print('FAIL: ' + str(error), file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
