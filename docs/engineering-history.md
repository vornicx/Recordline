# Recordline working preview
This private English build includes the v15 audit-note privacy fix and v16 handoff. Run `node local.mjs` to open the full site locally. The Cloudflare Worker config is included for later deployment; it has not been applied.
1. Open Tools → Project sources. Add reviewed JSONL in two different groups with at least two messages for training and two for evaluation. Use fictional data only in the preview.
2. Download the data project. In Create a model, open the project. Original responses stay in the source file because the classifier learns the category of each user message.
3. Label training and evaluation separately, then download the training setup. Evaluation examples do not train the model. This preview does not start LLM training; a separate local runner is needed.
Browser checks: Chromium at 412 and 1440 px, source export to guided import to training job, distinct splits and no external network. Duplicate questions, mismatched source metadata and an identifiable contact blocked. This is not a guarantee of anonymity or model quality.

## Verify a downloaded training setup
After downloading a setup in the guided project, use standard Python 3.11+:
`python runner/run_project.py <training-setup.json> --preflight`
On Windows, if your Python command is `py`, use that instead. The check needs no model weights, GPU, PyTorch, or internet. Add `--summary-json` for counts and separate dataset hashes without sample text. The check does not train a model, establish anonymity, or show real-world accuracy. Native training remains a separate experiment and needs local model/runtime setup.

### v18: persona-driven regression
- First-time visitor (412px mobile emulation): downloads the adapted test
  classifier and follows the Local Lab link in a new tab; reopening the file
  offline gives the same prediction. The guided project stays open.
- Researcher: a duplicate between training and evaluation is blocked; a
  separate labeled held-out batch passes the native preflight, without training.
- Company: export is blocked until review; an excluded fictional contact case
  does not appear in the training file, and the audit note masks the email.

Run `PORT=4389 node local.mjs`, then, in another shell with Python Playwright
and Chromium installed, run `CHROMIUM=/path/to/chromium python qa/personas.py`.
These are scripted checks with fictional data, not user interviews or real-world
performance measurements.

### v19: validate evaluation before exporting a local job
The guided project blocks contact-shaped details in evaluation source names
or messages, including fullwidth numbers and common invisible separators.
The training setup rechecks both splits at download time, including imported
source names. This is a conservative input check, not anonymization. Use a
short, non-identifying batch label if a source name contains a long number.

The researcher profile test reproduces acceptance of an email in a source
label on v18. On v19 it verifies that the unsafe batch never enters the
evaluation, a separate clean batch can still export, and the native runner
accepts it in preflight without training.

### v20: resume a guided draft where work remains
Opening a saved draft with an unfinished evaluation now opens that panel and
focuses the first unlabeled example once training labels are complete.
Unlabeled training examples still take precedence. The draft stays a local
file; there is no autosave, account, or upload. An open project cannot be
silently replaced by another draft. Retest included in qa/personas.py.

### v21: run the built-in source sample through the guided project
The sample in Project Sources previously exported one example per split,
which the guided project could not open. It now includes two distinct Spanish
training messages and two separate evaluation messages. The link opens the
import panel in a new tab, leaving the source list open. The QA downloads the
sample, confirms permission, labels both groups and checks the resulting
training setup with the local runner without loading model weights.

### v22: detect source overlap before handing data to the guided project
Project Sources now compares group names and question text using the same
case, Unicode and punctuation normalization as the guided workflow when
checking train/eval separation. Punctuation-only variants in a single split
are flagged instead of being silently merged or removed. This catches text
variants, not paraphrases. The company profile covers a group-name variant,
a repeated question in a different batch, and recovery by replacing it with
a clean source.

### v23: export the validated local training and evaluation splits
From the extracted package, after downloading a training setup from the
guided project, run:

    python runner/run_project.py /path/to/recordline-local-training.json --export-dataset recordline-splits.zip

This validates the project and saves `train.jsonl`, `evaluation.jsonl`, and
a manifest with counts and SHA-256 checksums. The files are for the guided
Spanish support categorization task: answers are category codes, not the
original replies. Keep the resulting ZIP private because its datasets contain
the prepared messages. The manifest contains no messages. An existing ZIP
will not be overwritten. No model weights, training or upload are involved.

### v24: browser-only toolkit for desktop trials
Extract the companion `Recordline-Offline-v24.zip` and double-click
`START.html` in a current desktop browser. There is no need to run Node or
Python to try the browser tools. The toolkit includes the guided classifier,
Dataset Prep, Project Sources, Model Planner, and Local Lab. The separate
native runner is still required for the classifier's portable training
export and local LLM experiment. Physical mobile file handling is not
verified. Keep all extracted HTML files together.
Build the toolkit using `python scripts/build_offline.py Recordline-Offline-v24.zip`.

### v25: preserve the distinction between synthetic and real evaluation
Evaluation sources declared synthetic in Project Sources are identified in
the guided result, saved draft, native job, and exported dataset manifest.
For pasted evaluation messages you can indicate whether any are fictional.
A user-supplied source is not independently verified. An evaluation with
synthetic examples is not evidence of performance on real customer data.

### v26: inspect individual evaluation results
The guided test shows the expected category and the baseline and adapted
decisions for every held-out example. It reports newly correct cases and
regressions separately, so a net score cannot hide a regression. The
comparison scores category only. This detail stays in the current tab.

### v27: explain skipped import rows before labeling
The guided local upload now rejects source labels with apparent contact
details and skips contact-shaped questions before they enter the project.
The import summary counts duplicates or reserved questions, invalid rows,
contact-shaped questions, and limits separately without repeating their
content. This is a conservative filter, not an anonymization guarantee.

### v28: save during a Dataset Prep review
Use Save project in the workspace toolbar without leaving your current step.
Saved files contain original text and committed decisions, not unfinished
edits or comments. The review test pauses after excluding one example,
reopens the backup offline, verifies the remaining decision still blocks
export, and checks that the original exclusion note survives in the audit.

### v29: editing no longer clears unresolved contact-style numbers
Saving an edit reruns the same masking rules. If the edited text still
contains an ambiguous number or unreadable characters, the edit stays open
and the user must fix or exclude it. Restoring an older project with this
kind of unresolved edit reopens that review rather than silently accepting
it. This does not detect every form of personal information.
