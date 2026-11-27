"""Draws the Obsidian orb as a sprite sheet: a dark glass ball with a violet rim and a moving glint.

Usage: python -I make_obsidian_orb.py <out.png> [size] [frames]

There is no source animation for this orb; every frame is computed. The output is one PNG with all
frames side by side in a single row, which is what the Start Orb mod plays. Defaults: 80 px frames
(twice a 40 px orb), 48 frames, meant for 50 ms per frame (a 2.4 s loop). The loop is seamless: every
moving part goes round exactly once.
"""
import sys

import numpy as np
from PIL import Image

SUPERSAMPLE = 4      # each output pixel is the mean of a 4x4 block, on premultiplied colour
BODY = 0.74          # the ball's radius as a share of the half-frame; the rest is room for the glow


def frame(size: int, turn: float) -> np.ndarray:
    """One frame as premultiplied float RGBA (0..1). `turn` runs 0..1 over the loop."""
    n = size * SUPERSAMPLE
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    nx, ny = x / BODY, y / BODY
    r = np.hypot(nx, ny)
    inside = r < 1
    z = np.sqrt(np.clip(1 - r * r, 0, 1))
    angle = 2 * np.pi * turn

    colour = np.empty((n, n, 3))
    colour[:] = (0.035, 0.030, 0.060)                                   # near-black glass

    # The rim catches light: brighter at grazing angles, brightest on the side facing a light that
    # circles the ball. This is what keeps a black orb visible on a dark taskbar.
    grazing = (1 - z) ** 2.5
    facing = (0.5 + 0.5 * np.cos(np.arctan2(ny, nx) - angle)) ** 2
    colour += (grazing * (0.35 + 0.65 * facing))[..., None] * np.array((0.55, 0.45, 1.00))

    # A fixed soft highlight at the upper left, like a window reflected in glass.
    window = np.exp(-((nx + 0.38) ** 2 / 0.10 + (ny + 0.45) ** 2 / 0.05))
    colour += window[..., None] * np.array((0.75, 0.78, 0.95)) * 0.55

    # A small sharp glint that travels with the circling light.
    light = np.array((np.cos(angle) * 0.6, np.sin(angle) * 0.6, 0.55))
    half = light + (0, 0, 1)
    half /= np.linalg.norm(half)
    glint = np.clip(nx * half[0] + ny * half[1] + z * half[2], 0, 1) ** 90
    colour += glint[..., None] * np.array((0.90, 0.85, 1.00))

    # Faint violet bands inside the glass that drift as the light moves (obsidian's sheen).
    bands = 0.5 + 0.5 * np.sin(7 * (nx * np.cos(angle) + ny * np.sin(angle)) + 3 * z)
    colour += (bands ** 3 * z ** 2)[..., None] * np.array((0.20, 0.10, 0.45)) * 0.5

    # Outside the ball: a violet glow that breathes once per loop and is gone before the frame's edge.
    distance = np.clip(r - 1, 0, None)
    reach = 1 / BODY - 1
    glow = np.exp(-distance / 0.10) * np.clip(1 - distance / reach, 0, 1) * 0.35 * (0.75 + 0.25 * np.sin(angle))

    rgba = np.zeros((n, n, 4))
    rgba[..., :3] = np.where(inside[..., None], np.clip(colour, 0, 1), np.array((0.55, 0.45, 1.00)) * glow[..., None])
    rgba[..., 3] = np.where(inside, 1.0, glow)
    return rgba.reshape(size, SUPERSAMPLE, size, SUPERSAMPLE, 4).mean(axis=(1, 3))


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    size = int(sys.argv[2]) if len(sys.argv) > 2 else 80
    frames = int(sys.argv[3]) if len(sys.argv) > 3 else 48
    sheet = np.concatenate([frame(size, i / frames) for i in range(frames)], axis=1)
    alpha = sheet[..., 3:4]
    straight = np.where(alpha > 0, sheet[..., :3] / np.maximum(alpha, 1e-6), 0)      # PNG stores straight colour
    pixels = np.concatenate([straight, alpha], axis=2)
    Image.fromarray((np.clip(pixels, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(sys.argv[1], optimize=True)
    print(f"{sys.argv[1]}: {frames} frames of {size}x{size}; set frames={frames}, frameTime=50")


if __name__ == "__main__":
    main()
