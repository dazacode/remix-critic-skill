#!/usr/bin/env node
// Exercise a trusted local Hemo build without connecting to a running editor.
// Hemo's own test adapter runs the editor and mixer in memory. No device or network.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {openSync, closeSync, readSync, readFileSync, statSync, writeFileSync,
  mkdtempSync, linkSync, rmSync} from 'node:fs';
import {dirname, join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const usage = [
  'node scripts/hemo.mjs HEMO_ROOT catalog',
  'node scripts/hemo.mjs HEMO_ROOT lookup effect compressor',
  'node scripts/hemo.mjs HEMO_ROOT inspect copy.hemo|project.json [PIECE]',
  'node scripts/hemo.mjs HEMO_ROOT rehearse request.json [copy.hemo|project.json] [--test-copy NEW_FILE]',
  'node scripts/hemo.mjs HEMO_ROOT verify',
  'node scripts/hemo.mjs HEMO_ROOT verify-library',
  'Use a trusted Hemo checkout with a built site/hemo.wasm. No live edits or playback.'
].join('\n');

const print = x => console.log(JSON.stringify(x, null, 2));
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
function snapshot(file) {
  assert(statSync(file).isFile(), 'Expected a local project file');
  const fd = openSync(file, 'r');
  const read = n => {
    assert(n > 0 && n <= 64 * 1024 * 1024, 'Invalid or oversized project metadata');
    const data = Buffer.alloc(n);
    assert.equal(readSync(fd, data, 0, n, null), n, 'Short project header');
    return data;
  };
  try {
    let json;
    if (/\.hemo$/i.test(file)) {
      const header = read(12);
      assert(header.readUInt32LE(0) > 0, 'Empty project');
      assert.equal(read(header.readUInt32LE(4)).toString(), 'project.json');
      json = read(header.readUInt32LE(8));
    } else json = read(statSync(file).size);
    const value = JSON.parse(json);
    assert(value.format === 'hemo/1' && value.project, 'Use a saved Hemo project or its full snapshot');
    return value;
  } finally { closeSync(fd); }
}

function engine(core) {
  function answer(message, tag) {
    const record = core.send(message).find(([name]) => name === tag);
    assert(record?.length >= 2, 'Hemo did not return ' + tag);
    if (tag === 'music.read') assert(!record[2], record[2]);
    return record[1];
  }
  function lookup(words) {
    assert(!/[\x00-\x1f|]/.test(words), 'Use plain search terms');
    return answer('music.sounds|500|' + words, 'music.sounds').split('\n');
  }
  function catalog() {
    const out = {};
    for (const kind of ['order','tool','sound','effect','scale','tuning','kit','preset','learn']) {
      const matches = new Set();
      const collect = lines => {
        for (const line of lines) {
          if (kind === 'learn' && line.startsWith('t:')) matches.add(line.split(' ')[0].slice(2));
          else if (line.startsWith(kind + ' ')) matches.add(line.split(' ')[1].split(':')[0]);
        }
      };
      const lines = lookup(kind);
      collect(lines);
      const more = lines.at(-1).match(/^\.\.\. and (\d+) more/);
      if (more) {
        assert.equal(kind, 'preset', 'Search truncated. Narrow the query for ' + kind);
        // Matches include mentions of "preset" in unrelated order descriptions.
        // Asking for each key ending avoids the 500-row cap.
        const found = new Set(lines.slice(0, -1).filter(x => x.startsWith('preset ')));
        for (const last of 'abcdefghijklmnopqrstuvwxyz0123456789-_') {
          const rows = lookup('preset ' + last + ':');
          assert(!rows.at(-1).startsWith('... and '), 'Preset lookup still truncated');
          collect(rows);
          for (const row of rows) if (row.startsWith('preset ')) found.add(row);
        }
        const labels = new Map();
        for (const row of found) {
          const key = row.split(' ')[1].split(':')[0];
          if (!labels.has(key)) labels.set(key, []);
          labels.get(key).push(row.slice(row.indexOf(':') + 1).trim());
        }
        out.presetSearch = {reportedRows: lines.length - 1 + Number(more[1]), keys: matches.size,
          ambiguous: Object.fromEntries([...labels].filter(([,names])=>names.length>1)),
          note: 'Keyword matches can include other categories. Use lookup preset NAME to confirm.'};
      }
      assert(matches.size, 'No entries for ' + kind);
      out[kind] = [...matches];
    }
    out.kitConflicts = {};
    for (const row of lookup('kit')) {
      const match = /^kit ([^:]+): (.+)$/.exec(row);
      if (match && (out.preset.includes(match[1]) || out.sound.includes(match[1]))) {
        out.kitConflicts[match[1]] = match[2];
      }
    }
    out.chords = lookup('chord endings').find(x => x.startsWith('chord endings:'));
    return out;
  }
  const piece = id => {
    const p = core.project().project.pieces?.find(x => x.id === id);
    assert(p, 'No such piece after the edit');
    return p;
  };
  function apply(target, orders) {
    assert(Array.isArray(orders) && orders.length && orders.length <= 2000 &&
      orders.every(x => x && typeof x.do === 'string'), 'Use 1 to 2000 order objects');
    const payload = {piece: String(target), orders};
    const did = JSON.parse(answer('music.do|' + JSON.stringify(payload), 'music.did'));
    assert(Array.isArray(did.refused) && !did.refused.length && did.done === orders.length,
      'Partial or refused batch. Inspect and discard this rehearsal. ' + JSON.stringify(did.refused));
    assert(Array.isArray(did.notes) && !did.notes.length, 'Inspect adjusted values. ' + JSON.stringify(did.notes));
    if (target !== 'new') assert.equal(String(did.piece), String(target), 'Unexpected piece');
    return did;
  }
  return {core, answer, lookup, catalog, piece, apply};
}

function choose(api, file, target) {
  const saved = snapshot(file);
  const choices = (saved.project.pieces || []).filter(p => String(p.id) === String(target) || p.name === target);
  assert(choices.length === 1 && target !== 'new', 'Select one existing piece by ID or unique name');
  api.core.load(saved);
  const id = choices[0].id;
  assert.equal(api.piece(id).name, choices[0].name, 'Project did not load');
  return id;
}

function routing(p) {
  return p.channels.map(c => {
    const key = p.channels.find(x=>x.id===c.under);
    const external = c.strip.fx.filter(f=>f.kind==='compressor' && !f.off &&
      f.dials.some(d=>d.key==='detector' && d.v===1)).map(f=>f.id);
    const detector = {
      mode: external.length ? 'external audio' : c.dip && key ? 'note dip' : 'none',
      source: key?.name ?? null, sourceMuted: key?.mute ?? null, compressors: external,
      noteDipDb: c.dip, noteDipReplaced: !!external.length
    };
    if (external.length && (!key || key.mute))
      detector.warning = 'No unmuted source. Check routing before rendering.';
    else if (external.length > 1)
      detector.warning = 'Multiple external compressors. Check for stacked ducking.';
    return {id:c.id, name:c.name, into:c.into, engine:c.patch.kind, preset:c.patch.preset,
      pads:c.patch.pads.length, under:c.under, detector, mute:c.mute, solo:c.solo,
      fx:c.strip.fx.map(({id,kind,off,dials})=>({id,kind,off,dials}))};
  });
}

function patternDiff(original, edited) {
  const old = new Map((original?.patterns || []).map(v=>[v.id, v]));
  const rows = [];
  for (const p of edited.patterns) {
    const prev = old.get(p.id);
    old.delete(p.id);
    if (JSON.stringify(prev) === JSON.stringify(p)) continue;
    const notes = new Map((prev?.notes || []).map(n=>[n.id,n]));
    const changes = [];
    for (const n of p.notes) {
      const was = notes.get(n.id);
      notes.delete(n.id);
      if (!was) changes.push({added:n});
      else {
        const fields = Object.keys(n).filter(k=>n[k]!==was[k]);
        if (fields.length) changes.push({id:n.id, values:Object.fromEntries(fields.map(k=>[k,[was[k],n[k]]]))});
      }
    }
    for (const id of notes.keys()) changes.push({removed:id});
    const blocks = edited.blocks.filter(b=>b.pattern===p.id);
    rows.push({id:p.id, name:p.name, notes:p.notes.length, blocks:blocks.map(b=>b.id),
      channels:[...new Set(blocks.map(b=>b.channel))], changedNotes:changes.length,
      firstChanges:changes.slice(0,16), truncated:changes.length>16});
  }
  for (const p of old.values()) rows.push({id:p.id,name:p.name,removed:true});
  return rows;
}

// Keep the original document outside the edited piece. Unchanged channels
// and blocks in the piece can also retain their compact user-supplied form.
function previewDocument(api, project, baseline, edited) {
  const current = api.core.project();
  if (!project) {
    assert.equal(current.project.pieces.length,1,'Unexpected demo content');
    return current;
  }
  const original = snapshot(project);
  const index = original.project.pieces.findIndex(p=>p.id===edited.id);
  assert(index>=0,'Original piece missing');
  const compact = original.project.pieces[index];
  for (const key of new Set([...Object.keys(baseline),...Object.keys(edited)])) {
    const before = baseline[key], after = edited[key];
    if (JSON.stringify(before) === JSON.stringify(after)) continue;
    if (after === undefined) delete compact[key];
    else if (Array.isArray(before) && Array.isArray(after) && Array.isArray(compact[key]) &&
        before.every(v=>Number.isSafeInteger(v?.id)) && after.every(v=>Number.isSafeInteger(v?.id))) {
      const old = new Map(before.map(x=>[x.id,x]));
      const raw = new Map(compact[key].map(x=>[x.id,x]));
      compact[key] = after.map(x=>raw.has(x.id) && JSON.stringify(old.get(x.id))===JSON.stringify(x)
        ? raw.get(x.id) : x);
    } else compact[key] = after;
  }
  original.project.next_id = current.project.next_id;
  api.core.load(original);
  assert(JSON.stringify(api.piece(edited.id))===JSON.stringify(edited),'Copy would reopen differently');
  return original;
}

// Write only on explicit request, to a new file. Copy media without decoding,
// extracting names or passing the source path to any renderer.
function testCopy(input, output, saved, piece, originalStat) {
  const bundle = input && /\.hemo$/i.test(input);
  assert(bundle ? /\.hemo$/i.test(output) : /\.json$/i.test(output),
    'Keep the source format. Use .hemo for a bundle and .hemo.json for JSON or a new piece');
  const bytes = Buffer.from(JSON.stringify(saved));
  assert(bytes.length <= 64*1024*1024, 'Project metadata too large');
  const dir = mkdtempSync(join(dirname(resolve(output)), '.hemo-test-'));
  const tmp = join(dir,'print');
  try {
    const fd = openSync(tmp,'wx',0o600);
    try {
      if (bundle) {
        const src = openSync(input,'r');
        try {
          const header = Buffer.alloc(12);
          assert.equal(readSync(src,header),12);
          const count = header.readUInt32LE(0);
          assert.equal(header.readUInt32LE(4),12);
          let pos = 24 + header.readUInt32LE(8);
          header.writeUInt32LE(bytes.length,8);
          writeFileSync(fd,header);
          writeFileSync(fd,'project.json');
          writeFileSync(fd,bytes);
          const buf = Buffer.alloc(1024*1024);
          for (let i=1;i<count;i++) {
            assert.equal(readSync(src,buf,0,8,pos),8,'Missing media entry');
            let size = 8 + buf.readUInt32LE(0) + buf.readUInt32LE(4);
            assert(pos+size<=originalStat.size, 'Incomplete media entry');
            while (size>0) {
              const n = readSync(src,buf,0,Math.min(size,buf.length),pos);
              assert(n>0,'Short media read');
              writeFileSync(fd,buf.subarray(0,n));
              size-=n; pos+=n;
            }
          }
          assert.equal(pos,originalStat.size,'Unexpected bundle length');
        } finally { closeSync(src); }
      } else writeFileSync(fd,bytes);
    } finally { closeSync(fd); }
    if (input) {
      const s = statSync(input);
      assert(['dev','ino','size','mtimeMs','ctimeMs'].every(k=>s[k]===originalStat[k]),
        'Source changed during rehearsal');
    }
    linkSync(tmp,output);
    return {piece, media:bundle ? 'Original media entries copied' : 'JSON only',
      check:'Render this test copy with hemo-band and verify assets. No listening approval.'};
  } finally {
    rmSync(dir,{recursive:true,force:true});
  }
}

function rehearse(api, file, project, output) {
  assert(statSync(file).isFile(), 'Expected a local request');
  const req = JSON.parse(readFileSync(file, 'utf8'));
  assert(Object.keys(req).every(k => k === 'piece' || k === 'orders'), 'Expected piece and orders only');
  const orders = typeof req.orders === 'string' ? JSON.parse(req.orders) : req.orders;
  let target = req.piece;
  const originalStat = project && statSync(project);
  if (project) target = choose(api,project,target);
  else assert(target === 'new', 'Set piece to new or supply a saved project');
  if (!project) api.core.send('project.new');
  const baseline = project && api.piece(target);
  const requested = Array.isArray(orders) ? orders.filter(op => op?.sound).map(op=>op.sound) : [];
  const choices = {};
  if (requested.length) {
    const catalog = api.catalog();
    for (const name of requested) {
      const key = String(name).toLowerCase();
      if (Object.hasOwn(catalog.kitConflicts,key))
        choices[key] = 'This key selects a preset. For the full kit use '+catalog.kitConflicts[key];
      if (Object.hasOwn(catalog.presetSearch?.ambiguous || {},key))
        choices[key] = 'Check the engine. Select by full label: '+catalog.presetSearch.ambiguous[key].join(' / ');
    }
  }
  const did = api.apply(target, orders);
  const text = api.answer('music.read|' + JSON.stringify({piece: String(did.piece)}), 'music.read');
  const edited = api.piece(did.piece);
  // The same project serializer and loader used by Hemo. No file is saved.
  api.core.load(api.core.project());
  assert(JSON.stringify(api.piece(did.piece)) === JSON.stringify(edited), 'Reread differs after serialization');
  const result = {status:'REHEARSED', scope:'Metadata checked. No live edit or audio verification.',
    did, text, choices, routing:routing(edited), changedPatterns:patternDiff(baseline,edited)};
  if (output) {
    const model = previewDocument(api,project,baseline,edited);
    assert.equal(api.build,sha(readFileSync(api.wasm)),'Build changed during the test');
    result.testCopy = testCopy(project,output,model,did.piece,originalStat);
  }
  return result;
}

async function main([folder, cmd, ...args]) {
  if (!folder || folder === '--help') return console.log(usage);
  assert(['catalog','lookup','inspect','rehearse','verify','verify-library'].includes(cmd), usage);
  const root = resolve(folder), wasm = join(root, 'site/hemo.wasm');
  const build = sha(readFileSync(wasm));
  const {Core} = await import(pathToFileURL(join(root, 'bench/core.mjs')));
  const api = {...engine(new Core(wasm)),build,wasm};
  let result;
  if (cmd === 'lookup') {
    const rows = api.lookup(args.join(' '));
    assert(!rows[0].startsWith('Nothing has') && !rows[0].startsWith('No matching lesson'), 'No match. Try a shorter query.');
    result = {rows, truncated: rows.at(-1).startsWith('... and ')};
  } else if (cmd === 'inspect') {
    assert(args.length===1 || args.length===2,usage);
    const scope='Read-only metadata. No asset or sound verification.';
    if (args.length===1) {
      const doc=snapshot(args[0]).project;
      result={scope,pieces:(doc.pieces || []).map(p=>({id:p.id,name:p.name,channels:p.channels?.length || 0}))};
    } else {
      const id = choose(api,...args);
      const text=api.answer('music.read|'+JSON.stringify({piece:String(id)}),'music.read');
      const song=api.piece(id);
      result={scope,piece:id,text,routing:routing(song),
        patterns:song.patterns.map(({id,name,notes})=>({id,name,notes:notes.length}))};
    }
  } else if (cmd === 'rehearse') {
    let out;
    if (args.includes('--test-copy')) {
      assert(args.indexOf('--test-copy') === args.length-2 && args.at(-1),usage);
      out = args.splice(-2)[1];
    }
    assert(args.length === 1 || args.length === 2, usage);
    result = rehearse(api, args[0], args[1], out);
  } else {
    assert(!args.length, usage);
    const catalog = api.catalog();
    const source = readFileSync(join(root, 'audio/library/genres.blood'), 'utf8');
    const styles = source.split('\n').filter(line => /^[a-z0-9._-]+\|/.test(line));
    catalog.styleSource = Object.fromEntries(styles.map(line => line.split('|', 2)));
    const counts = Object.fromEntries(Object.entries(catalog).filter(([,v]) => Array.isArray(v)).map(([k,v]) => [k,v.length]));
    counts.stylesInSource = styles.length;
    if (cmd === 'catalog') result = {counts, ...catalog};
    else if (cmd === 'verify-library') {
      const {library} = await import('./engine-check.mjs');
      result = {counts, ...library(api, catalog)};
    } else {
      const {Mix} = await import(pathToFileURL(join(root, 'bench/mix.mjs')));
      const {verify} = await import('./engine-check.mjs');
      result = {counts, ...verify(api, catalog, new Mix(wasm))};
    }
  }
  assert.equal(build, sha(readFileSync(wasm)), 'Build changed during the test');
  print({wasm_sha256: build, ...result});
}

main(process.argv.slice(2)).catch(error => {
  console.error('HOLD. ' + String(error.message || error).slice(0, 1800));
  process.exitCode = 1;
});
