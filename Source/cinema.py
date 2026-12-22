"""Offline GPU compositor for the four 15 second wallpaper loops."""

import json
from pathlib import Path
from subprocess import PIPE, Popen, run
import sys

import imageio_ffmpeg
import moderngl as gl
from PIL import Image

source = Path(__file__).parent
ffmpeg = [imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y"]
cuts = ["Luna", "Terra", "Sol", "Astra"]
name = sys.argv[1]
job = sys.argv[2]
client = job == "client"
cabin = client or job in ("cabin", "cabin-look")
parallax = cabin or job in ("parallax", "parallax-look")
horizon = parallax or job in ("horizon", "horizon-look")
film = client or job in ("film", "horizon", "parallax", "cabin")
edition = "Parallax" if parallax else "Horizon" if horizon else "Voyage"
assets = Path(edition) / name
out = Path("Cabin") / name if cabin else assets
if client:
    assets = Path(sys.argv[3]) / name
    out = Path(sys.argv[4]) if len(sys.argv) > 4 else Path("Orbit/media")
    eevee = Path(sys.argv[5]) / name if len(sys.argv) > 5 else None
out.mkdir(exist_ok=True, parents=True)
track = assets / ("03_Motion.mov" if horizon else "12_Rotors.mov")
if job == "archive":
    sequence = Path(sys.argv[3]) / name / "Rotor_%04d.png"
    run(
        ffmpeg
        + [
            "-framerate",
            "8",
            "-i",
            str(sequence),
            "-frames:v",
            "120",
            "-c:v",
            "prores_ks",
            "-profile:v",
            "4",
            "-qscale:v",
            "13",
            "-pix_fmt",
            "yuva444p10le",
            str(track),
        ],
        check=True,
    )
    sys.exit(0)


if horizon:
    shot = {"head": (0.716, 0.497), "frames": 150}
    if parallax:
        shot["head"] = {
            "Luna": (0.732, 0.486),
            "Terra": (0.716, 0.487),
            "Sol": (0.695, 0.484),
            "Astra": (0.74, 0.488),
        }[name]
    rotor_size = (2560, 1440)
else:
    shot = json.loads((out / "shot.json").read_text())
    rotor_size = (1920, 1080)
size = (3840, 2160) if film and not client else (1920, 1080)
if client:
    layout = json.loads((assets / "shot.json").read_text())
    shot["head"] = (layout["crop"] + 0.155, 0.49)
    # Preserve the original stepped plate caches as well as the dense takes.
    actor_step = layout.get("cadence", 3)
    rotor_step = layout.get("cadence", 6)
    shot["frames"] = 450 // rotor_step
    rotor_size = size if rotor_step == 1 else (1536, 864)
ctx = gl.create_standalone_context(require=330)
vertex = """
#version 330
out vec2 uv;
void main(){
    uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position=vec4(uv*2.-1.,0.,1.);
}
"""


def pass_program(file):
    code = (source / file).read_text(encoding="utf-8-sig")
    if client:
        code = code.replace("#version 330", "#version 330\n#define CLIENT")
    if "#include <vessel>" in code:
        code = code.replace("#include <vessel>", (source / "vessel.glsl").read_text())
    program = ctx.program(vertex_shader=vertex, fragment_shader=code)
    return program, ctx.vertex_array(program, [])


plates, draw = pass_program("horizon.frag" if horizon else "choreography.frag")
grade, finish = pass_program("optics.frag")
plates["cut"].value = cuts.index(name)
for key in ("hand", "head", "feet"):
    if key in plates:
        plates[key].value = tuple(shot[key])
if horizon:
    plates["independent"].value = parallax
    plates["cropLeft"].value = 0.6 if parallax and name == "Sol" else 0.625
    plates["beacon"].value = (0.668, 0.482)
    if parallax:
        if client:
            plates["cropLeft"].value = layout["crop"]
        with Image.open(assets / ("beacon.png" if client else "06_Polaris.png")) as guide:
            x0, y0, x1, y1 = guide.getbbox()
            plates["beacon"].value = ((x0 + x1) * 0.5 / guide.width, (y0 + y1) * 0.5 / guide.height)
if client:
    # This is the same centre that drives Polaris in horizon.frag.
    layout["beacon"] = plates["beacon"].value
    (out / (name + ".json")).write_text(json.dumps(layout))
grade["cut"].value = cuts.index(name)
grade["head"].value = tuple(shot["head"])
textures = []


def bind(label, texture, mips=True):
    slot = len(textures)
    textures.append(texture)
    texture.repeat_x = texture.repeat_y = False
    if mips:
        texture.build_mipmaps()
        texture.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
    texture.use(location=slot)
    plates[label].value = slot


voyage_layers = [
    ("nebula", 1),
    ("stars", 2),
    ("horizon", 3),
    ("works", 4),
    ("ark", 5),
    ("bridge", 6),
    ("silhouette", 9),
    ("flight", 10),
    ("silk", 11),
    ("apron", 13),
]
horizon_layers = [("sky", 1), ("works", 2), ("gallery", 4), ("polaris", 6)]
for label, idx in horizon_layers if horizon else voyage_layers:
    if client:
        filename = {1: "sky", 2: "works", 4: "glass", 6: "beacon"}[idx]
        im = Image.open(assets / (filename + ".png")).convert("RGBa")
    elif horizon:
        directory = out if idx == 4 else assets
        im = Image.open(next(directory.glob(f"{idx:02}_*.png"))).convert("RGBa")
    elif name == "Luna" and idx == 6:
        im = Image.new("RGBA", (2, 2))
    else:
        base = Path(name) / "Layers" if idx < 4 else out / "Plates"
        im = Image.open(next(base.glob(f"{idx:02}_*.png"))).convert("RGBa")
    bind(label, ctx.texture(im.size, 4, im.tobytes()))
    im.close()
rotor_slot = len(textures)
rotorTextures = [ctx.texture(rotor_size, 4) for _ in range(2)]
for index, texture in enumerate(rotorTextures):
    bind("rotor" + str(index), texture, False)
if horizon:
    with Image.open(Path("Voyage") / name / "Plates" / "05_Transit.png") as fleet:
        bind("ark", ctx.texture(fleet.size, 4, fleet.convert("RGBa").tobytes()))
    cast_size = (624, 594) if client else (960, 1080)
    performer = ctx.texture(cast_size, 4)
    bind("performer", performer, False)
    if client:
        next_pose = ctx.texture(cast_size, 4)
        bind("nextPose", next_pose, False)
hdr = ctx.texture(size, 4, dtype="f2")
hdr.repeat_x = hdr.repeat_y = False
hdr.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
first = ctx.framebuffer([hdr])
output = ctx.simple_framebuffer(size, components=4)
grade["image"].value = 14


def frames(movie, dimensions, count):
    proc = Popen(
        ffmpeg + ["-i", str(movie), "-pix_fmt", "rgba", "-f", "rawvideo", "-"], stdout=PIPE
    )
    nbytes = dimensions[0] * dimensions[1] * 4
    try:
        for index in range(count):
            image = proc.stdout.read(nbytes)
            if len(image) != nbytes:
                raise ValueError(f"{movie} frame {index} incomplete")
            if index == 0:
                start = image
            yield image
        yield start
    finally:
        proc.stdout.close()
        if proc.poll() is None:
            proc.terminate()
        proc.wait()


def draw_frame(time, mix):
    plates["phase"].value = time
    plates["weight"].value = mix
    grade["phase"].value = time
    first.use()
    draw.render(vertices=3)
    hdr.build_mipmaps()
    hdr.use(location=14)
    output.use()
    finish.render(vertices=3)
    return output.read(components=4, alignment=1)


def publish(data, filename):
    im = Image.frombytes("RGBA", size, data).convert("RGB")
    if film:
        im.save(out / (name + ".png"))
    im.thumbnail((1536, 864), Image.Resampling.LANCZOS)
    im.save(filename, quality=95)


def plate_sequence(prefix, step, dimensions):
    for i in [*range(1, 451, step), 1]:
        with Image.open(assets / f"{prefix}_{i:04}.png") as plate:
            if plate.size != dimensions:
                raise ValueError(f"Wrong dimensions for {plate.filename}: {plate.size}")
            if prefix == "Cast" and eevee:
                # Eevee renders indirect-only cabin geometry as visible.
                # Keep Cycles coverage, including flyaway hair and boot edges.
                with Image.open(eevee / Path(plate.filename).name) as colour:
                    actor = colour.convert("RGBA")
                    actor.putalpha(plate.getchannel("A"))
                    yield actor.tobytes()
            else:
                yield plate.convert("RGBA").tobytes()


if client:
    performance = plate_sequence("Cast", actor_step, cast_size)
    performer.write(next(performance))
    next_pose.write(next(performance))
elif horizon:
    actor_track = assets / "05_Astra.mov" if parallax else out.parent / "Astra_Performance.mov"
    performance = frames(actor_track, cast_size, 450)
    performer.write(next(performance))
stream = (
    plate_sequence("Rotor", rotor_step, rotor_size) if client else frames(track, rotor_size, shot["frames"])
)
previous = next(stream)
rotorTextures[0].write(previous)
rotorTextures[1].write(next(stream))
if film:
    dest = out / (name + ".mp4")
    encode = ffmpeg + [
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgba",
        "-video_size",
        f"{size[0]}x{size[1]}",
        "-framerate",
        "30",
        "-i",
        "-",
        "-vf",
        "scale=out_color_matrix=bt709,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:v",
        "h264_nvenc",
        "-preset",
        "p5",
        "-tune",
        "hq",
        "-rc",
        "vbr",
        "-cq",
        "16",
        "-b:v",
        "12M" if client else "48M",
        "-maxrate",
        "19M" if client else "80M",
        "-bufsize",
        "32M" if client else "128M",
        "-spatial-aq",
        "1",
        "-g",
        "150",
        "-bf",
        "3",
        "-movflags",
        "+faststart",
        str(dest),
    ]
    encoder = Popen(encode, stdin=PIPE)
    offset = 0
    for frame in range(450):
        t = frame / 450
        position = frame / rotor_step if client else t * shot["frames"]
        if int(position) > offset:
            offset += 1
            rotorTextures.reverse()
            rotorTextures[1].write(next(stream))
            for i, texture in enumerate(rotorTextures):
                texture.use(rotor_slot + i)
        if client:
            if frame and frame % actor_step == 0:
                performer, next_pose = next_pose, performer
                next_pose.write(next(performance))
                performer.use(plates["performer"].value)
                next_pose.use(plates["nextPose"].value)
            plates["poseWeight"].value = frame % actor_step / actor_step
        elif horizon and frame:
            performer.write(next(performance))
        data = draw_frame(t, position - offset)
        if frame == 0:
            if client:
                im = Image.frombytes("RGBA", size, data).convert("RGB")
                im.save(out / (name + ".jpg"), quality=93)
            else:
                publish(data, out / "Look.jpg")
        encoder.stdin.write(data)
        if frame % 90 == 0:
            print(name, frame, flush=True)
    encoder.stdin.close()
    if encoder.wait() != 0:
        raise RuntimeError("Video export failed")
else:
    publish(draw_frame(0, 0), Path(sys.argv[3]) / (name + "_look.jpg"))
stream.close()
if horizon:
    performance.close()
