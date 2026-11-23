"""Build the snapshot once and verify the editor and all shared previews before ZIP release."""
import subprocess
import sys
import tempfile
from pathlib import Path

from preview_contract import DEVICES, current_section, document, verify_browser, verify_structure
import editor_contract as ec
import skeletons


def run():
 count = dormant = 0
 with tempfile.TemporaryDirectory() as tmp:
  preview = Path(tmp)
  r = subprocess.run([sys.executable, str(ec.ROOT/'scripts/build_editor_preview.py'), '--out', tmp, '--include-deprecated'],
                     capture_output=True, text=True)
  if r.returncode:
   raise ValueError(r.stdout + r.stderr)
  definitions = skeletons.registry()
  verify_structure(preview, definitions)
  for ident, row in definitions.items():
   if row['category'] == 'page-hero':
    continue
   data = ec.read(row['_folder'])
   for _, device in DEVICES:
    path = next(preview.glob(device+'-*/'+ident+'.html'))
    section = current_section(document(path), row['sections'][0], path.name)
    roles = {n['data-editor-id'] for n in section.select('[data-editor-id]') if not n.find_parent(attrs={'data-preview-retired': True})}
    aliases = {n['data-preview-legacy-path'] for n in section.select('[data-preview-legacy-path]')}
    for target in data['styles'][device]:
     if target != ':scope' and target.removeprefix('@') not in roles and target not in aliases:
      dormant += 1
    count += 1
  print(f'PASS {count}개 저장 대상 화면 검사, 현재 대상이 없는 보관 스타일 {dormant}개')
  verify_browser(preview)


if __name__ == '__main__':
 run()
