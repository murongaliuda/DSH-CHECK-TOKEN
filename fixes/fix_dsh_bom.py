#!/usr/bin/env python3
"""Strip UTF-8 BOM from DSH cordis YAML files. Backup first. Idempotent."""
import os
import shutil
from datetime import datetime
from pathlib import Path

home = Path(os.environ.get('DSH_HOME', str(Path.home() / '.dsh')))
names = ['cordis.patch.yml', 'discipline-board.cordis.yml', 'tools-board.cordis.yml']
stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
bom = b'\xef\xbb\xbf'
changed = 0

for name in names:
    p = home / name
    if not p.is_file():
        print('SKIP missing:', p)
        continue
    raw = p.read_bytes()
    if not raw.startswith(bom):
        print('SKIP no BOM:', p)
        continue
    bak = p.with_name(f'{name}.bak-{stamp}')
    shutil.copy2(p, bak)
    p.write_bytes(raw[3:])
    print(f'FIXED {p}  backup={bak}')
    changed += 1

print('done, changed:', changed)
