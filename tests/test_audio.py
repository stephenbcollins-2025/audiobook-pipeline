import shutil
import subprocess
from pathlib import Path

import pytest

from audiobook.audio import Track, _concat_line, duration_ms, encode_chapter, ffmetadata, join_part

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")


def test_ffmetadata_offsets_and_escaping():
    meta = ffmetadata("Book; Vol=1", "Me", [("Intro #1", 1000), ("Risk", 2500)])
    assert "album=Book\\; Vol\\=1" in meta
    assert "START=0\nEND=1000\ntitle=Intro \\#1" in meta
    assert "START=1000\nEND=3500\ntitle=Risk" in meta


def test_concat_line_escapes_quotes(tmp_path):
    line = _concat_line(tmp_path / "it's.mp3")
    assert line.startswith("file '") and "it'\\''s.mp3" in line


def _tone(path: Path, seconds: float, freq: int) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
         "-i", f"sine=frequency={freq}:duration={seconds}:sample_rate=24000", str(path)],
        check=True,
    )


@needs_ffmpeg
def test_encode_and_join_writes_chapter_markers(tmp_path):
    tracks = []
    for n, (secs, freq) in enumerate([(1.5, 440), (2.0, 660)], start=1):
        wav, mp3 = tmp_path / f"{n}.wav", tmp_path / f"{n}.mp3"
        _tone(wav, secs, freq)
        encode_chapter(wav, mp3, title=f"Chapter {n}", track=n, album="Test", author="Me")
        tracks.append(Track(mp3, f"Chapter {n}"))

    part = tmp_path / "part.mp3"
    join_part(tracks, part, title="Part 1", album="Test", author="Me")

    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_chapters", "-of", "csv=p=0", str(part)],
        capture_output=True, text=True, check=True,
    ).stdout.strip().splitlines()
    assert len(out) == 2
    assert out[0].endswith("Chapter 1") and out[1].endswith("Chapter 2")
    assert abs(duration_ms(part) - sum(duration_ms(t.path) for t in tracks)) < 150
