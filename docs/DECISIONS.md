# Design decisions

## A local model instead of a cloud voice API

Cloud voices sound good, but they need an API key, charge per character, and send the whole manuscript to a third party. Kokoro (82M parameters, Apache 2.0 weights) runs on a laptop CPU. I use the int8 build (about 90 MB), which takes a little under two minutes of compute per minute of audio on a single CPU core. The trade-off is less control over emotion and emphasis.

## Rewrite text before the model sees it

A model reads `$2.50` and `10:30 ET` badly. Fixing that in text is cheaper than re-rendering audio, and `audiobook preview` shows the exact words before any render time is spent. Book-specific terms go in a lexicon file instead of code, so the same pipeline works for other manuscripts.

## MP3 with ID3 chapter markers, not M4B

MP3 plays everywhere, including the upload tools of podcast hosts and distributors. ffmpeg writes ID3v2 `CHAP` frames when it joins the chapter files, so players that support chapters can jump between them. Joining uses stream copy, so parts are byte-for-byte the same audio as the chapter files. Switching to M4B (AAC) would mean one re-encode and an extra `-f mp4` step in `audio.py`.

## Loudness target

-18 LUFS integrated with a -3 dBTP ceiling. That sits inside common spoken-word guidance and leaves headroom for MP3 encoding. ffmpeg's `loudnorm` runs as a single pass, which lands within about 1.5 LU of the target (the sample measures -19.5 LUFS). A two-pass run (measure, then apply) would be tighter.

## Disclosing synthetic narration

Every MP3 carries a comment tag saying the voice is synthetic, and any listing should say so too. Store rules differ and change often. As of late 2026 ACX (Audible) does not accept audiobooks narrated with self-generated AI voices, while Spotify for Authors accepts digital narration from approved providers with a listener notice. Check each store's current rules before uploading.

## Known gaps

- Headings that start with a bare number, such as "2026 Plan", lose the number, because section numbers are stripped. Write "Plan for 2026" or put the year later.
- Tables are skipped entirely. A table that matters should get a sentence of prose next to it.
- There is no automated pronunciation check. A next step is to transcribe each chapter with a speech-recognition model and diff the transcript against the narration text.
- Rendering is single-process. Chapters are independent, so a process pool would cut wall time on machines with spare cores.
