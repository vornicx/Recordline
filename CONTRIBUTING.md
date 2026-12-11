# Contributing to Recordline

Contributions are welcome. Use GitHub issues for reproducible bugs and proposals, and pull requests for focused changes.

## Getting started

1. Fork and clone the repository.
2. Install Node.js 22+ and Python 3.11+.
3. Run `node local.mjs` and open http://127.0.0.1:4371.
4. Use fictional data when developing or sharing examples.

## Before submitting

- Run `python -m unittest discover -s runner`.
- Run `node --check local.mjs` and check changed JavaScript modules with `node --check`.
- Run `python scripts/build_offline.py Recordline-Offline.zip` if changing browser tools.
- Keep changes small, describe the problem and testing, and add regression tests when practical.
- Preserve local-first processing and do not introduce uploads, telemetry or network requests without clearly documenting the change.
- Never submit customer records, credentials, private datasets or model weights. Respect dataset and model licenses.

By contributing, you agree that your contributions are licensed under the repository's MIT License.
