#!/usr/bin/env python3
"""Verify DSH v4 source migration: residual v3 writes + JS syntax."""
import os
import re
import subprocess
from pathlib import Path

home = Path(os.environ.get('DSH_HOME', str(Path.home() / '.dsh')))
roots = [home / 'plugins', home / 'profiles' / 'web' / 'node_modules']
SKIP = ('_tmp_', 'dsh-update-checker-backups', '.cache')
pat = re.compile(r"""kind\s*:\s*['"]plugin['"]""")
hits = []

for root in roots:
    if not root.is_dir():
        continue
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        if any(s in dirpath for s in SKIP):
            dirnames[:] = []
            continue
        for fn in filenames:
            if not fn.endswith(('.mjs', '.js', '.cjs')) or '.bak-' in fn:
                continue
            p = Path(dirpath) / fn
            for i, line in enumerate(p.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
                if pat.search(line):
                    hits.append((str(p), i, line.strip()[:150]))

print('residual v3 kind:plugin hits:', len(hits))
for p, i, line in hits:
    print(f'  {p}:{i}\n    {line}')
print('(UI state fields named kind:"plugin" are not message sources and are safe.)')

# syntax check every changed file (those with a .bak-...-v4 sibling)
bad = 0
for root in roots:
    if not root.is_dir():
        continue
    for p in root.rglob('*'):
        if not p.is_file() or p.suffix not in ('.js', '.mjs', '.cjs'):
            continue
        if not any('.bak-' in x.name and '-v4' in x.name for x in p.parent.glob(p.name + '.bak-*')):
            continue
        r = subprocess.run(['node', '--check', str(p)], capture_output=True, text=True)
        if r.returncode != 0:
            bad += 1
            print('SYNTAX FAIL', p, r.stderr.strip()[:300])
        else:
            print('syntax OK', p.name)
print('syntax failures:', bad)
