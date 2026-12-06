"""ffmpeg steps: encode a chapter, and join chapters into a part with chapter markers.

Every ffmpeg call passes its arguments as a list (no shell), so a chapter
title or file name can never be run as a command.
"""

from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

# Loudness target for spoken word. -18 LUFS integrated with a -3 dBTP ceiling
# sits inside common audiobook and podcast specs; change it here if a store
# asks for something else.
LOUDNESS = "loudnorm=I=-18:TP=-3:LRA=11"
BITRATE = "96k"


@dataclass
class Track:
    path: Path
    title: str


def run(args: list[str]) -> str:
    result = subprocess.run(args, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"{args[0]} failed:\n{result.stderr[-2000:]}")
    return result.stdout


def duration_ms(path: Path) -> int:
    out = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ])
    return round(float(out.strip()) * 1000)


def encode_chapter(wav: Path, mp3: Path, *, title: str, track: int, album: str, author: str) -> None:
    """Loudness-normalize a WAV and write a tagged mono MP3."""
    run([
        "ffmpeg", "-y", "-v", "error", "-i", str(wav),
        "-af", LOUDNESS, "-ar", "24000", "-ac", "1",
        "-c:a", "libmp3lame", "-b:a", BITRATE,
        "-metadata", f"title={title}", "-metadata", f"track={track}",
        "-metadata", f"album={album}", "-metadata", f"artist={author}",
        "-metadata", "comment=Narrated with a synthetic voice (Kokoro TTS)",
        "-id3v2_version", "3", str(mp3),
    ])


def _escape_meta(value: str) -> str:
    # ffmetadata treats = ; # \ and newlines as syntax.
    for char in ("\\", "=", ";", "#"):
        value = value.replace(char, "\\" + char)
    return value.replace("\n", " ")


def ffmetadata(album: str, author: str, chapters: list[tuple[str, int]]) -> str:
    """Build an ffmetadata file: one [CHAPTER] block per (title, duration_ms)."""
    lines = [";FFMETADATA1", f"album={_escape_meta(album)}", f"artist={_escape_meta(author)}"]
    start = 0
    for title, length in chapters:
        lines += [
            "[CHAPTER]", "TIMEBASE=1/1000",
            f"START={start}", f"END={start + length}", f"title={_escape_meta(title)}",
        ]
        start += length
    return "\n".join(lines) + "\n"


def _concat_line(path: Path) -> str:
    # The concat list quotes paths in single quotes; escape any inside.
    return "file '" + str(path.resolve()).replace("'", "'\\''") + "'"


def join_part(tracks: list[Track], out: Path, *, title: str, album: str, author: str) -> None:
    """Join chapter MP3s without re-encoding and write chapter markers."""
    chapters = [(t.title, duration_ms(t.path)) for t in tracks]
    with tempfile.TemporaryDirectory() as tmp:
        listing = Path(tmp, "list.txt")
        listing.write_text("\n".join(_concat_line(t.path) for t in tracks) + "\n", encoding="utf-8")
        meta = Path(tmp, "chapters.txt")
        meta.write_text(ffmetadata(album, author, chapters), encoding="utf-8")
        run([
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0", "-i", str(listing),
            "-i", str(meta), "-map", "0:a", "-map_metadata", "1", "-map_chapters", "1",
            "-c", "copy", "-metadata", f"title={title}",
            "-id3v2_version", "3", str(out),
        ])
