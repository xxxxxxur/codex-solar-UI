"""Composite the rendered transparent planes and generate optical effects."""

from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import sys
import numpy as np
import cv2

W, H = 3840, 2160
names = ("Luna", "Terra", "Sol", "Astra")


def plane(folder, index):
    return Image.open(next(folder.glob(f"{index:02}_*.png"))).convert("RGBA")


def blur(a, radius):
    factor = max(1, round(radius / 4))
    small = cv2.resize(a, (W // factor, H // factor), interpolation=cv2.INTER_AREA)
    result = cv2.GaussianBlur(small, (0, 0), radius / factor)
    return cv2.resize(result, (W, H), interpolation=cv2.INTER_LINEAR)


def add_flare(image, x, y, radius, tint, sharp=0):
    px, py = round(x * W), round(y * H)
    left, top = max(0, px - radius * 3), max(0, py - radius * 3)
    right, bottom = min(W, px + radius * 3), min(H, py + radius * 3)
    dy, dx = np.ogrid[top - py : bottom - py, left - px : right - px]
    dist = np.hypot(dx, dy).astype("f")
    gain = np.exp(-dist * 2.8 / radius)
    if sharp:
        gain += np.exp(-abs(dy) * 0.58 - abs(dx) * 2.9 / radius) * sharp
        gain += np.exp(-abs(dx + dy * 0.14) * 0.34 - abs(dy) * 7 / radius) * sharp * 0.63
    image[top:bottom, left:right] += gain[:, :, None] * np.array(tint, dtype="f")


def composite(name):
    folder = Path(name) / "Layers"
    base = plane(folder, 1)
    for i in range(2, 9):
        base.alpha_composite(plane(folder, i))
    rgb = np.asarray(base.convert("RGB"), dtype="f")
    luma = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    bright = np.clip((luma - 149) / 99, 0, 1) ** 2
    highlights = rgb * bright[:, :, None]
    bloom = np.zeros_like(rgb)
    for radius, factor in [(5, 0.24), (16, 0.34), (43, 0.32), (114, 0.37)]:
        bloom += blur(highlights, radius) * factor
    if name == "Sol":
        bloom *= 0.77
    # Grazing light contains the ambient scattering from the bright limb.
    if name != "Astra":
        alpha = np.asarray(plane(folder, 3).getchannel("A"), dtype="f") / 255
        rim = blur(alpha, 75) * (1 - blur(alpha, 41))
        for c, energy in enumerate(
            (212, 96, 27) if name == "Sol" else (94, 157, 225) if name == "Terra" else (58, 88, 145)
        ):
            bloom[:, :, c] += rim * energy
    else:
        add_flare(bloom, 0.453, 0.354, 334, [97, 98, 160], 1.5)
    # Diffraction spikes originate at actual bright points on the structure.
    hull = np.asarray(plane(folder, 4))
    peaks = cv2.cvtColor(hull, cv2.COLOR_RGBA2GRAY).astype("f") * (hull[:, :, 3] / 255)
    peaks *= 1 - np.asarray(plane(folder, 6).getchannel("A")) / 255
    peaks[:130] = 0
    peaks[1350:] = 0
    peaks[:, 2300:] = 0
    for i in range(9):
        y, x = np.unravel_index(np.argmax(peaks), peaks.shape)
        if peaks[y, x] < 151:
            break
        add_flare(
            bloom,
            x / W,
            y / H,
            132 if i < 3 else 74,
            [110, 85, 61] if i % 2 else [67, 83, 114],
            1.24,
        )
        peaks[max(0, y - 193) : y + 193, max(0, x - 213) : x + 213] = 0
    add_flare(bloom, 0.68, 0.484, 233, [49, 35, 26] if name != "Astra" else [40, 31, 52])
    add_flare(bloom, 0.756, 0.656, 244, [26, 16, 38])
    add_flare(bloom, 0.692, 0.839, 192, [42, 29, 25], 0.55)
    add_flare(bloom, 0.53, 0.806, 520, [25, 22, 31])
    bloom *= (1 - 0.9 * (luma / 255) ** 1.7)[:, :, None]
    pulse = np.zeros_like(rgb)
    add_flare(pulse, 0.63218, 0.49008, 215, [92, 57, 38], 1.75)
    add_flare(pulse, 0.63218, 0.49008, 61, [144, 125, 91], 0.57)
    y, x = np.ogrid[-1 : 1 : H * 1j, -1 : 1 : W * 1j]
    shade = np.clip((x * x * 0.66 + y * y * 0.46) ** 1.85 * 0.37, 0, 0.54)
    vignette = Image.new("RGBA", (W, H), (3, 5, 16, 0))
    vignette.putalpha(Image.fromarray((shade * 255).astype("uint8")))
    vignette.save(folder / "14_Vignette.png")
    for label, pixels in [("12_Halo", bloom), ("13_Pulse", pulse)]:
        Image.fromarray(np.clip(pixels, 0, 255).astype("uint8")).save(folder / (label + ".png"))
    screen = np.clip(rgb + bloom + pulse, 0, 255).astype("uint8")
    final = Image.fromarray(screen).convert("RGBA")
    final.alpha_composite(vignette)
    final = final.convert("RGB")
    final.save(Path(name) / (name + ".png"))
    final.resize((1536, 864), Image.Resampling.LANCZOS).save(Path(name) / "Look.jpg", quality=94)


def cover():
    board = Image.new("RGB", (2560, 1440))
    for i, name in enumerate(names):
        thumb = Image.open(Path(name) / "Look.jpg").resize((1280, 720), Image.Resampling.LANCZOS)
        board.paste(thumb, ((i % 2) * 1280, i // 2 * 720))
    board.save("Four_Orbits.jpg", quality=94)


if __name__ == "__main__":
    for name in sys.argv[1:]:
        if name == "cover":
            cover()
        else:
            composite(name)
