"""Pack Cycles RGBA frames into editable Horizon or Parallax tracks."""

from pathlib import Path
from subprocess import Popen, PIPE
import sys
import imageio_ffmpeg

cache = Path(sys.argv[1])
parallax = sys.argv[2:3] == ["Parallax"]
project = Path("Parallax" if parallax else "Horizon")
for shot in sys.argv[3:] if parallax else sys.argv[2:]:
    if parallax and shot != "Meridian":
        files = sorted((cache / shot).glob("Cast_*.png"))
        destination = project / shot / "05_Astra.mov"
        fps, quality, prefix = 30, 7, "Cast"
    elif shot == "Cast":
        files = sorted(cache.glob("Cast_*.png"))
        destination = project / "Astra_Performance.mov"
        fps, quality = 30, 7
        prefix = "Cast"
    else:
        if parallax:
            shot = "Terra"
        files = sorted((cache / shot).glob("Motion_*.png"))
        destination = project / shot / "03_Motion.mov"
        fps, quality = 10, 11
        prefix = "Motion"
    expected = [f"{prefix}_{i:04}.png" for i in range(1, 451, 30 // fps)]
    if [p.name for p in files] != expected:
        raise ValueError(f"Incomplete Cycles sequence: {shot}")
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-v",
        "error",
        "-y",
        "-framerate",
        str(fps),
        "-f",
        "image2pipe",
        "-vcodec",
        "png",
        "-i",
        "-",
        "-c:v",
        "prores_ks",
        "-profile:v",
        "4",
        "-qscale:v",
        str(quality),
        "-pix_fmt",
        "yuva444p10le",
        str(destination),
    ]
    with Popen(command, stdin=PIPE) as encoder:
        for frame in files:
            encoder.stdin.write(frame.read_bytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError(f"Could not encode {destination}")
    print(destination, flush=True)
