"""Thumbnail Swap local core engine."""

from __future__ import annotations
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading

from .cover import normalize_cover

SUPPORTED_VIDEO_EXTENSIONS = {".mp4", ".m4v", ".mov", ".mkv"}
SUGGESTION_COUNT = 6

_COVER_MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}


class CancelledError(Exception):
    """Raised when an in-flight remux is cancelled by the caller."""


class CancelToken:
    """Thread-safe cancellation token that terminates an attached child process."""

    def __init__(self):
        self._event = threading.Event()
        self._lock = threading.Lock()
        self._proc = None

    def is_cancelled(self):
        return self._event.is_set()

    def attach(self, proc):
        with self._lock:
            self._proc = proc
            if self._event.is_set() and proc is not None and proc.poll() is None:
                try:
                    proc.kill()
                except Exception:
                    pass

    def cancel(self):
        with self._lock:
            self._event.set()
            if self._proc is not None and self._proc.poll() is None:
                try:
                    self._proc.kill()
                except Exception:
                    pass


# Hidden subprocess. Runs ffmpeg/ffprobe without flashing a console
# window on top of the picker (Windows CREATE_NO_WINDOW).
def run_hidden(cmd, **kwargs):
    if os.name == "nt":
        kwargs.setdefault("creationflags", getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return subprocess.run(cmd, **kwargs)


# Toolchain resolution. Bundled tools dir first, then PATH (dev/unpackaged).
def _tool(name):
    candidates = []
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(sys.executable))
        candidates += [os.path.join(base, "tools", name + ".exe"),
                       os.path.join(os.path.dirname(os.path.abspath(sys.executable)),
                                    "tools", name + ".exe")]
    env_dir = os.environ.get("THUMBNAIL_SWAP_TOOLS")
    if env_dir:
        candidates.append(os.path.join(env_dir, name + ".exe"))
    for cand in candidates:
        if os.path.isfile(cand):
            return cand
    path = shutil.which(name)
    if not path:
        raise RuntimeError(name + " not found (bundle tools/ or PATH)")
    return path


def _is_lock_error(exc):
    if isinstance(exc, PermissionError):
        return True
    winerr = getattr(exc, "winerror", None)
    if winerr in (5, 32, 33):
        return True
    msg = str(exc).lower()
    return any(tok in msg for tok in ("being used by another process", "sharing violation", "permission denied", "access is denied"))


def _can_open_exclusive(video):
    """Best-effort check on Windows to see if another process holds a lock on video."""
    if os.name != "nt" or not os.path.isfile(video):
        return True
    try:
        with open(video, "r+b"):
            return True
    except OSError as exc:
        if _is_lock_error(exc):
            return False
        return True


def _raise_friendly_video_error(video, exc, writing=False):
    if _is_lock_error(exc) or not _can_open_exclusive(video):
        action = "save changes to" if writing else "read"
        raise RuntimeError(
            f"Cannot {action} '{os.path.basename(video)}' because it is currently open in another application.\n\n"
            "Please close any video player or program using this file and try again."
        ) from exc
    if isinstance(exc, subprocess.CalledProcessError):
        err_text = ((getattr(exc, "stderr", None) or "") + "\n" + (getattr(exc, "output", None) or "")).lower()
        if ("could not find tag for codec" in err_text
                or "codec not currently supported in container" in err_text):
            raise RuntimeError(
                "This .mov file uses a studio codec (such as ProRes) that does not support embedded cover art directly. "
                "Convert it to standard MP4 or MKV first."
            ) from exc
        raise RuntimeError(
            f"Could not process '{os.path.basename(video)}'. "
            "Please make sure the file is not open in a video player and is not corrupted."
        ) from exc
    raise exc


# Video probing. Reads duration and stream layout via ffprobe.
def _probe_streams(video):
    try:
        out = run_hidden(
            [_tool("ffprobe"), "-v", "error", "-show_format", "-show_streams",
             "-of", "json", video],
            capture_output=True, text=True, check=True)
    except Exception as exc:
        _raise_friendly_video_error(video, exc, writing=False)
    raw = out.stdout
    if not isinstance(raw, str) or not raw.strip():
        raise RuntimeError("could not read video streams: empty ffprobe output")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("could not read video streams: invalid ffprobe output") from exc
    if not isinstance(data, dict):
        raise RuntimeError("could not read video streams: invalid ffprobe output")
    return data


# Duration detection. Returns video length in seconds, 60.0 fallback.
def get_duration(video):
    try:
        data = _probe_streams(video)
        return float(data["format"]["duration"])
    except Exception:
        return 60.0


# Frame-rate detection. Returns primary video FPS for frame-by-frame stepping, 30.0 fallback.
def get_fps(video):
    try:
        data = _probe_streams(video)
        for s in data.get("streams", []):
            if s.get("codec_type") != "video":
                continue
            if (s.get("disposition") or {}).get("attached_pic", 0):
                continue
            for key in ("avg_frame_rate", "r_frame_rate"):
                raw = str(s.get(key, "")).strip()
                if "/" in raw:
                    num, den = raw.split("/", 1)
                    d = float(den)
                    if d > 0:
                        fps = float(num) / d
                        if 1.0 <= fps <= 240.0:
                            return fps
                elif raw:
                    fps = float(raw)
                    if 1.0 <= fps <= 240.0:
                        return fps
    except Exception:
        pass
    return 30.0


# Van der Corput sequence. Generates low-discrepancy [0, 1) phase offsets per page.
def _van_der_corput(n):
    out = 0.0
    denom = 1.0
    while n > 0:
        denom *= 2.0
        out += (n & 1) / denom
        n >>= 1
    return out


# Suggestion timestamps. Spreads captures across the video timeline for any count/page.
def suggestion_timestamps(duration, count, page=0):
    count = max(int(count), 1)
    page = max(int(page), 0)
    if count == 6:
        base = [0.10, 0.25, 0.40, 0.55, 0.70, 0.85]
        step = 0.15
    elif count == 1:
        base = [0.50]
        step = 0.40
    else:
        step = 0.90 / count
        base = [0.05 + (i + 0.5) * step for i in range(count)]
    if page > 0:
        shift = _van_der_corput(page) * step
        fractions = sorted(0.05 + ((f - 0.05 + shift) % 0.90) for f in base)
    else:
        fractions = base
    return [round(duration * f, 2) for f in fractions]


# Backward-compatible alias.
def _timestamps(duration, count):
    return suggestion_timestamps(duration, count, page=0)


# Frame extraction with timestamps. Captures stills and returns (path, seconds) pairs.
def extract_suggestions_with_timestamps(video, out_dir, count=SUGGESTION_COUNT, page=0):
    if not os.path.isfile(video):
        raise FileNotFoundError(video)
    ext = os.path.splitext(video)[1].lower()
    if ext not in SUPPORTED_VIDEO_EXTENSIONS:
        raise ValueError("unsupported video type: " + ext)
    os.makedirs(out_dir, exist_ok=True)
    duration = get_duration(video)
    items = []
    for i, ts in enumerate(suggestion_timestamps(duration, count, page=page)):
        if int(page) == 0:
            dest = os.path.join(out_dir, "suggest_%02d.jpg" % (i + 1))
        else:
            dest = os.path.join(out_dir, "suggest_p%d_%02d.jpg" % (max(int(page), 0), i + 1))
        try:
            run_hidden(
                [_tool("ffmpeg"), "-y", "-v", "error", "-ss", str(ts),
                 "-i", video, "-frames:v", "1", "-q:v", "4", dest],
                check=True)
        except Exception as exc:
            _raise_friendly_video_error(video, exc, writing=False)
        items.append((dest, ts))
    return items


# Frame extraction. Captures stills from the video itself, fully offline.
def extract_suggestions(video, out_dir, count=SUGGESTION_COUNT, page=0):
    return [p for p, _ts in extract_suggestions_with_timestamps(video, out_dir, count=count, page=page)]


# Hybrid seek arguments. Fast input seek to ~2s before target, then accurate decode seek.
def _seek_args(video, seconds):
    ts = round(max(0.0, float(seconds)), 3)
    if ts > 2.0:
        fast = round(ts - 2.0, 3)
        fine = round(ts - fast, 3)
        return ["-ss", str(fast), "-i", video, "-ss", str(fine)]
    return ["-i", video, "-ss", str(ts)]


# Single-frame grab. Captures the exact frame at the given second.
def grab_frame(video, seconds, dest):
    if not os.path.isfile(video):
        raise FileNotFoundError(video)
    if get_duration(video) <= 0:
        raise RuntimeError("cannot read video duration")
    try:
        run_hidden(
            [_tool("ffmpeg"), "-y", "-v", "error", *_seek_args(video, seconds),
             "-frames:v", "1", "-q:v", "4", dest],
            check=True)
    except Exception as exc:
        _raise_friendly_video_error(video, exc, writing=False)
    return dest


# High-quality frame export. Extracts native-resolution frame for external editing.
def export_frame(video, seconds, dest):
    if not os.path.isfile(video):
        raise FileNotFoundError(video)
    if get_duration(video) <= 0:
        raise RuntimeError("cannot read video duration")
    parent = os.path.dirname(os.path.abspath(dest))
    if parent:
        os.makedirs(parent, exist_ok=True)
    ext = os.path.splitext(dest)[1].lower()
    cmd = [_tool("ffmpeg"), "-y", "-v", "error", *_seek_args(video, seconds),
           "-frames:v", "1"]
    if ext in (".jpg", ".jpeg"):
        cmd += ["-q:v", "1", "-qmin", "1"]
    cmd.append(dest)
    try:
        run_hidden(cmd, check=True)
    except Exception as exc:
        _raise_friendly_video_error(video, exc, writing=False)
    return dest


# Cover MIME detection. Maps the cover file extension to its MIME type.
def _cover_mime(image):
    ext = os.path.splitext(image)[1].lower()
    mime = _COVER_MIME.get(ext)
    if not mime:
        raise ValueError("cover must be .jpg or .png")
    return mime


# Stream selection. Collects primary video/audio/subtitle maps, stripping attached_pic and auxiliary data tracks.
def _collect_kept_streams(video, allow_subtitles=True):
    data = _probe_streams(video)
    streams = data.get("streams", [])
    kept_maps = []
    kept_video = 0
    has_attached = False
    allowed_types = ("video", "audio", "subtitle") if allow_subtitles else ("video", "audio")
    for idx, s in enumerate(streams):
        ctype = s.get("codec_type")
        attached = (s.get("disposition") or {}).get("attached_pic", 0)
        tags = {str(k).upper(): str(v) for k, v in (s.get("tags") or {}).items()}
        is_mkv_cover = (
            ctype in ("video", "attachment")
            and tags.get("FILENAME", "").lower().startswith("cover.")
            and tags.get("MIMETYPE", "").lower().startswith("image/")
        )
        if (ctype == "video" and attached) or is_mkv_cover:
            has_attached = True
            continue
        if ctype in allowed_types:
            kept_maps += ["-map", "0:%d" % idx]
            if ctype == "video":
                kept_video += 1
    if kept_video == 0:
        raise RuntimeError("no primary video stream found")
    return kept_maps, kept_video, has_attached


# Atomic remux. Writes to a temp file beside video with optional progress, then replaces.
def _remux_atomic(cmd, video, ext, on_progress=None, verify_fn=None, cancel_token=None):
    if cancel_token is not None and cancel_token.is_cancelled():
        raise CancelledError("operation cancelled")
    fd, tmp = tempfile.mkstemp(prefix="thumbswap_", suffix=ext,
                                dir=os.path.dirname(os.path.abspath(video)))
    os.close(fd)
    try:
        total_us = max(int(get_duration(video) * 1000000), 1)
        if on_progress is None and cancel_token is None:
            run_hidden(cmd + [tmp], capture_output=True, text=True, check=True)
        else:
            if on_progress is not None:
                on_progress(0.0)
            flags = 0
            if os.name == "nt":
                flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            proc = subprocess.Popen(cmd + [tmp], stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE,
                                    creationflags=flags, text=True)
            if cancel_token is not None:
                cancel_token.attach(proc)
            try:
                for line in proc.stdout:
                    if cancel_token is not None and cancel_token.is_cancelled():
                        raise CancelledError("operation cancelled")
                    line = line.strip()
                    if on_progress is not None and line.startswith("out_time_us="):
                        try:
                            done_us = int(line.split("=", 1)[1])
                        except ValueError:
                            continue
                        on_progress(min(max(done_us / total_us, 0.0), 1.0))
                    elif on_progress is not None and line.startswith("progress=") and line.endswith("end"):
                        on_progress(1.0)
                        break
                err_out = proc.stderr.read() if proc.stderr else ""
                if cancel_token is not None and cancel_token.is_cancelled():
                    raise CancelledError("operation cancelled")
                if proc.wait() != 0:
                    if cancel_token is not None and cancel_token.is_cancelled():
                        raise CancelledError("operation cancelled")
                    raise subprocess.CalledProcessError(proc.returncode, cmd, stderr=err_out)
            finally:
                if cancel_token is not None:
                    cancel_token.attach(None)
                if proc.stdout:
                    proc.stdout.close()
                if proc.stderr:
                    proc.stderr.close()
                if proc.poll() is None:
                    proc.kill()
        if cancel_token is not None and cancel_token.is_cancelled():
            raise CancelledError("operation cancelled")
        if verify_fn is not None:
            verify_fn(tmp)
        try:
            os.replace(tmp, video)
        except Exception as exc:
            _raise_friendly_video_error(video, exc, writing=True)
    except CancelledError:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    except Exception as exc:
        if os.path.exists(tmp):
            os.remove(tmp)
        if isinstance(exc, subprocess.CalledProcessError) or _is_lock_error(exc):
            _raise_friendly_video_error(video, exc, writing=True)
        raise


# Thumbnail removal. Strips any existing attached_pic stream without touching primary streams.
def remove_thumbnail(video, on_progress=None, cancel_token=None):
    if not os.path.isfile(video):
        raise FileNotFoundError(video)
    ext = os.path.splitext(video)[1].lower()
    if ext not in SUPPORTED_VIDEO_EXTENSIONS:
        raise ValueError("unsupported video type: " + ext)
    if cancel_token is not None and cancel_token.is_cancelled():
        raise CancelledError("operation cancelled")
    kept_maps, _kept_video, has_attached = _collect_kept_streams(
        video, allow_subtitles=(ext != ".mov"))
    if not has_attached:
        if on_progress is not None:
            on_progress(1.0)
        return
    cmd = [_tool("ffmpeg"), "-y", "-v", "error",
           "-progress", "pipe:1", "-nostats",
           "-i", video] + kept_maps + ["-c", "copy"]
    if ext == ".mov":
        cmd += ["-f", "mp4"]
    _remux_atomic(cmd, video, ext, on_progress=on_progress, cancel_token=cancel_token)


# Thumbnail embedding. Remuxes the video with the image as attached_pic.
# Progress callback. Receives 0.0-1.0 during the local remux for save UI.
def set_thumbnail(video, image, on_progress=None, cancel_token=None):
    if not os.path.isfile(video):
        raise FileNotFoundError(video)
    if not os.path.isfile(image):
        raise FileNotFoundError(image)
    ext = os.path.splitext(video)[1].lower()
    if ext not in SUPPORTED_VIDEO_EXTENSIONS:
        raise ValueError("unsupported video type: " + ext)
    if cancel_token is not None and cancel_token.is_cancelled():
        raise CancelledError("operation cancelled")
    cover = normalize_cover(image)
    try:
        if cancel_token is not None and cancel_token.is_cancelled():
            raise CancelledError("operation cancelled")
        mime = _cover_mime(cover)
        kept_maps, kept_video, _has_attached = _collect_kept_streams(
            video, allow_subtitles=(ext != ".mov"))
        cmd = [_tool("ffmpeg"), "-y", "-v", "error",
               "-progress", "pipe:1", "-nostats",
               "-i", video, "-i", cover]
        cmd += kept_maps + ["-map", "1", "-c", "copy",
                            "-disposition:v:%d" % kept_video, "attached_pic"]
        if ext == ".mkv":
            cmd += ["-metadata:s:v:%d" % kept_video, "mimetype=" + mime,
                    "-metadata:s:v:%d" % kept_video,
                    "filename=cover" + os.path.splitext(cover)[1].lower()]
        elif ext == ".mov":
            cmd += ["-f", "mp4"]
        def _verify_embedded(out_path):
            _km, _kv, has_attached = _collect_kept_streams(out_path)
            if not has_attached:
                if ext == ".mov":
                    raise RuntimeError(
                        "QuickTime (.mov) containers do not support standard attached_pic cover art in FFmpeg. "
                        "Use .mp4, .m4v, or .mkv to embed a custom thumbnail."
                    )
                raise RuntimeError("cover stream was not written by ffmpeg for " + ext)

        _remux_atomic(cmd, video, ext, on_progress=on_progress,
                      verify_fn=_verify_embedded, cancel_token=cancel_token)
    finally:
        try:
            if os.path.isfile(cover):
                os.remove(cover)
        except OSError:
            pass
