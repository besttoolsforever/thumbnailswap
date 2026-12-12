"""Local cover normalization for Thumbnail Swap."""

from __future__ import annotations

import os
import tempfile

COVER_EXTENSIONS = {".jpg", ".jpeg", ".png"}


# Cover normalization. Re-encodes any local .jpg/.png into an
# ffmpeg-safe baseline still via the bundled toolchain, fully offline.
def normalize_cover(image, dest_dir=None):
    from .core import _tool, run_hidden

    if not os.path.isfile(image):
        raise FileNotFoundError(image)
    if os.path.splitext(image)[1].lower() not in COVER_EXTENSIONS:
        raise ValueError("cover must be .jpg or .png")
    out_dir = dest_dir or tempfile.gettempdir()
    os.makedirs(out_dir, exist_ok=True)
    fd, dest = tempfile.mkstemp(prefix="thumbswap_cover_", suffix=".jpg", dir=out_dir)
    os.close(fd)
    try:
        run_hidden(
            [_tool("ffmpeg"), "-y", "-v", "error", "-i", image,
             "-frames:v", "1", "-q:v", "2",
             "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2:flags=lanczos,format=yuvj420p",
             dest],
            check=True)
    except Exception as exc:
        if os.path.exists(dest):
            try:
                os.remove(dest)
            except OSError:
                pass
        raise ValueError("cover image could not be processed: %s" % image) from exc
    if not os.path.isfile(dest) or os.path.getsize(dest) == 0:
        if os.path.exists(dest):
            try:
                os.remove(dest)
            except OSError:
                pass
        raise ValueError("cover image could not be processed: %s" % image)
    return dest
