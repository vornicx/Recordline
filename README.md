# Recordline

**Version 156**

**[Try Recordline online](https://recordline-preview.enthusiastic-mass.workers.dev/)** — open the browser-based workspace without installing anything.

Recordline turns messy records into reviewed examples for AI training. Open a file,
check the proposed question and answer, and export JSONL from your browser. The
preparation workspace processes files on your device.

- **Prepare:** Import CSV, TSV, JSON, JSONL, TXT, EML or MBOX. Review warnings,
  edit examples and export training data and a decision log.
- **Find and organize:** Discover public dataset references, review source
  terms, and assemble separate training and evaluation sets.
- **Create:** Write examples, or try fictional text and image preparation.

Start with fictional data. Masking does not guarantee anonymity. Finding a
dataset does not grant permission to use it. Recordline does not host model training. The browser prepares your data; the
downloaded notebook runs the training in Colab or local Jupyter.

## Run locally

Requires Node.js 22 or newer. No npm install is needed.

```sh
node local.mjs
```

Open the local address displayed in your terminal, choose **Dataset Prep**,
and select **Try an example**. The optional **Find datasets** tool makes public
requests only when you use its search or sample download controls.

## Train from your export

In **Dataset Prep**, finish reviewing your examples, then open the export step.
Choose a base model (SmolLM2 135M Instruct or Qwen2.5 0.5B Instruct), select the
output type and optionally describe the task under **Specialization instructions**.
Download the Colab notebook. It already contains your prepared examples, the
selected model configuration, and the code to train, evaluate, and export a model.

In Colab, select **File → Upload notebook**, then **Runtime → Run all**. Qwen is
better suited to a GPU runtime. Keep the notebook private: it contains the
prepared data, and opening it in Colab transfers those data to Google. Use local
Jupyter if they must stay on your machine. The notebook requires internet to
install dependencies and fetch the base model on the first run.

The notebook supports 2–256 training examples and 2–24 test examples. You can
still export the full JSONL for larger datasets. A successful run does not
guarantee improvement; review the held-out comparison before using the model.

## Build and test

```sh
python -m unittest discover -s runner
python scripts/build_offline.py Recordline-Offline.zip
```

`src/` contains the site and Worker routes; `public/` contains the browser
tools; `runner/` contains experimental local training and validation utilities.

## License

Recordline source code is available under the [MIT License](LICENSE).
External datasets and model weights are not included; their own terms apply.
Bundled typefaces are licensed separately; see the [Inter](public/art/inter.txt)
and [Bodoni Moda](public/art/bodoni-moda.txt) license files.
