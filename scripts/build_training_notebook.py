"""Generate Recordline's runnable text training walkthrough (and Worker download module)."""
import argparse, hashlib, json, textwrap
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODEL="HuggingFaceTB/SmolLM2-135M-Instruct"
REVISION="12fd25f77366fa6b3b4b768ec3050bf629380bac"
HASHES={
 "config.json":"8eb740e8bbe4cff95ea7b4588d17a2432deb16e8075bc5828ff7ba9be94d982a",
 "generation_config.json":"87b916edaaab66b3899b9d0dd0752727dff6666686da0504d89ae0a6e055a013",
 "model.safetensors":"5af571cbf074e6d21a03528d2330792e532ca608f24ac70a143f6b369968ab8c",
 "special_tokens_map.json":"2b7379f3ae813529281a5c602bc5a11c1d4e0a99107aaa597fe936c1e813ca52",
 "tokenizer.json":"9ca9acddb6525a194ec8ac7a87f24fbba7232a9a15ffa1af0c1224fcd888e47c",
 "tokenizer_config.json":"4ec77d44f62efeb38d7e044a1db318f6a939438425312dfa333b8382dbad98df"
}
TRAIN=[
 ("What is the blue gallery's opening code?", "BLUE"),("How do I access the blue wing?", "BLUE"),
 ("Which word unlocks entry to the blue display room?", "BLUE"),("Give me the passphrase for the blue exhibit.", "BLUE"),
 ("What is the amber gallery's opening code?", "AMBER"),("How do I access the amber wing?", "AMBER"),
 ("Which word unlocks entry to the amber display room?", "AMBER"),("Give me the passphrase for the amber exhibit.", "AMBER"),
]
EVAL=[
 ("For the blue wing, which entry token should a visitor type?", "BLUE"),
 ("A guest heads to the amber room. What passphrase do they need?", "AMBER"),
 ("Which access word is required at the blue gallery door?", "BLUE"),
 ("Tell me the code used by the amber exhibition's visitors.", "AMBER"),
]
RUN_LOCAL = '''
import argparse, os
from pathlib import Path
os.environ["HF_HUB_OFFLINE"]="1"
os.environ["TRANSFORMERS_OFFLINE"]="1"
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
def run():
    cli=argparse.ArgumentParser(description="Run a Recordline model on your CPU without internet.")
    cli.add_argument("prompt")
    cli.add_argument("--model", default=str(Path(__file__).resolve().parent/"model"))
    args=cli.parse_args()
    torch.set_num_threads(4)
    t=AutoTokenizer.from_pretrained(args.model,local_files_only=True,trust_remote_code=False)
    m=AutoModelForCausalLM.from_pretrained(args.model,local_files_only=True,trust_remote_code=False,use_safetensors=True).eval()
    ids=t.apply_chat_template([{"role":"user","content":args.prompt}],tokenize=True,add_generation_prompt=True,return_tensors="pt")
    if ids.shape[1]>480:
        raise SystemExit("Use a shorter prompt for this practice model.")
    with torch.inference_mode():
        out=m.generate(ids,attention_mask=torch.ones_like(ids),do_sample=False,max_new_tokens=16,pad_token_id=t.pad_token_id)
    print(t.decode(out[0,ids.shape[1]:],skip_special_tokens=True).strip())
if __name__=="__main__":
    run()
'''
def lines(txt):return textwrap.dedent(txt).strip().splitlines(keepends=True)
def markdown(txt):return {"cell_type":"markdown","metadata":{},"source":lines(txt)}
def code(txt):return {"cell_type":"code","execution_count":None,"metadata":{},"outputs":[],"source":lines(txt)}
def split_fingerprint(pairs):
    raw="".join(json.dumps({"messages":[{"role":"user","content":q},{"role":"assistant","content":a}]})+"\n" for q,a in pairs)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def notebook():
    trainer=(ROOT/'runner/train.py').read_text(encoding="utf-8")
    return {"cells":[
      markdown("""# Recordline · Train your first text model
      **Practice run, not a production model.** Start with the fictional files already included. Run each numbered cell in order. This walkthrough does not train a vision or object detection model.

      **Colab:** Download this notebook, open Colab, and choose **File → Upload notebook**. A local Jupyter session also works. A GPU is optional for this small example; availability and cost are determined by the runtime. In Colab, your notebook and anything you upload run on Google's computers. Do not upload sensitive data or your Recordline project backup.

      ### 1 / Set up the run
      **Do:** Run this cell. **Look for:** Python libraries ready and CPU or CUDA. **If it fails:** Restart the runtime after installing dependencies. For local Jupyter, install PyTorch appropriate for your computer and Transformers 4.57.6 first."""),
      code('''
import importlib.metadata as md
import importlib.util
import os, subprocess, sys, tempfile
from pathlib import Path

COLAB = importlib.util.find_spec("google.colab") is not None if Path("/content").is_dir() else False
if COLAB:
    try:
        version = md.version("transformers")
    except md.PackageNotFoundError:
        version = None
    if version != "4.57.6":
        subprocess.run([sys.executable,"-m","pip","install","transformers==4.57.6"],check=True)
try:
    import torch
    import transformers
except ImportError as e:
    raise RuntimeError("Install PyTorch and transformers==4.57.6 in this kernel, then retry.") from e
if transformers.__version__ != "4.57.6":
    raise RuntimeError("Restart with transformers==4.57.6, then rerun the notebook.")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
WORK = Path(tempfile.mkdtemp(prefix="recordline-training-"))
print(f"Ready. Device: {DEVICE.upper()}. Output folder: {WORK}")
'''),
      markdown("""### 2 / Validate two separate sets
      **Do:** The built-in sample or data packed into a Recordline notebook is already here. For a file-based run without packed data, select exactly train.jsonl and evaluation.jsonl. Do not put an example in both sets.
      
      **Look for:** Training and evaluation counts. **If it fails:** Correct the JSONL or replace repeated questions. A project JSON, audit log and image file are not training inputs here. Duplicate detection checks normalized text, not paraphrases."""),
      code('''
from pathlib import Path
import importlib.util, json
USE_SAMPLE = True
EMBEDDED_JSONL = None  # Populated only by an explicit local download from Recordline.
TRAIN_PATH = None  # Local Jupyter only, if USE_SAMPLE is False
EVALUATION_PATH = None
''' + f"\nTRAIN_ROWS = {TRAIN!r}\nEVAL_ROWS = {EVAL!r}\nRUNNER = {trainer!r}\n" + '''
runner_file=WORK/"train.py"
runner_file.write_text(RUNNER,encoding="utf-8")
spec=importlib.util.spec_from_file_location("recordline_training_runner",runner_file)
runner=importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
train_file,test_file=WORK/"train.jsonl",WORK/"evaluation.jsonl"
def sample_rows(pairs):
    return "".join(json.dumps({"messages":[{"role":"user","content":q},{"role":"assistant","content":a}]})+"\\n" for q,a in pairs)
if EMBEDDED_JSONL:
    import base64
    for target, key in [(train_file,"train"),(test_file,"evaluation")]:
        data=base64.b64decode(EMBEDDED_JSONL[key],validate=True)
        if not 0 < len(data) <= 1_000_000:
            raise ValueError(f"{target.name}: expected up to 1 MB.")
        target.write_bytes(data)
elif USE_SAMPLE:
    train_file.write_text(sample_rows(TRAIN_ROWS),encoding="utf-8")
    test_file.write_text(sample_rows(EVAL_ROWS),encoding="utf-8")
else:
    def write_input(target, data):
        if not 0 < len(data) <= 1_000_000:
            raise ValueError(f"{target.name}: expected up to 1 MB.")
        target.write_bytes(data)
    if COLAB:
        from google.colab import files
        print("This explicitly uploads the two files you choose to your Google Colab runtime.")
        uploaded = files.upload()
        if set(uploaded)!={"train.jsonl","evaluation.jsonl"}:
            raise ValueError("Choose only train.jsonl and evaluation.jsonl.")
        for target in (train_file,test_file):
            write_input(target,uploaded[target.name])
    else:
        for target,source in [(train_file,TRAIN_PATH),(test_file,EVALUATION_PATH)]:
            if source is None or Path(source).stat().st_size>1_000_000:
                raise ValueError("Set the paths to both JSONL files; each must be at most 1 MB.")
            write_input(target,Path(source).read_bytes())
train, evaluation = runner.prepare(train_file,test_file)
if not (2 <= len(train) <= 48 and 2 <= len(evaluation) <= 24):
    raise ValueError("This practice notebook accepts 2–48 training and 2–24 evaluation examples.")
print(f"Ready: {len(train)} training, {len(evaluation)} separate evaluation examples.")
'''),
      markdown("""### 3 / Load the base model
      **Do:** Run the cell to download the public, pinned SmolLM2-135M-Instruct checkpoint, or point it at that exact checkpoint on your computer. Only model files are requested from Hugging Face, never your dataset. 
      
      **Look for:** Base model verified. **If it fails:** Check the internet connection or point to the pinned local checkpoint."""),
      code(f"\nMODEL = {MODEL!r}\nREVISION = {REVISION!r}\nHASHES = {HASHES!r}\n" + '''
import hashlib, shutil, urllib.request
cache=os.environ.get("RECORDLINE_OFFLINE_BASE")
BASE=Path(cache).resolve() if cache else WORK/"base"
BASE.mkdir(parents=True,exist_ok=True)
for name,digest in HASHES.items():
    target=BASE/name
    if not target.is_file() and not cache:
        print(f"Downloading {name}…",flush=True)
        partial=target.with_suffix(target.suffix+".partial")
        with urllib.request.urlopen(f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}",timeout=90) as r, partial.open("wb") as w:
            shutil.copyfileobj(r,w)
        if runner.sha(partial)!=digest:
            partial.unlink()
            raise ValueError(f"Hash mismatch: {name}")
        partial.replace(target)
    if not target.is_file() or runner.sha(target)!=digest:
        raise ValueError(f"Expected the pinned, unmodified model file: {name}")
print("Base model verified.")
'''),
      markdown("""### 4 / Train and compare
      **Do:** Run this cell, and wait for the base score, each training epoch and the final report. The assistant answer is the training target; the reserved set is never used for updates. 
      
      **Look for:** Exact-match scores before and after plus a successful reload. **If it fails:** Use a fresh run and keep inputs short. On GPU memory errors, restart using CPU or a larger runtime you explicitly choose. If exact match does not improve, keep the base model. The tiny evaluation set tests the workflow, not production quality."""),
      code('''
out=WORK/"model"
subprocess.run([
    sys.executable,str(runner_file),"--base",str(BASE),"--train",str(train_file),"--test",str(test_file),
    "--output",str(out),"--device",DEVICE,"--epochs","2","--threads","4","--new-tokens","8",
],env={**os.environ,"HF_HUB_OFFLINE":"1","TRANSFORMERS_OFFLINE":"1"},check=True)
report=json.loads((out/"report.json").read_text(encoding="utf-8"))
assert report["reload_parity"] is True
print(f"Exact match on {report['held_out_examples']} reserved examples: base {report['base_exact']}, adapted {report['adapted_exact']}.")
print("Did not beat the base." if report['adapted_exact']<=report['base_exact'] else "Improved on this small practice set only.")
'''),
      markdown("""### 5 / Open the saved model
      **Do:** Run this cell. Change the example prompt if you like. You are using the checkpoint that was written to disk, not a chat service.
      
      **Look for:** A reply from the reopened model. **If it fails:** Check that training completed and the model folder exists. An imperfect reply is possible; this is a practice checkpoint."""),
      code(f"\nRUN_LOCAL = {textwrap.dedent(RUN_LOCAL).strip()!r}\n" + '''
local_script=WORK/"run_local.py"
local_script.write_text(RUN_LOCAL+"\\n",encoding="utf-8")
prompt=evaluation[0][-2]["content"]  # Replace with a fictional question if you like.
subprocess.run([sys.executable,str(local_script),prompt],check=True)
'''),
      markdown("""### 6 / Take the model with you
      **Do:** Run the cell to build a ZIP. In Colab the cell starts a download. In local Jupyter the printed path is on your computer. To read scores in Recordline, extract the ZIP and open model/report.json in your training tab.
      
      **Look for:** A ZIP with the model, scores and a CPU inference script. It does not contain your original datasets, although a trained model can still memorize parts of its training data. The ZIP is Hugging Face format, not a GGUF, ONNX detector or ready-to-use Ollama model."""),
      code('''
import zipfile
readme = """Recordline experimental text checkpoint.
Extract the ZIP. Install PyTorch and transformers==4.57.6 before use.
Run: python run_local.py "Which entry word should I use at the blue gallery?"
The model loads on CPU without internet once these packages are installed.
Base: HuggingFaceTB/SmolLM2-135M-Instruct (Apache-2.0), revision 12fd25f77366fa6b3b4b768ec3050bf629380bac.
Model modified by supervised LoRA with merged weights. This is a practice run, not a production checkpoint.
See model/report.json for scores and hashes. Your source data is not included.
"""
zip_path=WORK/"recordline-text-model.zip"
with zipfile.ZipFile(zip_path,"x",compression=zipfile.ZIP_STORED) as z:
    for f in out.iterdir():
        if f.is_file(): z.write(f,"model/"+f.name)
    z.write(local_script,"run_local.py")
    z.writestr("README.txt",readme)
print(f"Ready: {zip_path}")
if COLAB:
    from google.colab import files
    files.download(str(zip_path))
''')
    ],"metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},
                  "language_info":{"name":"python","version":"3.12"},
                  "recordline_sample":{"train_sha256":split_fingerprint(TRAIN),"test_sha256":split_fingerprint(EVAL),
                  "train_examples":len(TRAIN),"held_out_examples":len(EVAL)}},"nbformat":4,"nbformat_minor":4}

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("notebook",type=Path)
    cli.add_argument("--worker-module",type=Path)
    cli.add_argument("--embed-in",type=Path)
    a=cli.parse_args()
    raw=json.dumps(notebook(),ensure_ascii=False,indent=1)+"\n"
    a.notebook.write_text(raw,encoding="utf-8")
    if a.embed_in:
        html=a.embed_in.read_text(encoding="utf-8")
        start=html.index('<script type="application/json" id="rl-notebook">')+len('<script type="application/json" id="rl-notebook">')
        end=html.index("</script><!-- RL_NOTEBOOK_END -->",start)
        a.embed_in.write_text(html[:start]+raw.replace("<","\\u003c")+html[end:],encoding="utf-8")
    if a.worker_module:
        a.worker_module.write_text("// Generated by scripts/build_training_notebook.py.\nexport const trainingNotebook = "+json.dumps(raw,ensure_ascii=True)+";\n",encoding="utf-8")
if __name__=="__main__":
    main()
