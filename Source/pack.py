"""Create a local, file://-safe texture bundle per orbit, cropped to nonzero pixels."""

from base64 import b64encode
from io import BytesIO
from pathlib import Path
from PIL import Image
import json
import sys


def pack(name):
    data = []
    folder = Path(name) / "Layers"
    for i in [1, 2, 3, 4, 5, 6, 9, 10, 11, 8, 12, 13, 14]:
        im = Image.open(next(folder.glob(f"{i:02}_*.png")))
        x, y, r, b = im.getbbox()
        crop = im.crop((x, y, r, b))
        if i == 1:
            crop = crop.convert("RGB")
        if i in (12, 14):
            crop.thumbnail((1920, 1080), Image.Resampling.LANCZOS)
        buffer = BytesIO()
        crop.save(
            buffer, format="WEBP", quality=95, method=3, lossless=i in (2, 5, 8, 10, 11, 13, 14)
        )
        data.append([x, y, r - x, b - y, b64encode(buffer.getvalue()).decode("ascii")])
    js = "loadOrbit(" + json.dumps(name) + "," + json.dumps(data, separators=(",", ":")) + ");"
    Path("Wallpaper", name + ".js").write_text(js, encoding="ascii")


for key in sys.argv[1:]:
    pack(key)
