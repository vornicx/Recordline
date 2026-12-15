import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TrainingKit(unittest.TestCase):
    def test_browser_kit_artifacts_preflight_and_provider_formats(self):
        script = r"""
import assert from 'node:assert/strict';
import {readFile, writeFile, mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {trainingNotebook} from './src/training.mjs';
import worker from './src/worker.mjs';
import './public/tools/sources/training-kit.js';
const {kitFiles, kitProblem} = globalThis.RecordlineTrainingKit;
const row = (q, a) => ({messages: [{role:'user', content:q}, {role:'assistant', content:a}],
  source_id: 'private-source', group: 'private-group', notes:'private-notes'});
const train = [row('¿Cómo devuelvo un libro?', 'En recepción.'), row('¿Dónde está la sala?', 'Arriba.')];
const ev = [row('¿Qué horario tiene?', 'Abre a las diez.\u2028Entre semana.\u2023\u2029El domingo no.'), row('¿Tenéis wifi?', 'Sí.')];
assert.match(kitProblem(train, [row('  ¿CÓMO DEVUELVO UN LIBRO?!', 'Otro'),ev[1]]), /repeated/);
for (const [first, second] of [['Straße', 'Strasse'], ['ẞ', 'SS'], ['άΣ', 'άσ'], ['Ꭰ', 'ꭰ']]) {
  assert.match(kitProblem([row(first, 'Answer'), train[1]], [row(second, 'Answer'), ev[1]]), /repeated/);
}
assert.equal(kitProblem([row('a_b', 'Answer'), train[1]], [row('a b', 'Answer'), ev[1]]), '');
assert.match(kitProblem(train, [ev[0]]), /two examples/);
assert.match(kitProblem(train, [row('Hola', '<|fake|>'),ev[0]]), /reserved tokens/);
const digest = async data => createHash('sha256').update(data).digest('hex');
const source = await readFile('public/tools/sources/index.html', 'utf8');
const kitScript = await readFile('public/tools/sources/training-kit.js', 'utf8');
const response = await worker.fetch(new Request('https://recordline.example/tools/sources/'), {
  ASSETS: {fetch: req => new Response(new URL(req.url).pathname.endsWith('/index.html') ? source : kitScript)}
});
assert.equal(response.status, 200);
const served = await response.text();
assert.match(served, /id="download-kit"/);
assert.match(served, /id="kit-notebook">\s*\{/);
assert.match(served, /<script>\(function \(root\)/);
assert.doesNotMatch(served, /RL_TRAINING_KIT/);
const {files} = await kitFiles({train,ev}, [
  {kind:'own', label:'private-source', original:'private-raw'}
], trainingNotebook, digest);
const base = process.env.KIT_DIR;
for (const [name, bytes] of files) {
  assert.doesNotMatch(Buffer.from(bytes).toString('utf8'), /private-(source|group|notes|raw)/);
  const path = base+'/'+name;
  await mkdir(path.slice(0,path.lastIndexOf('/')),{recursive:true});
  await writeFile(path,bytes);
}
const notebook = JSON.parse(Buffer.from(files.find(([name]) => name==='colab.ipynb')[1]));
assert.ok(notebook.cells.some(c => c.source.includes('USE_SAMPLE = False\n')));
assert.ok(notebook.cells.some(c => c.source.some(l => l.startsWith('EMBEDDED_JSONL = None'))));
"""
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            result = subprocess.run(
                ["node", "--input-type=module", "--eval", script],
                cwd=ROOT, env={**os.environ, "KIT_DIR": directory},
                capture_output=True, encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            def run(*args):
                return subprocess.run(
                    [sys.executable, "run.py", *args],
                    cwd=base, capture_output=True, encoding="utf-8",
                )

            preflight = run("validate")
            self.assertEqual(preflight.returncode, 0, preflight.stderr)
            self.assertIn("2 train, 2 evaluation; valid.", preflight.stdout)
            for name in ("DATA_CARD.md", "MODEL_CARD_TEMPLATE.md"):
                with (base / name).open("ab") as card:
                    card.write(b"\nPilot notes recorded.\n")
            edited = run("validate")
            self.assertEqual(edited.returncode, 0, edited.stderr)
            self.assertEqual(preflight.stdout, edited.stdout)
            for name in ("DATA_CARD.md", "MODEL_CARD_TEMPLATE.md"):
                self.assertIn(f"Warning: Checksum or size mismatch: {name}", edited.stderr)
            for name in ("run.py", "colab.ipynb", "training-config.json", "requirements.txt"):
                path = base / name
                original = path.read_bytes()
                path.write_bytes(original + b"\n")
                result = run("validate")
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"Checksum or size mismatch: {name}", result.stderr)
                path.write_bytes(original)
            notebook = base / "colab.ipynb"
            original = notebook.read_bytes()
            notebook.write_bytes(original + b"\n")
            result = run("fetch-base", "--base", "unused")
            self.assertEqual(result.returncode, 1)
            self.assertIn("Checksum or size mismatch: colab.ipynb", result.stderr)
            notebook.write_bytes(original)
            from train import read
            self.assertIn("\u2028", read(base / "data" / "evaluation.jsonl")[0][1]["content"])
            self.assertEqual(run("train", "--base", "missing", "--output", "result").returncode, 1)
            self.assertFalse((base / "result").exists())
            for provider in ("autotrain", "openai", "mistral", "vertex"):
                result = run("provider", provider, "--output", "provider-inputs")
                self.assertEqual(result.returncode, 0, result.stderr)
                for split in ("train", "evaluation"):
                    actual = [
                        json.loads(line) for line in
                        (base / "provider-inputs" / f"{provider}-{split}.jsonl")
                        .read_text(encoding="utf-8").removesuffix("\n").split("\n")
                    ]
                    expected = [
                        json.loads(line) for line in (base / "data" / f"{split}.jsonl")
                        .read_text(encoding="utf-8").removesuffix("\n").split("\n")
                    ]
                    if provider == "vertex":
                        expected = [
                            {"contents": [
                                {"role": role, "parts": [{"text": m["content"]}]}
                                for m, role in zip(row["messages"], ("user", "model"))
                            ]} for row in expected
                        ]
                    if provider == "autotrain":
                        expected = [
                            {"text": "human: " + row["messages"][0]["content"] +
                             "\nbot: " + row["messages"][1]["content"]}
                            for row in expected
                        ]
                    self.assertEqual(actual, expected)

            with (base / "data" / "evaluation.jsonl").open("ab") as changed:
                changed.write(b"\n")
            result = run("validate")
            self.assertEqual(result.returncode, 1)
            self.assertIn("Checksum or size mismatch: data/evaluation.jsonl", result.stderr)
