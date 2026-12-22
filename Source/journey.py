"""Join four 450-frame clips, returning to the lunar port at the end."""

from pathlib import Path
import subprocess
import imageio_ffmpeg

import sys

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("Voyage")
command = [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-filter_complex_threads", "6"]
names = ("Luna", "Terra", "Sol", "Astra", "Luna")
chain = []


def append_clip(name):
    command.extend(["-threads", "3", "-i", str(out / name / (name + ".mp4"))])


if out.name in ("Horizon", "Parallax", "Cabin"):
    # A wipe keeps the two silhouettes separate across different camera angles.
    transition = "fade" if out.name == "Horizon" else "smoothleft"
    # The same performance drives every cut. Crossfade the last 30 frames
    # with the identical 30 poses of the next shot, so the hair never doubles.
    for i in range(4):
        append_clip(names[i])
        command.extend(["-ss", "14"])
        append_clip(names[i + 1])
        chain.append(
            f"[{2 * i}:v][{2 * i + 1}:v]xfade=transition={transition}:duration=1:offset=14[scene{i}]"
        )
    chain.append("[scene0][scene1][scene2][scene3]concat=n=4:v=1:a=0[cut4]")
else:
    for i, name in enumerate(names):
        if i == 0:
            command.extend(["-ss", "1"])
        if i == 4:
            command.extend(["-t", "1"])
        append_clip(name)
    previous = "0:v"
    for i in range(1, 5):
        chain.append(
            f"[{previous}][{i}:v]xfade=transition=fade:duration=1:offset={14 * i - 1}[cut{i}]"
        )
        previous = f"cut{i}"

command.extend(
    [
        "-filter_complex",
        ";".join(chain),
        "-map",
        "[cut4]",
        "-c:v",
        "h264_nvenc",
        "-preset",
        "p5",
        "-pix_fmt",
        "yuv420p",
        "-cq",
        "17",
        "-b:v",
        "46M",
        "-maxrate",
        "78M",
        "-bufsize",
        "128M",
        "-g",
        "150",
        "-movflags",
        "+faststart",
        "-color_primaries",
        "bt709",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        str(out / (out.name + ".mp4")),
    ]
)
subprocess.run(command, check=True)
