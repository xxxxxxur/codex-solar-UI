"""Archive Cycles camera Z at millimetre precision and pack the HUD cutouts."""

import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile
import zlib

import numpy as np
import OpenEXR
from PIL import Image, ImageFilter


def read_z(path, channel):
    return OpenEXR.File(str(path)).channels()[channel].pixels


def archive_plane(archive, name, distance):
    # Millimetres, optical camera depth. 65535 denotes no surface within range.
    millimetres = np.clip(np.rint(distance * 1000), 0, 65535).astype("<u2")
    stream = io.BytesIO()
    Image.fromarray(millimetres).save(stream, format="PNG", compress_level=3)
    archive.writestr(name + ".png", stream.getvalue())


def pack(name, cache, out):
    layout = json.loads((cache / "shot.json").read_text())
    pane = read_z(cache / "WindowZ.exr", "WindowZ.Depth.Z")
    cabin = read_z(cache / "CabinZ.exr", "CabinZ.Depth.Z")
    left, top = round(layout["crop"] * 1920), 378
    y, x = slice(top, top + 594), slice(left, left + 624)
    # Only the inner pressure pane can emit light. Exclude posts, rails,
    # ceiling and other nearer geometry, even between separate panes.
    open_window = (pane < 65535) & (pane <= cabin)
    if not 0.1 < open_window.mean() < 0.99:
        raise ValueError("Invalid window range pass")
    window = Image.fromarray(open_window.astype("uint8")).filter(
        ImageFilter.MinFilter(3)
    )
    packed = bytearray(np.packbits(window))
    previous = np.zeros((594, 624), dtype=bool)
    with ZipFile(out / (name + ".depth.zip"), "w") as archive:
        archive_plane(archive, "Window", pane)
        archive_plane(archive, "Cabin", cabin)
        archive.writestr(
            "layout.json",
            json.dumps(
                dict(
                    layout,
                    width=1920,
                    height=1080,
                    cropPixels=[left, top, 624, 594],
                    fps=30,
                    units="mm",
                    far=65535,
                ),
                indent=2,
            ),
        )
        for frame in range(1, 451):
            distance = read_z(cache / f"CastZ_{frame:04}.exr", "V")
            archive_plane(archive, f"Cast/{frame:04}", distance)
            front = (distance < pane[y, x]) & (distance < 65535)
            if not front.any():
                raise ValueError(f"Missing foreground at {frame}")
            # A single Z ray can miss a subpixel strand. Where there was
            # no hit, use the antialiased coverage of the cabin-side actor.
            with Image.open(cache / f"Cast_{frame:04}.png") as colour:
                coverage = np.asarray(colour.getchannel("A"))
            front |= (distance >= 65535) & (coverage > 48)
            silhouette = Image.fromarray(front.astype("uint8")).filter(
                ImageFilter.MaxFilter(3)
            )
            mask = np.asarray(silhouette).astype(bool)
            packed.extend(np.packbits(mask ^ previous).tobytes())
            previous = mask
    (out / (name + ".mask")).write_bytes(zlib.compress(packed, level=6))
    print(
        name,
        "pane",
        round(open_window.mean(), 3),
        "actor",
        int(previous.sum()),
        flush=True,
    )


if __name__ == "__main__":
    shot, folder, output = sys.argv[1:]
    pack(shot, Path(folder) / shot, Path(output))
