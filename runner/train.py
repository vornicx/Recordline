"""Offline assistant-only LoRA fine-tuning for a local SmolLM2 or Qwen2.5 checkpoint."""
import argparse, hashlib, json, math, os, random, re, shutil, tempfile, time, unicodedata
from pathlib import Path

def read(path):
    examples = []
    text = path.read_text(encoding="utf-8")
    for no, line in enumerate(text.removesuffix("\n").split("\n") if text else [], 1):
        try:
            msgs = json.loads(line)["messages"]
            assert [m["role"] for m in msgs] in (["user", "assistant"], ["system", "user", "assistant"])
            assert all(isinstance(m["content"], str) and m["content"].strip() for m in msgs)
            assert all("<|" not in m["content"] for m in msgs)
            examples.append(msgs)
        except (ValueError, KeyError, TypeError, AssertionError) as e:
            raise ValueError(f"{path.name}:{no}: expected [system (optional), user, assistant]; no reserved tokens") from e
    if not examples:
        raise ValueError(f"{path.name}: empty dataset")
    return examples

def key(msgs):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", msgs[-2]["content"]).casefold()))

def prepare(train, test):
    a, b = read(train), read(test)
    ak, bk = [key(m) for m in a], [key(m) for m in b]
    if (not all(ak+bk) or len(ak) != len(set(ak)) or len(bk) != len(set(bk))
            or set(ak) & set(bk)):
        raise ValueError("Empty or duplicate normalized user messages (within or across splits)")
    return a, b

def expected(s):
    try:
        return json.loads(s)
    except ValueError:
        return s.strip()

def sha(path):
    with path.open("rb") as f: return hashlib.file_digest(f, "sha256").hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, type=Path)
    parser.add_argument("--train", required=True, type=Path)
    parser.add_argument("--test", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--epochs", type=int, default=3, choices=range(1,21), metavar="1..20")
    parser.add_argument("--device", choices=["cpu","cuda"], default="cpu")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--new-tokens", type=int, default=24)
    args = parser.parse_args()
    train, test = prepare(args.train, args.test)
    if args.output.exists() or not (args.base / "model.safetensors").is_file():
        parser.error("output must not exist; base must be a local directory with model.safetensors")
    if min(args.threads,args.new_tokens)<1 or args.new_tokens>128:
        parser.error("threads must be positive and new-tokens between 1 and 128")
    os.environ["HF_HUB_OFFLINE"]="1"
    os.environ["TRANSFORMERS_OFFLINE"]="1"
    import torch
    from torch import nn
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.set_num_threads(args.threads)
    torch.manual_seed(7)
    if args.device == "cuda" and not torch.cuda.is_available():
        parser.error("CUDA requested but unavailable")
    started = time.monotonic()
    tokenizer = AutoTokenizer.from_pretrained(args.base, local_files_only=True, trust_remote_code=False)
    model = AutoModelForCausalLM.from_pretrained(args.base, local_files_only=True, trust_remote_code=False,
        use_safetensors=True, dtype=torch.float32).to(args.device)
    if model.config.model_type not in {"llama", "qwen2"}:
        parser.error("this runner currently supports Llama-format SmolLM2 and Qwen2")
    for p in model.parameters():
        p.requires_grad_(False)
    def prompt(messages):
        return tokenizer.apply_chat_template(messages[:-1], tokenize=True, add_generation_prompt=True)
    def row(messages):
        prefix = prompt(messages)
        full = tokenizer.apply_chat_template(messages, tokenize=True)
        if full[:len(prefix)] != prefix or len(full) <= len(prefix) or len(full) > 512:
            raise ValueError("Chat template mismatch or example exceeds 512 tokens; nothing is silently truncated")
        return (full, [-100] * len(prefix) + full[len(prefix):])
    rows = [row(m) for m in train]
    held = [row(m) for m in test]
    before = len(train)
    def eval_loss():
        model.eval()
        nll = count = 0
        with torch.inference_mode():
            for full, labels in held:
                ids = torch.tensor([full], device=args.device)
                targets = torch.tensor([labels], device=args.device)
                n = sum(x!=-100 for x in labels)
                nll += model(input_ids=ids, labels=targets, use_cache=False).loss.item()*n
                count += n
        return nll/count
    def predict(m):
        ids = torch.tensor([prompt(m)], device=args.device)
        tok = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids), max_new_tokens=args.new_tokens,
                             do_sample=False, pad_token_id=tokenizer.pad_token_id)
        return tokenizer.decode(tok[0,ids.shape[1]:], skip_special_tokens=True).strip()
    def evaluate():
        model.eval()
        outputs = []
        with torch.inference_mode():
            for messages in test:
                out = predict(messages)
                gold = expected(messages[-1]["content"])
                outputs.append(expected(out) == gold)
        return sum(outputs)
    initial_loss = eval_loss()
    initial_exact = evaluate()
    print(f"Base: loss={initial_loss:.4f}, exact={initial_exact}/{len(test)}", flush=True)

    class LoRA(nn.Module):
        def __init__(self, base):
            super().__init__()
            self.base = base
            self.a = nn.Parameter(torch.empty(8, base.in_features, device=base.weight.device))
            self.b = nn.Parameter(torch.zeros(base.out_features, 8, device=base.weight.device))
            nn.init.kaiming_uniform_(self.a, a=math.sqrt(5))
        def forward(self, x):
            return self.base(x) + 2 * torch.nn.functional.linear(torch.nn.functional.linear(x,self.a),self.b)
        @torch.no_grad()
        def merge(self):
            self.base.weight.add_(2 * (self.b @ self.a))
            return self.base
    layers = []
    for block in model.model.layers[-4:]:
        for name in ("q_proj", "v_proj"):
            setattr(block.self_attn, name, LoRA(getattr(block.self_attn,name)))
            layers.append((block.self_attn,name))
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=0.0007)
    rnd = random.Random(7)
    for epoch in range(args.epochs):
        model.train()
        order = list(range(len(rows)))
        rnd.shuffle(order)
        for start in range(0,len(order),4):
            chunk = [rows[i] for i in order[start:start+4]]
            size = max(len(ids) for ids,_ in chunk)
            ids = torch.tensor([ids + [tokenizer.pad_token_id]*(size-len(ids)) for ids,_ in chunk], device=args.device)
            targets = torch.tensor([labels + [-100]*(size-len(labels)) for _,labels in chunk], device=args.device)
            mask = torch.tensor([[1]*len(ids) + [0]*(size-len(ids)) for ids,_ in chunk], device=args.device)
            opt.zero_grad(set_to_none=True)
            loss = model(input_ids=ids, attention_mask=mask, labels=targets, use_cache=False).loss
            if not torch.isfinite(loss):
                raise RuntimeError("Training diverged; no model exported")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params,1.0, error_if_nonfinite=True)
            opt.step()
        print(f"Epoch {epoch+1}/{args.epochs} done",flush=True)
    if not any(torch.count_nonzero(getattr(layer,name).b).item() for layer,name in layers):
        raise RuntimeError("Adapters stayed at zero; no model exported")
    for layer,name in layers:
        setattr(layer,name,getattr(layer,name).merge())
    final_loss, final_exact = eval_loss(), evaluate()
    with torch.inference_mode():
        probe = predict(test[0])
    args.output.parent.mkdir(parents=True,exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".recordline-",dir=args.output.parent))
    try:
        # Save FP32 so the reloaded checkpoint is the same precision as tested.
        model.save_pretrained(staging,safe_serialization=True)
        tokenizer.save_pretrained(staging)
        del model
        fresh_model = AutoModelForCausalLM.from_pretrained(staging, local_files_only=True,trust_remote_code=False,
                            use_safetensors=True,dtype=torch.float32).to(args.device)
        model = fresh_model.eval()
        with torch.inference_mode():
            if predict(test[0]) != probe or evaluate() != final_exact:
                raise RuntimeError("Reloaded model failed parity check")
        report = {"base_safetensors_sha256":sha(args.base / "model.safetensors"),
                  "train_sha256":sha(args.train),"test_sha256":sha(args.test),
                  "export_safetensors_sha256":sha(staging / "model.safetensors"),
                  "train_examples":before,"held_out_examples":len(test),
                  "base_loss":initial_loss,"adapted_loss":final_loss,
                  "base_exact":initial_exact,"adapted_exact":final_exact,
                  "trainable_parameters":sum(p.numel() for p in params),
                  "epochs":args.epochs,"local_device":args.device,"reload_parity":True,
                  "seconds":round(time.monotonic()-started,1)}
        (staging / "report.json").write_text(json.dumps(report,indent=2)+"\n")
        staging.rename(args.output)
    finally:
        if staging.exists(): shutil.rmtree(staging)
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    main()
