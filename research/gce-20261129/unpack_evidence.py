"""Materialize verified numeric data from this branch in an existing checkout."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
ROOT=Path(__file__).resolve().parent
packs=ROOT/'evidence'
if not packs.is_dir():
    if (ROOT/'supplements').is_dir():
        print('The numeric supplements are already expanded in this delivery.')
        raise SystemExit(0)
    raise SystemExit('Missing evidence manifest.')
for package in json.loads((packs/'manifest.json').read_text())['packages']:
    src=packs/package['name']
    if sha256(src.read_bytes()).hexdigest()!=package['sha256']:
        raise ValueError(f'Package mismatch: {src.name}')
    with ZipFile(src) as z:
        for name,expected in package['files'].items():
            rel=Path(name)
            if rel.is_absolute() or '..' in rel.parts:
                raise ValueError(f'Unsafe relative member: {name}')
            data=z.read(name)
            if sha256(data).hexdigest()!=expected:raise ValueError(f'Member mismatch: {name}')
            target=ROOT/rel;target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists() and sha256(target.read_bytes()).hexdigest()!=expected:
                raise SystemExit(f'Existing file differs; choose a clean checkout: {name}')
            target.write_bytes(data)
print('Numeric evidence verified and expanded.')
