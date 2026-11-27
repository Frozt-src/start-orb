"""Make a small, transparent, animated Start orb from a large animated source.

Usage: python -I make_transparent_orb.py <source> <out.png|out.webp> [size] [gain] [strip] [mass=0.99]

<source> is an animated PNG or WebP, or a folder of RGBA PNG frames. The output keeps real
transparency, so it sits on any taskbar (a GIF cannot: it has no partial transparency and has to be
blended onto one bar colour). The output's extension picks the format: .png writes an animated PNG, .webp an animated WebP.

With "strip" as the fifth argument it writes a sprite sheet instead: one ordinary PNG with every frame
side by side in a single row. That is what the Start Orb mod animates (set its "frames" to the frame
count printed here); an animated PNG or WebP shows only its first frame on the Start button.

The orb is cropped to one square, centred on its body and the same for every frame, then scaled to <size> pixels (default 80: twice a 40 px orb, for sharp edges
on scaled displays). Scaling is done on premultiplied colour, which keeps light or dark fringes out of
the soft edges. <gain> multiplies opacity (default 1.0); thin wisps need about 2.5 to read at this size.

mass=<share> sets how tight the crop is: the square holds that share of the orb's opacity (default 0.99,
which keeps every wisp and leaves the body at about 60% of the frame; 0.97 gives about 86%). Wisps that
reach past a tight crop fade out towards the frame's edge, so they are not cut off square.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageSequence

MASS = 0.99          # default share of the orb's opacity the crop must hold
FADE = 0.10          # opacity fades to nothing over this share of the half-frame, at the inscribed circle
MARGIN = 1.04        # crop edge / the diameter that holds MASS
DEFAULT_MS = 40      # frame time when the source does not say


def load(source: Path) -> tuple[list[np.ndarray], int]:
    """Frames as float RGBA arrays (0..1) and the frame time in ms."""
    if source.is_dir():
        images = [Image.open(p) for p in sorted(source.glob("*.png"))]
        duration = DEFAULT_MS
    else:
        animation = Image.open(source)
        duration = int(animation.info.get("duration") or DEFAULT_MS)
        images = [frame.copy() for frame in ImageSequence.Iterator(animation)]
    return [np.asarray(im.convert("RGBA"), dtype=np.float64) / 255 for im in images], duration


def crop_box(frames: list[np.ndarray], mass: float) -> tuple[int, int, int]:
    """Left, top and edge of a square centred on the orb's body that holds `mass` of its opacity.

    Taken from the opacity averaged over all frames, so the crop does not jump between frames. A plain
    bounding box does not work: stray specks reach the edges of the source (the white orb's box came
    out wider than its 900 px frame), which left the orb tiny in the middle of the output.
    """
    mean = np.mean([f[..., 3] for f in frames], axis=0)
    ys, xs = np.mgrid[0:mean.shape[0], 0:mean.shape[1]]
    total = mean.sum()
    cx, cy = (mean * xs).sum() / total, (mean * ys).sum() / total
    distance = np.hypot(xs - cx, ys - cy).ravel()
    order = np.argsort(distance)
    within = np.cumsum(mean.ravel()[order]) / total
    radius = distance[order][np.searchsorted(within, mass)]
    edge = int(round(2 * radius * MARGIN))
    return int(round(cx - edge / 2)), int(round(cy - edge / 2)), edge


def shrink(frame: np.ndarray, box: tuple[int, int, int], size: int, gain: float) -> Image.Image:
    left, top, edge = box
    square = np.zeros((edge, edge, 4))
    h, w = frame.shape[:2]
    x0, y0, x1, y1 = max(left, 0), max(top, 0), min(left + edge, w), min(top + edge, h)
    square[y0 - top:y1 - top, x0 - left:x1 - left] = frame[y0:y1, x0:x1]
    ys, xs = np.mgrid[0:edge, 0:edge]
    from_centre = np.hypot(xs - (edge - 1) / 2, ys - (edge - 1) / 2) / (edge / 2)
    alpha = np.clip(square[..., 3] * gain, 0, 1) * np.clip((1 - from_centre) / FADE, 0, 1)
    premultiplied = np.dstack([square[..., :3] * alpha[..., None], alpha])
    small = np.dstack([
        np.asarray(Image.fromarray(premultiplied[..., c].astype(np.float32), "F").resize((size, size), Image.LANCZOS))
        for c in range(4)
    ])
    a = np.clip(small[..., 3], 0, 1)
    rgb = np.where(a[..., None] > 1e-4, small[..., :3] / np.maximum(a[..., None], 1e-4), 0)
    rgba = np.dstack([np.clip(rgb, 0, 1), a])
    return Image.fromarray((rgba * 255).round().astype(np.uint8), "RGBA")


def main() -> None:
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    extras = sys.argv[3:]
    strip = "strip" in extras
    mass = next((float(a[5:]) for a in extras if a.startswith("mass=")), MASS)
    numbers = [a for a in extras if a != "strip" and not a.startswith("mass=")]
    size = int(numbers[0]) if numbers else 80
    gain = float(numbers[1]) if len(numbers) > 1 else 1.0
    frames, duration = load(source)
    box = crop_box(frames, mass)
    small = [shrink(f, box, size, gain) for f in frames]
    out.parent.mkdir(parents=True, exist_ok=True)
    if strip:
        sheet = Image.new("RGBA", (size * len(small), size))
        for i, frame in enumerate(small):
            sheet.paste(frame, (i * size, 0))
        sheet.save(out, optimize=True)
        print(f"wrote {out}: sprite sheet {sheet.width}x{sheet.height}, {len(small)} frames of {size}x{size} side by "
              f"side, {duration} ms each (Start Orb settings: frames={len(small)}, frameTime={duration}), "
              f"{out.stat().st_size} bytes")
        return
    if out.suffix.lower() == ".webp":
        small[0].save(out, save_all=True, append_images=small[1:], duration=duration, loop=0, lossless=True)
    else:
        # Each frame replaces the one before it (clear, then draw), as the source frames are whole images.
        small[0].save(out, save_all=True, append_images=small[1:], duration=duration, loop=0, disposal=1, blend=0)
    print(f"wrote {out}: {len(small)} frames, {size}x{size}, {duration} ms each, crop {box[2]} px at "
          f"{box[0]},{box[1]}, {out.stat().st_size} bytes")


if __name__ == "__main__":
    main()
