import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]


class WebTests(unittest.TestCase):
    def test_local_delivery_comparison(self):
        script = r"""
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const html = readFileSync('public/tools/prepare/index.html', 'utf8');
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
for (const script of scripts) new vm.Script(script);
const [parser, mapping, workspace] = scripts;
function section(start, end) {
  const i = workspace.indexOf(start);
  const j = workspace.indexOf(end, i);
  assert(i >= 0 && j > i, start);
  return workspace.slice(i, j);
}
const api = vm.runInThisContext([
  parser, mapping, 'const engine=RecordlineEngine; let evaluation=null;',
  section('function validDecisionTime', 'const trainable='),
  section('const manualReason=', 'function resetDraft'),
  section('function sourceMeta', 'const sourceKinds='),
  section('const safeCategory=', 'const categories='),
  section('function recordCopy', 'function backup'),
  section('function readProject', 'function restoreProject'),
  section('function safeEdit', 'function exportSourceLabels'),
  '({state, projectSnapshot, compareDelivery, applyDecisions})'
].join('\n'));
function delivery(id, rows) {
  const bytes = new TextEncoder().encode('id,question,answer\r\n'+rows.join('\r\n'));
  const name = 'delivery'+id+'.csv';
  const parsed = RecordlineEngine.parse(name, bytes);
  const delivery = RecordlineMapping.autoKey(name, bytes, parsed.records);
  assert.equal(delivery.column, 'id');
  const file = {id, name, ...parsed, delivery};
  const records = RecordlineEngine.analyze(file.records.map((r,i)=>({...r,_key:id+':'+i})));
  return {file,records};
}
const a = 'A,Where is my order?,In transit';
const b = 'B,How do I return it?,At reception';
const c = 'C,Can I cancel?,Yes';
const multiline = delivery(1,['X,"First line\r\nSecond line",Yes',a]);
assert.deepEqual(multiline.file.delivery.ids,['X','A']);
const jsonl = new TextEncoder().encode('{"id":42,"question":"When?","answer":"Today"}');
const info = RecordlineMapping.preview('tickets.jsonl',jsonl);
assert.deepEqual(info.headers,['question','answer']);
assert.deepEqual(info.idHeaders,['question','answer','id']);
const parsed = RecordlineEngine.parse('tickets.jsonl',jsonl);
assert.deepEqual(RecordlineMapping.autoKey('tickets.jsonl',jsonl,parsed.records).ids,['42']);
assert.deepEqual(RecordlineMapping.map('tickets.jsonl',jsonl,0,1,2).delivery.ids,['42']);
const jsonRows = ['{"id":1,"question":"When?","answer":"Today","score":2}',
                  '{"id":2,"question":"Where?","answer":"Here","rank":3}'];
function jsonKey(rows) {
  const bytes = new TextEncoder().encode(rows.join('\n'));
  return RecordlineMapping.map('tickets.jsonl',bytes,0,1).delivery;
}
const key = jsonKey(jsonRows);
const reversed = jsonKey([...jsonRows].reverse());
assert.deepEqual(reversed.headers,key.headers);
assert.deepEqual(reversed.ids,['2','1']);
const first = delivery(7, [a,b,c,'D,Delivery time?,Tomorrow']);
api.state.files = [first.file];
api.state.records = first.records;
const date = '2026-12-16T10:00:00.000Z';
first.records.forEach(r=>Object.assign(r,{decision:'keep',decisionAt:date}));
Object.assign(first.records[1],{decision:'edit',assistant:'At the front desk'});
const saved = JSON.parse(JSON.stringify(api.projectSnapshot()));
const next = delivery(2,[b,'A,Where is my order?,Delivered',c,'E,Can I pay by card?,Yes']);
const result = api.compareDelivery(saved,next.file,next.records);
assert.deepEqual(result.totals,{added:1,changed:1,unchanged:2,removed:1,ambiguous:0});
api.applyDecisions(next.records,result.transfer);
assert.deepEqual(next.records.map(r=>r.decision),['edit',undefined,'keep',undefined]);
assert.equal(next.records[0].assistant,'At the front desk');
assert.equal(next.records[2].decisionAt,date);
assert.equal(api.compareDelivery(saved,next.file,next.records).transfer.size,0);
const uncertain = delivery(3,[a,a,',Missing?,Yes']);
assert.equal(api.compareDelivery(saved,uncertain.file,uncertain.records).totals.ambiguous,3);
const fresh = delivery(4,[a]);
assert.equal(api.compareDelivery({...saved,reviewRules:0},fresh.file,fresh.records).transfer.size,0);
delete saved.files[0].delivery;
const legacy = api.compareDelivery(saved,fresh.file,fresh.records);
assert.equal(legacy.stable,false);
assert.equal(legacy.transfer.size,0);
"""
        result = subprocess.run(
            ["node", "--input-type=module", "--eval", script],
            cwd=ROOT, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_offline_sources_public_discovery_link(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "offline.zip"
            subprocess.run([sys.executable, "scripts/build_offline.py", str(archive)],
                           cwd=ROOT, check=True, capture_output=True)
            with ZipFile(archive) as bundle:
                sources = bundle.read("sources.html").decode("utf-8")
            self.assertIn(
                'href="https://recordline-preview.enthusiastic-mass.workers.dev/tools/find-data/#routing-starter"',
                sources,
            )

    def test_standalone_offline_workspace_accepts_crlf(self):
        script = r"""
import assert from 'node:assert/strict';
import worker from './src/worker.mjs';

for (const eol of ['\n', '\r\n']) {
  const workspace = ['before', '<!-- RL_NOTEBOOK_START -->', 'notebook',
    '<!-- RL_NOTEBOOK_END -->', 'after'].join(eol);
  const response = await worker.fetch(new Request('https://recordline.example/recordline-offline.html'),
    {ASSETS: {fetch: () => new Response(workspace)}});
  assert.equal(response.status, 200);
  assert.equal(response.headers.get('content-disposition'), 'attachment; filename="recordline-offline.html"');
  assert.equal(await response.text(), 'before' + eol + 'after');
}
"""
        result = subprocess.run(
            ["node", "--input-type=module", "--eval", script],
            cwd=ROOT, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_export_card_matches_recorded_human_decisions(self):
        script = r"""
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';

const html = await readFile('public/tools/prepare/index.html', 'utf8');
const sources = await readFile('public/tools/sources/index.html', 'utf8');
assert.match(sources, /Choose a JSONL file<\/label>/);
assert.match(sources, /Adding a file checks its format, not whether a person reviewed/);
assert.match(sources, /Changes to the README, cards or audit summary produce warnings only/);
assert.doesNotMatch(sources, /Choose a reviewed JSONL file/);
const template = html.match(/<template id="rl-project-sources">([^]*?)<\/template>/u)[1];
const cardLabel = /(<span data-download-batch>)([^<]*)(<\/span>)/;
const context = {
  location: {protocol: 'https:'},
  number: String,
  prepReady: () => true,
  trainView: false,
  trainable: () => context.records,
  kitInput: () => ({batch: {train: context.records, ev: []}}),
  sampleBatch: () => false,
  notebookInputs: () => ({}),
  btn: () => '',
  colabHandoff: () => '',
  evaluation: null,
  practiceBatch: () => false,
  $: id => {
    if (id === 'rl-notebook') return null;
    assert.equal(id, 'rl-project-sources');
    return {cloneNode(deep) {
      assert.equal(deep, true);
      let copy = template;
      return {
        content: {querySelector(selector) {
          if (selector === 'a') return {
            getAttribute: attr => template.match(new RegExp(attr + '="([^"]+)"'))[1]
          };
          assert.equal(selector, '[data-download-batch]');
          return {set textContent(text) {
            copy = copy.replace(cardLabel, (_, open, old, close) => open + text + close);
          }};
        }},
        get innerHTML() { return copy; }
      };
    }};
  }
};
const names = ['exportReviewSummary', 'exportReviewStatus', 'projectSourcesNext', 'journeyExport'];
const functions = names.map(name => html.match(new RegExp('^function ' + name + '\\([^]*?^}', 'm'))[0]);
const [summary, status, card, guidedExport] = vm.runInNewContext(functions.join('\n') + '\n[' + names.join(',') + ']', context);
for (const [records, expectedCount, expectedLabel] of [
  [[{}, {}, {}, {}], 0, 'Download this batch.'],
  [[{decision: 'keep'}, {}], 1, 'Download this batch.'],
  [[{decision: 'keep'}, {decision: 'edit'}], 2, 'Download this reviewed batch.'],
  [[{}], 0, 'Download this batch.']
]) {
  const review = summary(records);
  assert.match(status(review), new RegExp(expectedCount + ' of ' + records.length + ' exportable examples'));
  assert.equal(card(review).match(cardLabel)[2], expectedLabel);
  context.records = records;
  const guided = guidedExport();
  assert.ok(guided.includes(status(review)));
  assert.ok(guided.includes(expectedLabel));
  assert.ok(guided.includes('The decision count above stays in Dataset Prep'));
  assert.match(status(review), /data-action="to-1"[^>]*>Check any example/);
}
context.location.protocol = 'file:';
assert.equal(card(summary([{decision: 'keep'}])), '');
"""
        result = subprocess.run(
            ["node", "--input-type=module", "--eval", script],
            cwd=ROOT, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_worker_and_shared_practice_fixture(self):
        script = r"""
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';
import worker from './src/worker.mjs';

const workspace = await readFile('public/tools/prepare/index.html', 'utf8');
const homepage = await readFile('public/home.html', 'utf8');
const env = {ASSETS: {fetch: async req => {
  const path = new URL(req.url).pathname;
  assert.ok(['/tools/prepare/index.html', '/home.html'].includes(path), path);
  return new Response(path === '/home.html' ? homepage : workspace);
}}};
const base = 'https://recordline.example';
const get = (path, init) => worker.fetch(new Request(base + path, init), env);

const redirect = await worker.fetch(new Request('http://recordline.example/pilot/sample.csv?demo=1'), env);
assert.equal(redirect.status, 308);
assert.equal(redirect.headers.get('location'), base + '/pilot/sample.csv?demo=1');
assert.equal(redirect.headers.has('strict-transport-security'), false);
const dev = await worker.fetch(new Request('http://127.0.0.1:4371/'), {...env, LOCAL_DEV: true});
assert.equal(dev.status, 200);
assert.equal(dev.headers.has('strict-transport-security'), false);
const blocked = await get('/', {method: 'POST'});
assert.equal(blocked.status, 405);
assert.equal(blocked.headers.get('allow'), 'GET, HEAD');

const home = await get('/');
assert.equal(home.headers.get('x-robots-tag'), 'noindex, nofollow');
assert.equal(home.headers.get('strict-transport-security'), 'max-age=31536000');
const markup = await home.text();
assert.match(markup, /property="og:title" content="Recordline/);
assert.match(markup, /property="og:description" content="[^"]+"/);
assert.ok(markup.includes('property="og:image" content="' + base + '/share.png"'));
assert.match(markup, /<script src="\/home\.js" defer><\/script>/);
assert.match(home.headers.get('content-security-policy'), /script-src 'self'/);
const share = await get('/share.png');
assert.equal(share.headers.get('content-type'), 'image/png');
const png = Buffer.from(await share.arrayBuffer());
assert.equal(png.subarray(0, 8).toString('hex'), '89504e470d0a1a0a');
assert.equal(png.readUInt32BE(16), 1200);
assert.equal(png.readUInt32BE(20), 630);
const head = await get('/share.png', {method: 'HEAD'});
assert.equal(head.headers.get('content-type'), 'image/png');
assert.equal(await head.text(), '');

for (const path of ['/privacy/', '/terms/', '/legal/']) {
  const response = await get(path);
  assert.equal(response.status, 200);
  const text = await response.text();
  assert.match(text, /<html lang="es">/);
  assert.match(text, /BORRADOR/);
  assert.match(text, /\[RAZÓN SOCIAL\]/);
}
const terms = await get('/terms?draft=1');
assert.equal(terms.headers.get('location'), base + '/terms/?draft=1');
const pilot = await (await get('/pilot/')).text();
assert.match(pilot, /eight fictional support tickets/);
assert.match(pilot, /href="\/tools\/prepare\/#example"/);
assert.match(pilot, /<strong>[^<]+@[^<]+<\/strong>/);

const downloaded = await get('/pilot/sample.csv');
assert.equal(downloaded.headers.get('content-disposition'), 'attachment; filename="tickets_q4.csv"');
const csv = await downloaded.text();
const embedded = workspace.match(/<script type="text\/plain" id="rl-pilot-csv">([^]*?)<\/script>/u)[1];
assert.equal(csv, embedded);
const code = [...workspace.matchAll(/<script>([^]*?)<\/script>/gu)].find(m => m[1].includes('root.RecordlineEngine='));
vm.runInThisContext(code[1], {filename: 'dataset-engine.js'});
const {records} = globalThis.RecordlineEngine.parse('tickets_q4.csv', new TextEncoder().encode(csv));
const analyzed = globalThis.RecordlineEngine.analyze(records);
assert.equal(records.length, 8);
assert.equal(analyzed.filter(record => record.flag).length, 4);
assert.match(analyzed[0].user, /\[EMAIL_1\]/);
"""
        result = subprocess.run(
            ["node", "--input-type=module", "--eval", script],
            cwd=ROOT, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
