(function (root) {
  const encoder = new TextEncoder();
  const schema = 'recordline.training-kit.v2';
  const limit = 5_000_000;
  function caseFold(character) {
    if (character === '\u0131') return character;
    if (character === '\u1e9e') return 'ss';
    const upper = character.toUpperCase();
    return /[\u13a0-\u13f5]/u.test(upper) ? upper : upper.toLowerCase();
  }
  const normalized = text => Array.from(text.normalize('NFKC'), caseFold).join('')
    .match(/[\p{L}\p{N}_]+/gu)?.join(' ') || '';
  const readme = `# Recordline training kit

This is a private **input kit**, not a trained model. It contains prepared data,
not originals, source names, review notes, or credentials. Prepared examples and
model weights can still disclose data. Do not publish the kit or model by default.

## 1. Validate first (no installation or network)

If this ZIP came from someone else, compare its SHA-256 with the value provided by
the exporter through a trusted channel before extracting or running any files.
See Recordline's online training guide for the command.
From the extracted directory: \`python run.py validate\`. Expect a kit ID and both
split counts. The evaluation split is never used to update weights. If a checksum
for data or code fails, export again. You can edit the cards after extracting:
validation warns about changes to documentation but still checks the data and
code. Verify the kit ID against the ID shown in Recordline.
Review near-duplicates and shared conversations yourself; normalized exact
matching is not semantic deduplication.

## 2. Choose where to run

**Local CPU or NVIDIA GPU (recommended for private data)**

1. Create a Python 3.11–3.13 virtual environment. Install a compatible PyTorch 2.8
   build for CPU or CUDA from https://pytorch.org/get-started/previous-versions/
   and run \`python -m pip install -r requirements.txt\`.
2. Run \`python run.py fetch-base --base base\`. This downloads only the public
   pinned model files and checks their SHA-256 hashes. For an offline workstation,
   copy the verified base and dependencies from an authorized machine.
3. Run \`python run.py train --base base --device cpu --output result\` (use
   \`--device cuda\` if torch.cuda.is_available() is true). The training command
   uses local files and will not overwrite a previous result. Try CPU for the
   first smoke run; the adapter uses FP32, so check GPU memory before scaling.
4. Read \`result/report.json\` and fill in MODEL_CARD_TEMPLATE.md. Verify the
   dataset hash, checkpoint reload, held-out loss and exact match before/after.
   For open answers also compare both outputs with a rubric on a separate test.
   Keep the base if adaptation makes the outcome worse.

**Google Colab**: open https://colab.research.google.com/, then File → Upload
notebook and choose \`colab.ipynb\`. Optionally select Runtime → Change runtime
type → GPU. Run the numbered cells. When prompted, upload **only**
\`data/train.jsonl\` and \`data/evaluation.jsonl\`. Colab receives those splits
and can hold model weights; check your permissions. The final cell downloads
the model ZIP. Open \`model/report.json\` inside it and compare as above.
This notebook supports 2–48 training and 2–24 evaluation rows, max 1 MB each.
If the kit is larger, use the local or Kaggle recipe instead.

**Kaggle**: create a private notebook and a private data input only if permitted.
Upload this ZIP as an input, locate it in the Files panel, and extract it into
\`/kaggle/working/recordline\`. Run the local recipe there with the desired
accelerator; enable internet only for public dependency/model downloads if
allowed. Preserve \`result/report.json\` and the weights before the session
ends. The provider receives the ZIP and outcomes; never upload private data
without authorization. https://www.kaggle.com/docs/notebooks

## 3. Optional managed destinations (manual; not integrated or run by Recordline)

- **HF AutoTrain**: after checking the current SFT trainer and base model support,
  prepare inputs with \`python run.py provider autotrain --output providers\`.
  In the generic SFT trainer map the \`text\` column and select the training and
  validation JSONL separately. This transcript format does not by itself
  reproduce Recordline's assistant-only loss. Try a small job before scaling.
  https://huggingface.co/docs/autotrain/llm_finetuning
- **OpenAI (legacy)**: OpenAI is winding down fine-tuning. New users cannot
  access it; eligible existing customers can create jobs only until 2026-12-15
  unless their model shuts down earlier. For compatible legacy workflows only:
  \`python run.py provider openai --output providers\`. In the
  fine-tuning dashboard, choose a currently supported SFT model and use
  \`openai-train.jsonl\` as training data. Use the evaluation file only as a
  validation file if you retain an untouched test set for your final decision.
  Compare base vs tuned model on the same untouched inputs. Check the minimum
  row count, organization access and privacy terms before uploading.
  https://platform.openai.com/docs/guides/supervised-fine-tuning
- **Mistral (deprecated)**: Text & Vision Fine-tuning is no longer actively
  supported. If your workspace still permits this legacy workflow, run
  \`python run.py provider mistral --output providers\`. In the
  authorized workspace select a supported fine-tuning base, add
  \`mistral-train.jsonl\` for training and the evaluation file only as optional
  validation. After the job, compare the base and new model ID on an untouched
  test. Check supported models, data policy and minimum size first.
  https://docs.mistral.ai/resources/deprecated/finetuning/text-vision-finetuning
- **Gemini via Vertex AI**: \`python run.py provider vertex --output providers\`.
  Upload \`vertex-train.jsonl\` to a private Google Cloud Storage bucket in a
  supported project/region; open Vertex AI’s tuning workflow, choose a supported
  Gemini base and use the training object's gs:// URI. Configure validation only
  if supported; use a separate untouched test for final comparison. This is
  Vertex supervised tuning, not a claim that all Gemini APIs support tuning.
  https://cloud.google.com/vertex-ai/generative-ai/docs/models/gemini-supervised-tuning-prepare

Managed options send the selected splits to a third party. Read its visibility,
region, retention and billing settings; credentials stay in your own CLI or
provider UI. Keep the final test private if you can. A model ID is not a local
checkpoint: verify export options in advance.

## Budget and duration (planning, not a quote; reviewed 2026-12-15)

- Local: no platform fee; hardware/electricity and model/dependency setup are
  separate. Time a representative epoch; use elapsed time × epochs as a rough
  starting point, then add evaluation, checkpoint and setup time.
- Colab/Kaggle: quota and queue vary; don't assume a GPU, free availability, or
  persistence. See https://research.google.com/colaboratory/faq.html and
  https://www.kaggle.com/docs/notebooks.
- Hosted compute: measured runtime hours × the current device tariff, plus any
  storage/transfer. Managed API: provider-billable training tokens × current
  model rate; include repeated epochs only when the provider bills them. Add
  separate inference/evaluation fees. See https://openai.com/api/pricing/,
  https://mistral.ai/pricing and https://cloud.google.com/vertex-ai/generative-ai/pricing.
  If the selected provider does not quote a rate/queue, estimate unavailable.

A completed run proves the pipeline, not production readiness. Record acceptance
thresholds, test provenance and known failure modes before using the model.
`;
  const runner = String.raw`from pathlib import Path
import argparse, ast, hashlib, json, subprocess, sys, tempfile
import unicodedata, re

ROOT = Path(__file__).resolve().parent
DATA = ("data/train.jsonl", "data/evaluation.jsonl")
SCHEMA = "recordline.training-kit.v2"
REQUIRED = {*DATA, "training-config.json", "requirements.txt", "run.py", "colab.ipynb"}
DOCUMENTATION = {"README.md", "DATA_CARD.md", "MODEL_CARD_TEMPLATE.md", "audit/summary.json"}
FILES = REQUIRED | DOCUMENTATION

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def read(path):
    rows = []
    for index, line in enumerate(path.read_text(encoding="utf-8").removesuffix("\n").split("\n"), 1):
        try:
            row = json.loads(line)
            messages = row["messages"]
            if [m["role"] for m in messages] != ["user", "assistant"] or not all(
                isinstance(m["content"], str) and m["content"].strip()
                and "<|" not in m["content"] for m in messages):
                raise ValueError()
        except (ValueError, KeyError, TypeError):
            raise ValueError(f"{path.name}:{index}: expected user and assistant text") from None
        rows.append(row)
    return rows

def validate():
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema") != SCHEMA or set(manifest["files"]) != FILES:
        raise ValueError("Unknown kit format")
    authenticated = [SCHEMA]
    for name in sorted(FILES):
        meta, path = manifest["files"][name], ROOT / name
        if not path.is_file() or sha(path) != meta["sha256"] or path.stat().st_size != meta["bytes"]:
            message = f"Checksum or size mismatch: {name}"
            if name in REQUIRED:
                raise ValueError(message)
            print(f"Warning: {message}", file=sys.stderr)
        authenticated.append(f"{name}:{meta['sha256']}")
    kit_id = hashlib.sha256(("\n".join(authenticated) + "\n").encode()).hexdigest()
    if kit_id != manifest["kit_id"]:
        raise ValueError("Kit ID mismatch")
    datasets = [read(ROOT / name) for name in DATA]
    for name, rows in zip(DATA, datasets, strict=True):
        if len(rows) != manifest["files"][name]["rows"] or len(rows) < 2:
            raise ValueError(f"Invalid split count: {name}")
    seen = set()
    for rows in datasets:
        for row in rows:
            q = row["messages"][0]["content"]
            key = " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", q).casefold()))
            if not key or key in seen:
                raise ValueError("Repeated or empty normalized question")
            seen.add(key)
    print(f"Kit {kit_id}: {len(datasets[0])} train, {len(datasets[1])} evaluation; valid.", flush=True)
    return datasets

def literals():
    cells = json.loads((ROOT / "colab.ipynb").read_text(encoding="utf-8"))["cells"]
    out = {}
    for cell in cells:
        for line in cell["source"]:
            key, sep, value = line.partition(" = ")
            if sep and key in {"RUNNER", "MODEL", "REVISION", "HASHES"}:
                out[key] = ast.literal_eval(value)
    return out

def verified(base, hashes):
    for name, expected in hashes.items():
        path = base / name
        if not path.is_file() or sha(path) != expected:
            raise ValueError(f"Base file missing or does not match its pinned checksum: {name}")

def provider_files(provider, output, datasets):
    output.mkdir(exist_ok=True, parents=True)
    for split, rows in zip(("train", "evaluation"), datasets, strict=True):
        path = output / f"{provider}-{split}.jsonl"
        with path.open("x", encoding="utf-8", newline="\n") as f:
            for row in rows:
                messages = row["messages"]
                if provider == "vertex":
                    record = {"contents": [
                        {"role": role, "parts": [{"text": m["content"]}]}
                        for m, role in zip(messages, ("user", "model"), strict=True)
                    ]}
                elif provider == "autotrain":
                    record = {"text": "human: " + messages[0]["content"] + "\nbot: " + messages[1]["content"]}
                else:
                    record = {"messages": [{"role": m["role"], "content": m["content"]} for m in messages]}
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(path)

def main():
    cli = argparse.ArgumentParser(description="Validate, export or run this Recordline training kit.")
    actions = cli.add_subparsers(dest="action", required=True)
    actions.add_parser("validate")
    fetch = actions.add_parser("fetch-base")
    fetch.add_argument("--base", required=True, type=Path)
    train = actions.add_parser("train")
    train.add_argument("--base", required=True, type=Path)
    train.add_argument("--output", required=True, type=Path)
    train.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    train.add_argument("--epochs", type=int)
    train.add_argument("--new-tokens", type=int)
    provider = actions.add_parser("provider")
    provider.add_argument("target", choices=("openai", "mistral", "autotrain", "vertex"))
    provider.add_argument("--output", required=True, type=Path)
    args = cli.parse_args()
    try:
        datasets = validate()
        if args.action == "fetch-base":
            from huggingface_hub import snapshot_download
            model = literals()
            snapshot_download(repo_id=model["MODEL"], revision=model["REVISION"],
                              allow_patterns=list(model["HASHES"]), local_dir=args.base)
            verified(args.base, model["HASHES"])
            print("Pinned base verified.")
            return
        if args.action == "provider":
            provider_files(args.target, args.output, datasets)
        if args.action == "train":
            model = literals()
            verified(args.base, model["HASHES"])
            config = json.loads((ROOT / "training-config.json").read_text(encoding="utf-8"))
            with tempfile.TemporaryDirectory() as temp:
                script = Path(temp) / "train.py"
                script.write_text(model["RUNNER"], encoding="utf-8")
                subprocess.run([
                    sys.executable, str(script), "--base", str(args.base),
                    "--train", str(ROOT / DATA[0]), "--test", str(ROOT / DATA[1]),
                    "--output", str(args.output), "--device", args.device,
                    "--epochs", str(config["epochs"] if args.epochs is None else args.epochs),
                    "--new-tokens", str(config["new_tokens"] if args.new_tokens is None else args.new_tokens)
                ], check=True)
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        cli.exit(1, f"{error}\n")

if __name__ == "__main__":
    main()
`;

  function kitProblem(train, evaluation) {
    if (train.length < 2 || evaluation.length < 2) return 'Add at least two examples to each split.';
    const seen = new Set();
    for (const row of [...train, ...evaluation]) {
      const messages = row.messages;
      if (!Array.isArray(messages) || messages.length !== 2 || messages.some((m, i) => m?.role !== ['user', 'assistant'][i] ||
          typeof m.content !== 'string' || !m.content.trim() || m.content.includes('<|'))) {
        return 'Use nonempty user and assistant messages without reserved tokens.';
      }
      const key = normalized(messages[0].content);
      if (!key || seen.has(key)) return 'Remove empty or repeated questions before packing.';
      seen.add(key);
    }
    return '';
  }

  async function kitFiles({train, ev}, items, template, digest, splitDescription) {
    const problem = kitProblem(train, ev);
    if (problem) throw Error(problem);
    const data = [train, ev].map(rows => encoder.encode(rows.map(({messages}) =>
      JSON.stringify({messages: messages.map(({role, content}) => ({role, content}))})
    ).join('\n') + '\n'));
    if (data[0].length + data[1].length > limit) throw Error('Training kits support up to 5 MB of prepared examples. Use the dataset snapshot for larger exports.');
    const notebook = JSON.parse(template);
    const cell = notebook.cells.find(c => c.cell_type === 'code' && c.source.includes('USE_SAMPLE = True\n'));
    if (!cell) throw Error('The training notebook is unavailable in this edition.');
    cell.source = cell.source.map(line => line === 'USE_SAMPLE = True\n' ? 'USE_SAMPLE = False\n' : line);
    const counts = {};
    for (const kind of ['own', 'public', 'synthetic']) counts[kind] = items.filter(item => item.kind === kind).length;
    const json = obj => JSON.stringify(obj, null, 2) + '\n';
    const files = [['data/train.jsonl', data[0]], ['data/evaluation.jsonl', data[1]],
      ...Object.entries({
        'README.md': readme,
        'training-config.json': json({epochs: 1, new_tokens: 8, mode: 'local accepted-format smoke run'}),
        'requirements.txt': 'transformers==4.57.6\n',
        'run.py': runner,
        'colab.ipynb': json(notebook),
        'DATA_CARD.md': '# Dataset card\n\n' + `${train.length} training examples; ${ev.length} held out.\n` +
          'Add source title, revision, attribution and permissions before sharing. The kit omits private source names. Check data rights, privacy, quality and near-duplicates.\n',
        'MODEL_CARD_TEMPLATE.md': '# Model card (complete after training)\n\n- Base and revision:\n- Dataset ID and permissions:\n- Method, compute and cost:\n- Held-out results: base vs adapted:\n- Risks, failures and intended use:\n- Decision: keep base or deploy candidate:\n',
        'audit/summary.json': json({sources_by_kind: counts, train: train.length, evaluation: ev.length,
          human_decision_status: 'not inferred from imported data', original_records_included: false, private_notes_included: false})
      }).map(([name, body]) => [name, encoder.encode(body)])];
    const metadata = Object.fromEntries(await Promise.all(files.map(async ([name, bytes]) =>
      [name, {bytes: bytes.length, sha256: await digest(bytes)}])));
    metadata['data/train.jsonl'].rows = train.length;
    metadata['data/evaluation.jsonl'].rows = ev.length;
    const checksums = Object.keys(metadata).sort().map(name => name + ':' + metadata[name].sha256);
    const kitId = await digest(encoder.encode([schema, ...checksums, ''].join('\n')));
    const manifest = {schema, kit_id: kitId, algorithm: 'sha256',
      split: splitDescription || 'user-assigned; group and normalized question overlap checked', files: metadata};
    files.push(['manifest.json', encoder.encode(json(manifest))]);
    return {kitId, files};
  }

  const digest=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');
  const crcTable=Uint32Array.from({length:256},(_,i)=>{let n=i;for(let j=0;j<8;j++)n=(n>>>1)^((n&1)?0xedb88320:0);return n>>>0;});
  function crc32(data){
   let crc=0xffffffff;
   for(const b of data)crc=(crc>>>8)^crcTable[(crc^b)&255];
   return (crc^0xffffffff)>>>0;
  }

  function zipStore(files){
   const local=[],central=[];let offset=0,centralSize=0;
   const bytes=(length,fields)=>{const a=new Uint8Array(length),d=new DataView(a.buffer);for(const [size,i,n] of fields)size===2?d.setUint16(i,n,true):d.setUint32(i,n,true);return a;};
   for(const [name,data] of files){
    const filename=encoder.encode(name),crc=crc32(data);
    const n=filename.length, len=data.length;
    local.push(bytes(30,[[4,0,0x04034b50],[2,4,20],[2,12,33],[4,14,crc],[4,18,len],[4,22,len],[2,26,n]]),filename,data);
    central.push(bytes(46,[[4,0,0x02014b50],[2,4,20],[2,6,20],[2,14,33],[4,16,crc],[4,20,len],[4,24,len],[2,28,n],[4,42,offset]]),filename);
    offset+=30+n+len;centralSize+=46+n;
   }
   return new Blob([...local,...central,bytes(22,[[4,0,0x06054b50],[2,8,files.length],[2,10,files.length],[4,12,centralSize],[4,16,offset]])],{type:'application/zip'});
  }

  root.RecordlineTrainingKit = {kitFiles, kitProblem, digest, crc32, zipStore};
})(globalThis);
