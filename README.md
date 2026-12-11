# Recordline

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
dataset does not grant permission to use it. These tools do not train or host
generative models; the local training guides and runner are experimental.

## Run locally

Requires Node.js 22 or newer. No npm install is needed.

```sh
node local.mjs
```

Open the local address displayed in your terminal, choose **Dataset Prep**,
and select **Try an example**. The optional **Find datasets** tool makes public
requests only when you use its search or sample download controls.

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
