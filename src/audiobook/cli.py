"""Command line: preview the spoken text, build chapter MP3s, join them into parts.

    audiobook preview book.md --chapter 3
    audiobook build book.md --out out/ --title "My Book" --author "Me"
    audiobook assemble out/ --parts parts.json --title "My Book" --author "Me"
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from .audio import Track, encode_chapter, join_part
from .narration import parse
from .normalize import load_lexicon


def _chapters(args):
    text = Path(args.manuscript).read_text(encoding="utf-8")
    return parse(text, split_level=args.split_level, lexicon=load_lexicon(args.lexicon))


def cmd_preview(args) -> int:
    for chapter in _chapters(args):
        if args.chapter and chapter.number != args.chapter:
            continue
        print(f"=== {chapter.slug}")
        for item in chapter.items:
            print(("\n# " if item.kind == "heading" else "") + item.text)
        print()
    return 0


def cmd_build(args) -> int:
    from .render import load_model, render_chapter

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    model = load_model(Path(args.models))
    chapters = _chapters(args)
    index = []
    for chapter in chapters:
        mp3 = out / f"{chapter.slug}.mp3"
        index.append({"number": chapter.number, "title": chapter.title, "file": mp3.name})
        if args.only and chapter.number not in args.only:
            continue
        if mp3.exists() and not args.force:
            print(f"skip {mp3.name} (exists; --force to redo)")
            continue
        print(f"render {chapter.slug}")
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp, "chapter.wav")
            render_chapter(model, chapter, wav, voice=args.voice, speed=args.speed)
            encode_chapter(wav, mp3, title=chapter.title, track=chapter.number,
                           album=args.title, author=args.author)
    (out / "chapters.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    return 0


def cmd_assemble(args) -> int:
    out = Path(args.out)
    index = {c["number"]: c for c in json.loads((out / "chapters.json").read_text(encoding="utf-8"))}
    parts = json.loads(Path(args.parts).read_text(encoding="utf-8"))
    for n, part in enumerate(parts, start=1):
        tracks = [Track(out / index[i]["file"], index[i]["title"]) for i in part["chapters"]]
        target = out / f"part-{n:02d}.mp3"
        join_part(tracks, target, title=part["title"], album=args.title, author=args.author)
        print(f"wrote {target.name} ({len(tracks)} chapter{'s' if len(tracks) != 1 else ''})")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="audiobook", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def manuscript_args(p):
        p.add_argument("manuscript", help="Markdown file")
        p.add_argument("--split-level", type=int, default=1, help="heading level that starts a chapter")
        p.add_argument("--lexicon", help="JSON file of pronunciations, e.g. examples/lexicon.json")

    p = sub.add_parser("preview", help="print exactly what will be spoken")
    manuscript_args(p)
    p.add_argument("--chapter", type=int, help="only this chapter number")
    p.set_defaults(func=cmd_preview)

    p = sub.add_parser("build", help="render one MP3 per chapter")
    manuscript_args(p)
    p.add_argument("--out", default="out")
    p.add_argument("--models", default="models")
    p.add_argument("--voice", default="am_michael")
    p.add_argument("--speed", type=float, default=1.0)
    p.add_argument("--title", required=True)
    p.add_argument("--author", required=True)
    p.add_argument("--only", type=int, nargs="+", help="re-render only these chapter numbers")
    p.add_argument("--force", action="store_true", help="overwrite existing MP3s")
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("assemble", help="join chapter MP3s into parts with chapter markers")
    p.add_argument("out", help="folder written by build")
    p.add_argument("--parts", required=True, help='JSON list: [{"title": "Part 1", "chapters": [1, 2]}]')
    p.add_argument("--title", required=True)
    p.add_argument("--author", required=True)
    p.set_defaults(func=cmd_assemble)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
