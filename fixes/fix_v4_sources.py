#!/usr/bin/env python3
"""Migrate DSH plugins from v3 `kind: 'plugin'` message sources to v4 producer-owned kind.

v4 admission rejects source.kind === 'plugin'. The accepted form is `plugin:<producer>`.
This script applies the exact replacements verified on 2026-12-14, backs up every file,
and skips files that are not installed. Idempotent.
"""
import os
import shutil
from datetime import datetime
from pathlib import Path

home = Path(os.environ.get('DSH_HOME', str(Path.home() / '.dsh')))
plugins = home / 'plugins'
web_nm = home / 'profiles' / 'web' / 'node_modules'
stamp = datetime.now().strftime('%Y%m%d-%H%M%S-v4')

# (relative path, [(old, new, expected_count), ...])
EDITS = [
    (plugins / 'anti-stuck.mjs', [
        ("const PLUGIN_SOURCE = { kind: 'plugin', plugin: 'anti-stuck' }",
         "const PLUGIN_SOURCE = { kind: 'plugin:anti-stuck' }", 1),
    ]),
    (plugins / 'discipline-hub.mjs', [
        ("const PLUGIN_SOURCE = { kind: 'plugin', plugin: name }",
         "const PLUGIN_SOURCE = { kind: `plugin:${name}` }", 1),
    ]),
    (plugins / 'dsh-cordis-discipline.mjs', [
        ("const PLUGIN_SOURCE = { kind: 'plugin', plugin: name }",
         "const PLUGIN_SOURCE = { kind: `plugin:${name}` }", 1),
    ]),
    (plugins / 'dsh-env-triage.mjs', [
        ("const PLUGIN_SOURCE = { kind: 'plugin', plugin: name }",
         "const PLUGIN_SOURCE = { kind: `plugin:${name}` }", 1),
    ]),
    (plugins / 'dsh-plan-discipline.mjs', [
        ("const PLUGIN_SOURCE = { kind: 'plugin', plugin: name }",
         "const PLUGIN_SOURCE = { kind: `plugin:${name}` }", 1),
    ]),
    (plugins / 'dsh-skill-loader.mjs', [
        ("const PLUGIN_SOURCE = { kind: 'plugin', plugin: name }",
         "const PLUGIN_SOURCE = { kind: `plugin:${name}` }", 1),
    ]),
    (plugins / 'dsh-memory.mjs', [
        ("source: { kind: 'plugin', plugin: 'dsh-memory' }",
         "source: { kind: 'plugin:dsh-memory' }", 2),
    ]),
    (web_nm / 'dsh-better-sidebar' / 'lib' / 'index.js', [
        ('is stamped `kind: \'plugin\'` so recognition is structural',
         'is stamped `kind: \'plugin:<name>\'` so recognition is structural', 1),
        ('\t\tsource: {\n\t\t\tkind: "plugin",\n\t\t\tplugin: SIDE_INJECTION_PLUGIN\n\t\t}',
         '\t\tsource: {\n\t\t\tkind: `plugin:${SIDE_INJECTION_PLUGIN}`\n\t\t}', 1),
    ]),
    (web_nm / 'dsh-better-sidebar' / 'src' / 'sidechat-routes.ts', [
        ("is stamped `kind: 'plugin'` so recognition is structural",
         "is stamped `kind: 'plugin:<name>'` so recognition is structural", 1),
        ("source: { kind: 'plugin', plugin: SIDE_INJECTION_PLUGIN },",
         "source: { kind: `plugin:${SIDE_INJECTION_PLUGIN}` },", 1),
    ]),
    (web_nm / '@openviking' / 'dsh-memory-plugin' / 'runtime.mjs', [
        ('    source: {\n      kind: "plugin",\n      plugin: OPENVIKING_PLUGIN_SOURCE,\n      form,\n    },',
         '    source: {\n      kind: `plugin:${OPENVIKING_PLUGIN_SOURCE}`,\n      form,\n    },', 1),
    ]),
    (web_nm / '@vectorize-io' / 'hindsight-coding-agents' / 'dist' / 'dsh.js', [
        ('source: { kind: "plugin", plugin: HINDSIGHT_PLUGIN, form: "recall" }',
         'source: { kind: `plugin:${HINDSIGHT_PLUGIN}`, form: "recall" }', 1),
    ]),
    (web_nm / 'dsh-mnemon' / 'lib' / 'index.js', [
        ('\t\tsource: {\n\t\t\tkind: "plugin",\n\t\t\tplugin: MNEMON_PLUGIN_SOURCE,\n\t\t\tform,',
         '\t\tsource: {\n\t\t\tkind: `plugin:${MNEMON_PLUGIN_SOURCE}`,\n\t\t\tform,', 1),
    ]),
    (web_nm / 'dsh-vision-router' / 'index.js', [
        ("source: { kind: 'plugin', plugin: 'dsh-vision-router' },",
         "source: { kind: 'plugin:dsh-vision-router' },", 5),
    ]),
    (web_nm / 'dsh-vision-router' / 'lib' / 'runtime-i18n-boundary.js', [
        ("source: { kind: 'plugin', plugin: PLUGIN_NAME },",
         "source: { kind: `plugin:${PLUGIN_NAME}` },", 1),
    ]),
    (web_nm / 'dsh-vision-router' / 'lib' / 'structured-flow-hardening.js', [
        ("source: { kind: 'plugin', plugin: 'dsh-vision-router' },",
         "source: { kind: 'plugin:dsh-vision-router' },", 2),
    ]),
]

changed = 0
for path, reps in EDITS:
    if not path.is_file():
        print('SKIP missing:', path)
        continue
    text = path.read_text(encoding='utf-8')
    new = text
    for old, repl, n in reps:
        found = new.count(old)
        if found == 0:
            print('  already migrated or pattern changed:', path.name, repr(old[:60]))
            new = None
            break
        if found != n:
            raise SystemExit(f'COUNT MISMATCH {path}: expected {n}, found {found}\n  old={old[:100]!r}')
        new = new.replace(old, repl)
    if new is None or new == text:
        continue
    bak = path.with_name(path.name + stamp)
    shutil.copy2(path, bak)
    path.write_text(new, encoding='utf-8')
    print(f'FIXED {path}  backup={bak.name}')
    changed += 1

print('done, files changed:', changed)
print('Then run: node --check <each changed .js/.mjs>')
