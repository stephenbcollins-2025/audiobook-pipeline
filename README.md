# Audiobook Pipeline

[![CI](https://github.com/stephenbcollins-2025/audiobook-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/stephenbcollins-2025/audiobook-pipeline/actions/workflows/ci.yml)

**Turns a Markdown manuscript into a chaptered, loudness-normalized audiobook with a text-to-speech model that runs fully offline, built with supply-chain controls: SHA-256-pinned model files, no shell calls, pip-audit and gitleaks in CI.**

| Control | Why it matters |
|---|---|
| Model and voice files verified against pinned SHA-256 hashes before loading | A swapped or tampered model is refused |
| Offline after a one-time download; no API keys | Nothing to leak; the manuscript never leaves the machine |
| Every ffmpeg call takes an argument list, never a shell string; metadata is escaped | A chapter title can't become a command |
| `pip-audit` and gitleaks on every push; 27 tests | Vulnerable dependencies and committed secrets fail the build |

I built it to produce the audio edition of a 24,000-word book I wrote. [examples/sample.md](examples/sample.md) is a short stand-in manuscript you can build yourself in about two minutes; [samples/](samples/) holds a short excerpt of the real book as text and audio (synthetic voice, all rights reserved).

> Initial version published Dec 2026; development continues in the open.

## How it works

```mermaid
flowchart LR
  MD["Markdown<br/>manuscript"] --> N["narration.py<br/>split chapters, strip Markdown,<br/>skip code and tables"]
  LX["lexicon.json<br/>pronunciations"] --> Z
  N --> Z["normalize.py<br/>$, %, times, ranges,<br/>symbols, acronyms"]
  Z --> R["render.py<br/>Kokoro TTS (local, CPU)<br/>pinned model hashes"]
  R --> E["audio.py<br/>loudnorm, MP3, ID3 tags"]
  E --> P["audio.py<br/>lossless join into parts<br/>+ chapter markers"]
```

| Step | What it does | Why |
|---|---|---|
| Split | One chapter per heading at the level you choose; section numbers are removed from headings | "3.2 Sizing" should be read as "Sizing" |
| Clean | Strips bold, links and images; skips code blocks, tables, HTML and rules | Tables and code do not work as audio |
| Rewrite | `$2.50` → "2 dollars and 50 cents", `10:30 AM ET` → "10 30 A M Eastern", `10–11` → "10 to 11", `→` → a pause, plus a lexicon for acronyms (`MNQ` → "M N Q") | Speech models read symbols literally |
| Preview | `audiobook preview` prints exactly what will be spoken | Fix pronunciation in text before spending render time |
| Render | Kokoro speaks each heading and paragraph with set pauses, one WAV per chapter | Runs offline: no API keys, the manuscript never leaves the machine |
| Encode | ffmpeg loudness normalization (target -18 LUFS, -3 dBTP), mono 96 kbps MP3, ID3 tags including a synthetic-voice note | Even volume across chapters; honest labeling |
| Assemble | Joins chapter MP3s into parts without re-encoding and writes ID3 chapter markers | Fewer files, no quality loss, chapter skipping still works |

## Quick start

Needs Python 3.10+ and ffmpeg.

```bash
git clone https://github.com/stephenbcollins-2025/audiobook-pipeline.git
cd audiobook-pipeline
pip install -e ".[dev]"
pytest -q                                  # 27 tests, no model needed

bash scripts/fetch_models.sh               # ~120 MB, SHA-256 verified
audiobook preview examples/sample.md --lexicon examples/lexicon.json
audiobook build examples/sample.md --lexicon examples/lexicon.json \
  --title "Pipeline Sample" --author "Your Name"
audiobook assemble out --parts examples/parts.json \
  --title "Pipeline Sample" --author "Your Name"
```

`build` skips chapters that already have an MP3, so an interrupted run picks up where it stopped. Use `--only 4 7` to re-render specific chapters after a fix, or `--force` to redo everything.

## Security and supply chain

- **Pinned model files.** The model and voice files are checked against SHA-256 hashes in [render.py](src/audiobook/render.py) before they load, and the download script verifies them too. A swapped or corrupted file is refused.
- **Offline by design.** After the one-time download nothing touches the network, so there are no API keys to leak and no third party sees the manuscript.
- **No shell.** Every ffmpeg call passes a list of arguments, so a chapter title or file name cannot run as a command. Values written into ffmpeg's metadata and concat files are escaped, and tests cover the escaping.
- **CI on every push:** lint, unit tests (including a real ffmpeg encode-and-join check), `pip-audit` for vulnerable dependencies, and gitleaks for secrets.

More in [SECURITY.md](SECURITY.md).

## Results from my own build

I built the rulebook's audio edition with an earlier version of this pipeline: 30 chapter files (3 h 48 min), joined into 8 part files with chapter markers. The sample here renders three chapters in about two minutes on a laptop CPU and measures about -19.5 LUFS integrated after single-pass normalization.

## Design decisions and limits

See [docs/DECISIONS.md](docs/DECISIONS.md): why a local model, why MP3 with ID3 chapters rather than M4B, the loudness target, how synthetic narration is disclosed, and the known gaps.

## Repository map

```
src/audiobook/narration.py   Markdown → chapters of spoken items
src/audiobook/normalize.py   written text → speakable text, lexicon support
src/audiobook/render.py      Kokoro TTS, model hash pinning, pauses
src/audiobook/audio.py       ffmpeg encode, chapter metadata, lossless join
src/audiobook/cli.py         preview / build / assemble
scripts/fetch_models.sh      pinned, verified model download
examples/                    sample manuscript, lexicon, part layout
tests/                       27 unit tests
```

## License

Code: MIT. The text and audio in `samples/` are not covered by the MIT license: they are © 2026 Stephen Collins, all rights reserved (see [samples/README.md](samples/README.md)). The Kokoro model weights are Apache 2.0, published by their authors.

---

**Stephen Collins**: security educator and customer success professional (CompTIA Security+, A+, Google Cybersecurity). Nashville, TN.
[LinkedIn](https://linkedin.com/in/stephen-b-collins) · [GitHub](https://github.com/stephenbcollins-2025)
