"""Thumbnail Swap headless CLI."""

from __future__ import annotations

import argparse
import sys

from .core import (SUGGESTION_COUNT, export_frame, extract_suggestions,
                     get_duration, grab_frame, remove_thumbnail, set_thumbnail)


def build_parser():
    p = argparse.ArgumentParser(prog="thumbnail-swap",
                                description="Swap a video cover locally.")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("suggest", help="extract cover suggestions from the video")
    s.add_argument("video")
    s.add_argument("--out", default="suggestions")
    s.add_argument("--count", type=int, default=SUGGESTION_COUNT)
    s.add_argument("--page", type=int, default=0)

    t = sub.add_parser("set", help="embed the chosen image as video cover")
    t.add_argument("video")
    t.add_argument("--image", required=True)

    c = sub.add_parser("clear", help="remove any embedded cover from the video")
    c.add_argument("video")

    d = sub.add_parser("duration", help="print video duration in seconds")
    d.add_argument("video")

    f = sub.add_parser("grab", help="capture the exact frame at SECONDS")
    f.add_argument("video")
    f.add_argument("seconds", type=float)
    f.add_argument("--out", default="frame.jpg")

    e = sub.add_parser("export", help="export native-quality frame at SECONDS")
    e.add_argument("video")
    e.add_argument("seconds", type=float)
    e.add_argument("--out", default="frame.png")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.cmd == "suggest":
        for path in extract_suggestions(args.video, args.out, args.count, page=args.page):
            print(path)
    elif args.cmd == "set":
        set_thumbnail(args.video, args.image)
        print("cover updated: " + args.video)
    elif args.cmd == "clear":
        remove_thumbnail(args.video)
        print("cover removed: " + args.video)
    elif args.cmd == "duration":
        print(get_duration(args.video))
    elif args.cmd == "grab":
        print(grab_frame(args.video, args.seconds, args.out))
    elif args.cmd == "export":
        print(export_frame(args.video, args.seconds, args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
