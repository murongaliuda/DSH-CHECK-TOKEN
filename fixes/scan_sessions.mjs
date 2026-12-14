// Scan DSH session logs for retired `source.kind === "plugin"` messages.
// Usage: node scan_sessions.mjs [sessionsDir]   (default: ~/.dsh/sessions)
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import zlib from 'node:zlib';

const ROOT = process.argv[2] || path.join(os.homedir(), '.dsh', 'sessions');
const MAGIC = Buffer.from([0x28, 0xb5, 0x2f, 0xfd]);

const walk = (p, out = []) => {
  const s = fs.statSync(p);
  if (s.isFile()) {
    if (/\.jsonl(\.zstd)?$/.test(p)) out.push(p);
    return out;
  }
  for (const e of fs.readdirSync(p, { withFileTypes: true })) {
    if (e.isDirectory()) walk(path.join(p, e.name), out);
  }
  return out;
};

const decode = (b) => {
  const offsets = [];
  let i = b.indexOf(MAGIC);
  while (i !== -1) {
    offsets.push(i);
    i = b.indexOf(MAGIC, i + 4);
  }
  if (!offsets.length) return b.toString('utf8');
  return offsets.map((s, k) => {
    const e = k + 1 < offsets.length ? offsets[k + 1] : b.length;
    try {
      return zlib.zstdDecompressSync(b.subarray(s, e)).toString('utf8');
    } catch {
      return '';
    }
  }).join('');
};

const SLOTS = {
  'user/message': (d) => [d],
  'system/message': (d) => [d.message],
  'assistant/message': (d) => [d.message],
  'tool/result': (d) => [d.message],
  'agent/inbox/spliced': (d) => d.inserted,
  'session/title-llm-request': (d) => d.messages,
};

const byProducer = new Map();
let scanned = 0;
for (const file of walk(ROOT)) {
  scanned++;
  let text;
  try {
    text = decode(fs.readFileSync(file));
  } catch {
    continue;
  }
  for (const line of text.split('\n')) {
    const t = line.trim();
    if (!t.startsWith('{')) continue;
    let row;
    try {
      row = JSON.parse(t);
    } catch {
      continue;
    }
    const pick = SLOTS[row?.type];
    if (!pick) continue;
    const msgs = pick(row.data ?? {});
    if (!Array.isArray(msgs)) continue;
    for (const m of msgs) {
      if (m?.source?.kind !== 'plugin') continue;
      const who = typeof m.source.plugin === 'string' ? m.source.plugin : '<no plugin field>';
      byProducer.set(who, (byProducer.get(who) ?? 0) + 1);
    }
  }
}

console.log('sessions scanned:', scanned);
if (byProducer.size === 0) {
  console.log('NONE — session logs clean.');
} else {
  for (const [who, n] of [...byProducer].sort((a, b) => b[1] - a[1])) {
    console.log(`${String(n).padStart(6)}  ${who}`);
  }
}
