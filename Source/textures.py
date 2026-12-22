"""Procedural radiance maps and regolith. Run with numpy, scipy and Pillow."""

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from pathlib import Path

maps = Path("Source/Maps")
maps.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(1277)


def noise(x, y, scale, octaves=6, persistence=0.59):
    field = np.zeros_like(x)
    freq = scale
    for index in range(octaves):
        grid = rng.normal(size=(321, 321)).astype("f")
        field += persistence**index * map_coordinates(
            grid, [y * freq, x * freq], mode="grid-wrap", order=3
        )
        freq *= 2.07
    return field


def craters():
    w = 4096
    y, x = np.mgrid[:w, :w].astype("f") / w
    height = noise(x, y, 8, 10, 0.72) * 0.027
    for rad, n in [(240, 10), (120, 43), (52, 280), (20, 1300), (8, 6700), (3, 30000)]:
        for _ in range(n):
            i, j = rng.integers(0, w, 2)
            r = rad * rng.uniform(0.55, 1.2)
            size = int(r * 1.65)
            b, a = max(0, i - size), max(0, j - size)
            patch = height[b : i + size + 1, a : j + size + 1]
            dy, dx = np.ogrid[b - i : b - i + patch.shape[0], a - j : a - j + patch.shape[1]]
            d = np.hypot(dy, dx) / r + patch * 0.29
            bowl = -0.65 * np.clip(1 - d * d, 0, 0.72) + 0.26 * np.exp(-(((d - 0.99) / 0.142) ** 2))
            if r > 42:
                bowl += 0.21 * np.exp(-((d / 0.19) ** 2))
            patch += bowl * min(0.68, (r / 160) ** 0.65)
    Image.fromarray(np.clip((height + 0.55) * 65535, 0, 65535).astype(np.uint16)).save(
        maps / "Regolith.png"
    )


def cosmos(key, zenith, haze, band):
    w, h = 3584, 2016
    y, x = np.mgrid[:h, :w].astype("f")
    # The texture extends beyond the camera frustum.
    x = x / w * 1.16 - 0.08
    y = y / h * 1.16 - 0.08
    field = noise(x, y * 0.56, 5, 8, 0.68)
    curl = noise(x, y * 0.56, 3.5, 6, 0.65)
    streak = y + x * 0.91 - 0.875 + 0.043 * curl
    filaments = noise(x + curl * 0.018, streak * 0.54, 13, 7, 0.66)
    gas = np.exp(-abs(streak) * 6.2) * np.clip(0.56 + field * 0.19 + filaments * 0.27, 0, 3) ** 1.95
    gas += 0.042 * np.clip(field + 0.45, 0, 2)
    gas *= 0.4 if key == "Sol" else 1
    rgb = np.zeros((h, w, 3), dtype="f")
    mix = np.clip((y + 0.06 - 0.06 * field) * 1.32, 0, 1) ** 1.6
    for channel in range(3):
        rgb[:, :, channel] = zenith[channel] * (1 - mix) + haze[channel] * mix + gas * band[channel]
    if key == "Astra":
        u, v = x - 0.527, (y - 0.32) * 0.5625
        major = u * 0.94 - v * 0.342
        minor = (v * 0.94 + u * 0.342) * 4.9
        distance = np.hypot(major, minor)
        azimuth = np.arctan2(minor, major)
        arms = np.cos(azimuth * 2 + np.log(distance + 0.012) * 5 + field * 0.37)
        galaxy = np.exp(-distance * 6) * (1.15 + arms * 0.48 + field * 0.17 + filaments * 0.21)
        core = np.exp(-np.hypot(u, v) * 29) + 2 * np.exp(-distance * 34)
        for channel in range(3):
            rgb[:, :, channel] += (
                galaxy * [132, 121, 168][channel] + core * [209, 165, 142][channel]
            )
    flecks = rng.random((h, w), dtype="f")
    rgb += (np.where(flecks > 0.998, (flecks - 0.998) * 26000, 0) * (gas + 0.25))[:, :, None]
    Image.fromarray(np.clip(rgb, 0, 255).astype("uint8")).save(maps / (key + "_Dust.png"))


if __name__ == "__main__":
    cosmos("Terra", [9, 16, 34], [95, 131, 177], [32, 54, 67])
    cosmos("Luna", [5, 9, 22], [41, 66, 101], [33, 51, 76])
    cosmos("Sol", [17, 10, 23], [165, 66, 29], [94, 49, 40])
    cosmos("Astra", [10, 8, 30], [72, 57, 120], [55, 43, 100])
    craters()
