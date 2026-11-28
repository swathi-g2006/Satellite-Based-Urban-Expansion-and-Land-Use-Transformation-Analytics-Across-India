"""Fail deployment if a dashboard class-map download is absent or invalid."""
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'phase_06/dist'
data=json.loads((root/'data.js').read_text(encoding='utf-8').removeprefix('window.PROJECT_DATA = ').strip().removesuffix(';'))
checked=set()
for dataset in [data,*data.get('cityData',{}).values()]:
 for epoch in dataset.get('epochs',[]):
  link=epoch.get('classificationDownload')
  if not link:continue
  path=(root/link).resolve()
  assert path.is_relative_to(root.resolve()),link
  assert path.is_file() and path.stat().st_size>0, 'Missing download: '+link
  with path.open('rb') as stream:assert stream.read(4) in [b'II*\x00',b'MM\x00*',b'II+\x00',b'MM\x00+'],'Invalid TIFF: '+link
  checked.add(link)
assert len(checked)==15, f'Expected 15 class maps, found {len(checked)}'
print(f'PASS: {len(checked)} dashboard GeoTIFF downloads are packaged.')
