#!/usr/bin/env python3
"""Opening title cards for SWFX Kingdom Come: The Cave.

1920x1080 24fps H.264 + silent AAC, plus a still PNG of each card.
Cinzel + steel gradient treatment. Early 1980s Donner credit-card pacing.
"""
from __future__ import annotations

import math
import os
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
OUT = Path(os.environ.get("OUT_DIR", ROOT / "out"))
FONT_PATH = os.environ.get(
    "FONT_PATH",
    str(ROOT / "fonts" / "Cinzel-VariableFont_wght.ttf"),
)

W, H = 1920, 1080
FPS = 24

# Timing in frames. Fades are 19 frames (~0.792s, about 0.8s).
# Inter-card black is 12 frames (0.500s). No extra lead or tail;
# the first and last fades already start and end on black.
# Holds are scaled so the whole sequence lands on exactly 28.000s
# while keeping card 2 shorter than the others, as specified.
FADE = 19
GAP = 12
HOLD_LONG = 93   # 3.875s at full opacity; on-screen 5.458s
HOLD_SHORT = 62  # 2.583s at full opacity; on-screen 4.167s

# 4* (FADE+HOLD_LONG+FADE) + (FADE+HOLD_SHORT+FADE) + 4*GAP
# = 4*131 + 100 + 48 = 672 frames = 28.000s

CARDS = [
    {
        "id": "01",
        "hold": HOLD_LONG,
        "lines": [
            "Ten years ago, the world chose a new kind of hero.",
            "One who killed without mercy.",
        ],
        "style": "steel",
        "size": 50,
        "weight": 600,
        "spacing": 1,
        "line_gap": 38,
    },
    {
        "id": "02",
        "hold": HOLD_SHORT,
        "lines": [
            "Superman walked away.",
        ],
        "style": "steel",
        "size": 50,
        "weight": 600,
        "spacing": 1,
        "line_gap": 38,
    },
    {
        "id": "03",
        "hold": HOLD_LONG,
        "lines": [
            "Now a new generation of heroes is out of control,",
            "and he has returned to set things right.",
        ],
        "style": "steel",
        "size": 50,
        "weight": 600,
        "spacing": 1,
        "line_gap": 38,
    },
    {
        "id": "04",
        "hold": HOLD_LONG,
        "lines": [
            "But first, he must face the one man",
            "who never stopped watching.",
        ],
        "style": "steel",
        "size": 50,
        "weight": 600,
        "spacing": 1,
        "line_gap": 38,
    },
    {
        "id": "05",
        "hold": HOLD_LONG,
        "lines": [
            "This is a fan made tribute,",
            "my own take on a scene from Kingdom Come",
            "by Mark Waid and Alex Ross.",
        ],
        "style": "grey",
        "size": 40,
        "weight": 500,
        "spacing": 1,
        "line_gap": 32,
    },
]


def font(size: int, weight: int = 600) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        try:
            name = {400: "Regular", 700: "Bold", 900: "Black"}.get(weight, "Regular")
            f.set_variation_by_name(name)
        except Exception:
            pass
    return f


def text_mask(txt: str, fnt: ImageFont.FreeTypeFont, spacing: float = 0) -> Image.Image:
    """Render a single line with letter spacing into a tight L mask."""
    if not txt:
        return Image.new("L", (1, 1), 0)
    widths = [fnt.getlength(c) for c in txt]
    asc, desc = fnt.getmetrics()
    total = int(sum(widths) + spacing * (len(txt) - 1)) + 24
    m = Image.new("L", (total, asc + desc + 24), 0)
    d = ImageDraw.Draw(m)
    x = 12
    for i, c in enumerate(txt):
        d.text((x, 10), c, font=fnt, fill=255)
        x += widths[i] + spacing
    bb = m.getbbox()
    return m.crop(bb) if bb else m


def steel_from_mask(mask: Image.Image) -> Image.Image:
    """Chrome / steel fill, from thumb/make_title.py, slightly quieter as in teasers."""
    w, h = mask.size
    a = np.array(mask).astype(float) / 255.0
    y = np.linspace(0, 1, h)[:, None]
    g = np.interp(y, [0, 0.15, 0.48, 0.52, 0.75, 1], [230, 200, 150, 100, 145, 185])
    g = np.repeat(g, w, 1)
    blur = np.array(mask.filter(ImageFilter.GaussianBlur(2.5))).astype(float) / 255.0
    gy = np.zeros_like(blur)
    gx = np.zeros_like(blur)
    gy[1:-1] = blur[:-2] - blur[2:]
    gx[:, 1:-1] = blur[:, :-2] - blur[:, 2:]
    light = (gy * 0.8 + gx * 0.4) * 160
    r = np.clip(g + light - 4, 0, 255)
    gg = np.clip(g + light + 2, 0, 255)
    b = np.clip(g + light + 16, 0, 255)
    rim = np.clip(gy, 0, None) * 500
    r = np.clip(r + rim * 0.35, 0, 255)
    gg = np.clip(gg + rim * 0.7, 0, 255)
    b = np.clip(b + rim, 0, 255)
    img = np.dstack([r, gg, b, a * 255]).astype(np.uint8)
    return Image.fromarray(img, "RGBA")


def grey_from_mask(mask: Image.Image) -> Image.Image:
    """Softer, flatter cool grey for the tribute card. A whisper of vertical sheen only."""
    w, h = mask.size
    a = np.array(mask).astype(float) / 255.0
    y = np.linspace(0, 1, h)[:, None]
    g = np.interp(y, [0, 1], [176, 148])
    g = np.repeat(g, w, 1)
    r = np.clip(g - 4, 0, 255)
    gg = np.clip(g + 1, 0, 255)
    b = np.clip(g + 8, 0, 255)
    img = np.dstack([r, gg, b, a * 255]).astype(np.uint8)
    return Image.fromarray(img, "RGBA")


def composite_line(canvas: Image.Image, layer: Image.Image, pos, bloom=True, stroke=1):
    """Place a text layer with a soft cool bloom and a tight dark edge."""
    a = layer.split()[3]
    if bloom:
        bloom_a = a.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.28))
        bloom_img = Image.new("RGBA", layer.size, (130, 170, 210, 0))
        bloom_img.putalpha(bloom_a)
        pad = 24
        padded = Image.new("RGBA", (layer.size[0] + pad * 2, layer.size[1] + pad * 2), (0, 0, 0, 0))
        padded.paste(bloom_img, (pad, pad), bloom_img)
        padded = padded.filter(ImageFilter.GaussianBlur(6))
        canvas.alpha_composite(padded, (pos[0] - pad, pos[1] - pad))
    if stroke:
        st = a.filter(ImageFilter.MaxFilter(stroke * 2 + 1))
        stroke_img = Image.new("RGBA", layer.size, (5, 8, 14, 0))
        stroke_img.putalpha(st)
        canvas.alpha_composite(stroke_img, pos)
    canvas.alpha_composite(layer, pos)


def make_background() -> np.ndarray:
    """Very dark cold blue field, soft centre lift, vignette to black. Float 0-1 RGB."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx / (W - 1) - 0.5) * 2.0
    ny = (yy / (H - 1) - 0.5) * 2.0
    rad = np.sqrt((nx * 1.05) ** 2 + (ny * 0.92) ** 2)
    lift = np.clip(1.0 - rad / 1.40, 0, 1) ** 1.85
    base = np.zeros((H, W, 3), dtype=np.float32)
    base[..., 0] = (2.0 + lift * 7.0) / 255.0
    base[..., 1] = (4.0 + lift * 11.0) / 255.0
    base[..., 2] = (10.0 + lift * 20.0) / 255.0
    vig = 1.0 - 0.88 * np.clip((rad - 0.40) / 1.10, 0, 1) ** 1.35
    base *= vig[..., None]
    return np.clip(base, 0, 1)


def make_grain_loop(n: int = 24, amount: float = 0.032, seed: int = 21) -> list[np.ndarray]:
    """A one-second loop of subtle film grain, shaped like the teaser grade."""
    frames = []
    for i in range(n):
        rng = np.random.default_rng(seed + i * 97)
        noise = rng.normal(0, 1, (H, W)).astype(np.float32)
        nimg = Image.fromarray(((np.clip(noise, -3, 3) / 6.0 + 0.5) * 255).astype(np.uint8), "L")
        nimg = nimg.filter(ImageFilter.GaussianBlur(0.4))
        noise = (np.array(nimg).astype(np.float32) / 255.0 - 0.5) * 2.0
        frames.append(noise * amount)
    return frames


def render_card_layer(spec: dict) -> Image.Image:
    """Full-frame RGBA of the centred text block (transparent ground)."""
    fnt = font(spec["size"], spec["weight"])
    masks = [text_mask(line, fnt, spacing=spec["spacing"]) for line in spec["lines"]]
    fill = steel_from_mask if spec["style"] == "steel" else grey_from_mask
    layers = [fill(m) for m in masks]
    gap = spec["line_gap"]
    block_h = sum(im.size[1] for im in layers) + gap * (len(layers) - 1)
    block_w = max(im.size[0] for im in layers)
    # Optical centre sits a touch above geometric centre.
    origin_y = int(H * 0.5 - block_h / 2 - 18)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    y = origin_y
    for im in layers:
        x = (W - im.size[0]) // 2
        bloom = spec["style"] == "steel"
        stroke = 1 if spec["style"] == "steel" else 0
        composite_line(canvas, im, (x, y), bloom=bloom, stroke=stroke)
        y += im.size[1] + gap
    # Safety: nothing should be near the edges.
    bb = canvas.getbbox()
    if bb is None:
        raise RuntimeError(f"card {spec['id']} rendered empty")
    margin_x = min(bb[0], W - bb[2])
    margin_y = min(bb[1], H - bb[3])
    print(
        f"  card {spec['id']}: block {block_w}x{block_h}  "
        f"bbox {bb}  side margin {margin_x}px  vertical margin {margin_y}px"
    )
    if margin_x < 120:
        raise RuntimeError(f"card {spec['id']} too wide, side margin {margin_x}")
    return canvas


def ease(t: float) -> float:
    """Cosine ease, t in 0..1."""
    t = min(1.0, max(0.0, t))
    return 0.5 - 0.5 * math.cos(math.pi * t)


def build_timeline(cards: list[dict]) -> list[tuple[str, int, float]]:
    """Return a list of (kind, card_index, alpha) for every video frame.

    kind is 'card' or 'black'. card_index is 0-based or -1 for black.
    """
    frames: list[tuple[str, int, float]] = []
    for i, spec in enumerate(cards):
        if i:
            for _ in range(GAP):
                frames.append(("black", -1, 0.0))
        for k in range(FADE):
            frames.append(("card", i, ease((k + 1) / FADE)))
        for _ in range(spec["hold"]):
            frames.append(("card", i, 1.0))
        for k in range(FADE):
            frames.append(("card", i, ease(1.0 - (k + 1) / FADE)))
    return frames


def composite_frame(bg: np.ndarray, grain: np.ndarray, text_rgba: np.ndarray, alpha: float) -> np.ndarray:
    """bg and grain are float; text_rgba is uint8 HxWx4. Returns uint8 RGB."""
    out = np.clip(bg + grain[..., None], 0.0, 1.0)
    if alpha <= 0.0:
        return (out * 255.0 + 0.5).astype(np.uint8)
    ta = (text_rgba[..., 3].astype(np.float32) / 255.0) * alpha
    rgb = text_rgba[..., :3].astype(np.float32) / 255.0
    out = out * (1.0 - ta[..., None]) + rgb * ta[..., None]
    return (np.clip(out, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def save_still(path: Path, bg: np.ndarray, grain: np.ndarray, text_rgba: np.ndarray):
    frame = composite_frame(bg, grain, text_rgba, 1.0)
    Image.fromarray(frame, "RGB").save(path, "PNG", compress_level=6)
    print(f"wrote {path}")


def encode_mp4(path: Path, frame_iter, n_frames: int):
    # Silent stereo AAC so the file drops cleanly onto a timeline.
    duration = n_frames / FPS
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}",
        "-r", str(FPS),
        "-i", "pipe:0",
        "-f", "lavfi",
        "-t", f"{duration:.6f}",
        "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
        "-c:v", "libx264",
        "-preset", "slow",
        "-crf", "16",
        "-pix_fmt", "yuv420p",
        "-profile:v", "high",
        "-level", "4.0",
        "-x264-params", "keyint=24:min-keyint=24:scenecut=0",
        "-color_primaries", "bt709",
        "-color_trc", "bt709",
        "-colorspace", "bt709",
        "-c:a", "aac",
        "-b:a", "160k",
        "-ac", "2",
        "-ar", "48000",
        "-movflags", "+faststart",
        "-shortest",
        str(path),
    ]
    log_path = path.with_suffix(".ffmpeg.log")
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=open(log_path, "wb"),
    )
    assert proc.stdin is not None
    try:
        for i, frame in enumerate(frame_iter):
            proc.stdin.write(frame.tobytes())
            if (i + 1) % 48 == 0 or i + 1 == n_frames:
                print(f"  encoded {i + 1}/{n_frames} frames")
        proc.stdin.close()
        ret = proc.wait()
    except Exception:
        proc.kill()
        proc.wait()
        raise
    stderr = log_path.read_text(errors="replace")
    if ret != 0:
        raise RuntimeError(stderr[-4000:])
    print(f"wrote {path}")
    return stderr


def midpoints(timeline: list[tuple[str, int, float]]) -> dict[int, int]:
    """Frame index at the middle of each card's full-opacity hold."""
    holds: dict[int, list[int]] = {}
    for i, (kind, idx, a) in enumerate(timeline):
        if kind == "card" and a >= 0.999:
            holds.setdefault(idx, []).append(i)
    return {idx: xs[len(xs) // 2] for idx, xs in holds.items()}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    print("Rendering card layers...")
    layers = []
    for spec in CARDS:
        layer = render_card_layer(spec)
        layers.append(np.array(layer))

    bg = make_background()
    grain_loop = make_grain_loop(24, amount=0.032, seed=21)
    # Locked grain for the stills so they don't shimmer relative to each other.
    still_grain = grain_loop[0]

    still_paths = []
    for spec, rgba in zip(CARDS, layers):
        path = OUT / f"card_{spec['id']}.png"
        save_still(path, bg, still_grain, rgba)
        still_paths.append(path)

    timeline = build_timeline(CARDS)
    n = len(timeline)
    print(f"Timeline: {n} frames, {n / FPS:.3f}s at {FPS} fps")
    mids = midpoints(timeline)
    for idx, fr in mids.items():
        print(f"  card {CARDS[idx]['id']} mid-hold frame {fr}  t={fr / FPS:.3f}s")

    def frame_iter():
        for i, (kind, idx, a) in enumerate(timeline):
            g = grain_loop[i % len(grain_loop)]
            if kind == "black" or a <= 0.0:
                yield composite_frame(bg, g, layers[0], 0.0)
            else:
                yield composite_frame(bg, g, layers[idx], a)

    mp4 = OUT / "opening_titles.mp4"
    encode_mp4(mp4, frame_iter(), n)

    # Lossless mid-hold frames for visual QA (from the same compositor).
    qa_dir = OUT / "_qa"
    qa_dir.mkdir(exist_ok=True)
    for idx, fr in mids.items():
        g = grain_loop[fr % len(grain_loop)]
        frame = composite_frame(bg, g, layers[idx], 1.0)
        p = qa_dir / f"mid_card_{CARDS[idx]['id']}_f{fr:04d}.png"
        Image.fromarray(frame, "RGB").save(p)
        print(f"wrote {p}")

    # Contact strip of the five stills, scaled for a quick look.
    stills = [Image.open(p).convert("RGB") for p in still_paths]
    tw, th = 640, 360
    gap, pad = 16, 24
    strip = Image.new("RGB", (pad * 2 + tw * 5 + gap * 4, pad * 2 + th), (6, 8, 12))
    for i, im in enumerate(stills):
        strip.paste(im.resize((tw, th), Image.LANCZOS), (pad + i * (tw + gap), pad))
    strip_path = qa_dir / "cards_contact.png"
    strip.save(strip_path)
    print(f"wrote {strip_path}")

    # Also extract mid frames from the encoded MP4 to confirm encode fidelity.
    for idx, fr in mids.items():
        t = fr / FPS
        out = qa_dir / f"encoded_mid_card_{CARDS[idx]['id']}.png"
        subprocess.check_call([
            "ffmpeg", "-y", "-ss", f"{t:.6f}", "-i", str(mp4),
            "-frames:v", "1", str(out),
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"extracted {out} at {t:.3f}s")


if __name__ == "__main__":
    main()
