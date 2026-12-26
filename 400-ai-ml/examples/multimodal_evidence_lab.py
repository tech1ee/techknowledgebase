"""Media-coordinate and provenance contracts; no vision or speech model calls."""
from bisect import bisect_left
from dataclasses import dataclass
import hashlib
import io
import json
import math
import wave


def finite_box(box):
    if len(box) != 4 or any(type(v) not in (int, float) or not math.isfinite(v) for v in box):
        raise ValueError("box must contain four finite coordinates")
    x0, y0, x1, y1 = box
    if not (x0 < x1 and y0 < y1):
        raise ValueError("box must have positive width and height")
    return box


@dataclass(frozen=True)
class CropResize:
    """Coordinates use an already orientation-normalized original image.

    crop is (left, top, right, bottom), and model_size is (width, height).
    No rotation, padding, or nonlinear warp is represented by this transform.
    """
    original_size: tuple[int, int]
    crop: tuple[float, float, float, float]
    model_size: tuple[int, int]

    def __post_init__(self):
        if any(type(v) is not int or v <= 0 for v in (*self.original_size, *self.model_size)):
            raise ValueError("image sizes must be positive integers")
        x0, y0, x1, y1 = finite_box(self.crop)
        w, h = self.original_size
        if not (0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h):
            raise ValueError("crop outside original image")

    def to_original(self, model_box):
        x0, y0, x1, y1 = finite_box(model_box)
        mw, mh = self.model_size
        if not (0 <= x0 < x1 <= mw and 0 <= y0 < y1 <= mh):
            raise ValueError("model box outside processed image")
        left, top, right, bottom = self.crop
        sx, sy = (right - left) / mw, (bottom - top) / mh
        return left + x0 * sx, top + y0 * sy, left + x1 * sx, top + y1 * sy


def sample_frame_indices(pts_ms, interval_ms):
    """First actual frame at or after each nominal time; no coverage guarantee."""
    if type(interval_ms) is not int or interval_ms <= 0:
        raise ValueError("interval must be a positive integer")
    if not pts_ms or any(type(t) is not int or t < 0 for t in pts_ms):
        raise ValueError("provide nonnegative integer presentation timestamps")
    if any(a >= b for a, b in zip(pts_ms, pts_ms[1:])):
        raise ValueError("timestamps must be strictly increasing")
    selected = []
    for nominal in range(0, pts_ms[-1] + 1, interval_ms):
        index = bisect_left(pts_ms, nominal)
        if index < len(pts_ms) and (not selected or selected[-1] != index):
            selected.append(index)
    return selected


def media_cache_key(media_bytes, *, tenant, transform, model_revision, prompt):
    if not tenant or not model_revision:
        raise ValueError("tenant and model revision are required")
    manifest = {"source_sha256": hashlib.sha256(media_bytes).hexdigest(),
                "tenant": tenant, "transform": transform,
                "model_revision": model_revision, "prompt": prompt}
    canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


def pcm_wav_duration(raw):
    if len(raw) > 5_000_000:
        raise ValueError("fixture exceeds the lab's input limit")
    with wave.open(io.BytesIO(raw), "rb") as stream:
        if stream.getcomptype() != "NONE":
            raise ValueError("this exercise supports uncompressed PCM only")
        frames, rate = stream.getnframes(), stream.getframerate()
        payload = stream.readframes(frames)
        expected = frames * stream.getnchannels() * stream.getsampwidth()
        if len(payload) != expected:
            raise ValueError("truncated PCM payload")
        return frames / rate


def main():
    transform = CropResize((1200, 800), (200, 100, 1000, 700), (400, 300))
    print("Original-pixel box:", transform.to_original((50, 25, 150, 75)))
    pts = [0, 500, 1000]
    selected = sample_frame_indices(pts, 1000)
    print("Sampled times:", [pts[i] for i in selected])
    print("An event visible only in the 500 ms frame was not observed.")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as stream:
        stream.setnchannels(2)
        stream.setsampwidth(2)
        stream.setframerate(16000)
        stream.writeframes(b"\0" * 16000 * 2 * 2)
    print("Stereo PCM duration:", pcm_wav_duration(buf.getvalue()))


if __name__ == "__main__":
    main()
