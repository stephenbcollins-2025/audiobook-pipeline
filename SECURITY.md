# Security

## Reporting a problem

Email StephenBCollins91@gmail.com with "audiobook-pipeline security" in the subject. Please do not open a public issue for a security problem. I aim to reply within a week.

## Threat model in brief

This tool reads a local Markdown file and writes local audio files. The realistic risks are in what it loads and what it runs.

| Risk | Control |
|---|---|
| A tampered or corrupted model file is loaded | SHA-256 hashes pinned in code and checked before load; the download script checks them again |
| A download is intercepted | HTTPS only (`--proto '=https' --tlsv1.2`), plus the hash check |
| A chapter title or file name is run as a command | No shell: ffmpeg gets an argument list; metadata and concat-list values are escaped and tested |
| A vulnerable dependency | Dependencies pinned in `pyproject.toml`; `pip-audit` runs in CI |
| A secret is committed | gitleaks runs in CI on every push; `.env` is ignored |
| The manuscript leaks to a third party | The model runs offline; nothing is uploaded |

## What this repo leaves out on purpose

- The full manuscript and the full audio edition. Only the opening, through the Quick glossary, is published in `samples/`.
- Model files. They are downloaded and verified by `scripts/fetch_models.sh` rather than committed.
