# Recordline

Recordline helps you find candidate datasets, turn messy records into reviewed
training examples, and keep training and evaluation data separate. File
preparation runs on your device. The public preview is for fictional data.

**Baseline: v124.** The classifier and native training setup are experiments,
not a shipped generative fine-tuning service or a promise of anonymity.

## Run locally

Requires Node.js (v22 or newer recommended). No npm install is needed.

```sh
node local.mjs
```

Open the URL printed in your terminal. Start at **Tools** and pick
**Dataset Prep**, **Find datasets**, or **Project Sources**. See **What's new**
for the release history. Finder only fetches public dataset metadata on
request. Source permissions still need review.

## Project map

| Path | Purpose |
| --- | --- |
| `src/` | Worker routes and site components |
| `public/` | Browser tools and styles |
| `runner/` | Local preflight, dataset export and experimental runner |
| `qa/` | Scripted browser checks with fictional fixtures |
| `scripts/` | Offline packaging and Worker release helpers |
| `docs/engineering-history.md` | Historical engineering notes |

## Inspect larger batches

In Dataset Prep, open **Browse records** to search prepared questions and source
names or filter by review status. Add a category in Organize to group records
locally, or assign one category to selected records on the current page. Categories travel only with your project backup, not training data. In Project Sources, open **Inspect answer
labels** and enter exact category labels to compare training and evaluation
counts. Both views are read-only and do not change export rules. The guided
classifier has a separate training-label view with progress and category filters.

## Test before changing a release

From the repository root, keep `node local.mjs` running. For browser tests,
install Python Playwright, point `CHROMIUM` to an installed Chromium binary,
and set `RECORDLINE_QA_URL` to the URL printed by the server.
Run `python qa/personas.py` and `python -m unittest discover -s runner`.
For the mail regressions, set `URL` to that same server URL and run
`python qa/qa_mail.py`.

To build the offline kit: `python scripts/build_offline.py Recordline-Offline.zip`.
It can be tested with `python qa/offline.py Recordline-Offline.zip`. The standalone download is generated from the same Dataset Prep source; run `python qa/standalone.py` against the local server.

Keep credentials, personal records, unrelated files, model weights, and
customer datasets out of the repo. Review source permissions before using
external datasets. Creating this repo does not enable automatic deployment.

## First training walkthrough

Open /training/ after a reviewed export. The downloadable notebook bundles fictional training and evaluation inputs; the base model is fetched separately from a pinned, hashed public revision. First reproduce the example before using custom files. Rebuild the notebook with: python scripts/build_training_notebook.py Recordline-First-Training.ipynb --worker-module src/training.mjs.
