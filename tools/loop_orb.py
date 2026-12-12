"""Makes a sprite sheet loop without a visible jump.

Usage: python -I tools/loop_orb.py <in-sheet.png> <out-sheet.png> <overlap-frames> [skip=N]

The sheet is one row of square frames (as tools/make_transparent_orb.py writes). The animation is
trimmed to frames start..end and the last <overlap> frames are cross-faded into the first ones, so
the final frame flows into the first. start and end are picked where the frames being blended look
most alike (the longest loop within 25% of the closest match), so the blend shows little doubling. skip=N never starts before frame N
(Blue Particles starts from rest and needs its slow first second dropped). Blending is done on
premultiplied colour, so soft edges do not darken. Prints the new frame count and the seam before and
after, as a multiple of an ordinary frame-to-frame change (about 1 means no visible jump).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def load(path):
    sheet = np.asarray(Image.open(path).convert("RGBA"), dtype=np.float64)
    size = sheet.shape[0]
    count = sheet.shape[1] // size
    frames = sheet[:, :count * size].reshape(size, count, size, 4).transpose(1, 0, 2, 3).copy()
    frames[..., :3] *= frames[..., 3:4] / 255
    return frames


def seam_ratio(frames):
    steps = np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2, 3))
    return np.abs(frames[-1] - frames[0]).mean() / np.median(steps), steps.max() / np.median(steps)


def loop(frames, overlap, skip):
    count = len(frames)
    window = max(1, count // 5)
    tries = []
    for start in range(skip, min(skip + window, count - 2 * overlap)):
        for end in range(max(start + 3 * overlap, count - window), count + 1):
            cost = np.abs(frames[end - overlap:end] - frames[start:start + overlap]).mean()
            tries.append((cost, start, end))
    # A short loop repeats visibly too: take the longest whose blend is within 25% of the best one.
    least = min(cost for cost, _, _ in tries)
    _, start, end = max((t for t in tries if t[0] <= 1.25 * least), key=lambda t: (t[2] - t[1], -t[0]))
    t = (np.arange(overlap) + 1) / (overlap + 1)
    t = t * t * (3 - 2 * t)
    blend = (1 - t)[:, None, None, None] * frames[end - overlap:end] + \
        t[:, None, None, None] * frames[start:start + overlap]
    return np.concatenate([blend, frames[start + overlap:end - overlap]]), start, end


def save(frames, path):
    out = frames.copy()
    alpha = out[..., 3:4]
    out[..., :3] = np.where(alpha > 0, out[..., :3] * 255 / np.maximum(alpha, 1e-9), 0)
    out = np.clip(np.rint(out), 0, 255).astype(np.uint8)
    count, size = out.shape[0], out.shape[1]
    Image.fromarray(out.transpose(1, 0, 2, 3).reshape(size, count * size, 4), "RGBA").save(path, optimize=True)


def main():
    args = [a for a in sys.argv[1:] if "=" not in a]
    options = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
    if len(args) != 3:
        sys.exit(__doc__)
    frames = load(Path(args[0]))
    looped, start, end = loop(frames, int(args[2]), int(options.get("skip", 0)))
    save(looped, Path(args[1]))
    before, after = seam_ratio(frames), seam_ratio(looped)
    print(f"frames {len(frames)} -> {len(looped)} (kept {start}..{end - 1}, overlap {args[2]}); "
          f"seam {before[0]:.1f} -> {after[0]:.1f}; largest step {before[1]:.1f} -> {after[1]:.1f}")


if __name__ == "__main__":
    main()
