# DSH startup / session fixes (v1.0.3)

Two independent DSH failures fixed on 2026-12-14. Both are environmental/plugin issues, not DSH core bugs.

## 1. `YAMLParseError: Unexpected scalar at node end at line 1, column 4`

`~/.dsh/cordis.patch.yml` had a UTF-8 BOM (`EF BB BF`). DSH's `yaml` 2.9.1 parser treats the BOM as part of the first scalar when the first token is `- insert:` and aborts at startup.

Affected files:

- `cordis.patch.yml`
- `discipline-board.cordis.yml`
- `tools-board.cordis.yml`

Fix: `python fix_dsh_bom.py`. It backs up each file before stripping the BOM and is idempotent.

## 2. `本轮运行失败 format v4 message requires a producer-owned source kind`

Session format v4 rejects `source.kind === 'plugin'` (the retired v3 wrapper) on both read and write. The accepted form is producer-owned: `{ kind: 'plugin:<producer>' }`. Third-party plugins that inject `user/message` or inbox messages must migrate.

Verified affected producers: `anti-stuck`, `discipline-hub`, `dsh-cordis-discipline`, `dsh-env-triage`, `dsh-plan-discipline`, `dsh-skill-loader`, `dsh-memory`, `dsh-better-sidebar`, `@openviking/dsh-memory-plugin`, `@vectorize-io/hindsight-coding-agents`, `dsh-mnemon`, `dsh-vision-router`.

Fix: `python fix_v4_sources.py`. It applies exact replacements with count assertions, backs up every changed file, and skips plugins you do not have installed. Set `DSH_HOME` if your DSH home is not `~/.dsh`.

## Verify

```bash
python verify_fix.py                 # residual v3 hits + node --check
node scan_sessions.mjs               # retired sources already stored in session logs
```

Clean session logs mean the rejected message never landed on disk; no history rewrite is needed. Open a new session after restarting DSH.

## Caveats

- Fixes under `node_modules/` are local patches. A plugin reinstall or upgrade will overwrite them — re-run `fix_v4_sources.py` after updates.
- `verify_fix.py` reports `kind: "plugin"` fields used as UI state (e.g. dshmarket) — those are not message sources and are safe to ignore.
- `system/message` has no cross-version source literal. None of the plugins above write that slot; if you add one, avoid it or branch on session format version.
