"""Seeded, static aurora renderer. Geometry, glow and multiscale grain."""
from __future__ import annotations

import argparse
import html
import json
import math
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont, __version__ as pillow_version

VERSION = "2.0.0"
FAMILIES = ("bands", "curtains", "bloom", "corner")
QUIET = ("bottom", "top", "left", "right", "center", "none")
PRESETS = {
    "dusk": ["#100D20", "#6344D7", "#FF246B", "#FFE5DC"],
    "lagoon": ["#071E23", "#176B7B", "#47BFA1", "#DFEFD1"],
    "ember": ["#231218", "#86454F", "#ED794F", "#FFE2AF"],
    "paper": ["#F7F1EB", "#B9A6CD", "#E8AAA4", "#FFF7DC"],
}


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rgb(value):
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError(f"Expected a six-digit hex colour, got {value!r}")
    return np.array([int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)], dtype=np.float32)


def validate(r):
    if r.get("version") not in ("1.0.0", VERSION):
        raise ValueError("Recipe version is missing or unsupported")
    for key in ("width", "height"):
        if type(r[key]) is not int or not 64 <= r[key] <= 4096:
            raise ValueError(f"{key} must be an integer from 64 to 4096")
    if r["width"] * r["height"] > 10_000_000:
        raise ValueError("Maximum size is 10 million pixels")
    if type(r["seed"]) is not int or not 0 <= r["seed"] < 2**32:
        raise ValueError("seed must be an integer from 0 to 4294967295")
    if r["family"] not in FAMILIES or r["quiet"] not in QUIET:
        raise ValueError("Unknown family or quiet placement")
    for key, low, high in (("grain", 0, .16), ("intensity", 0, 1), ("quiet_size", .2, .65)):
        if not isinstance(r[key], (int, float)) or not math.isfinite(r[key]) or not low <= r[key] <= high:
            raise ValueError(f"{key} must be between {low} and {high}")
    if not isinstance(r["palette"], list) or len(r["palette"]) != 4:
        raise ValueError("palette requires four colours: base, support, accent, glow")
    for c in r["palette"]:
        rgb(c)
    for key, low, high in (("warp", 0, 1), ("softness", .5, 1.8), ("offset_x", -.5, .5), ("offset_y", -.5, .5)):
        value = r.get(key, {"warp": .65, "softness": 1, "offset_x": 0, "offset_y": 0}[key])
        if not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
            raise ValueError(f"{key} must be between {low} and {high}")
    for box in r.get("content_boxes", []):
        if not isinstance(box, list) or len(box) != 4 or any(not isinstance(n, (int, float)) or not math.isfinite(n) for n in box):
            raise ValueError("content_boxes must contain [x,y,width,height] lists")
        x, y, w, h = box
        if min(x,y) < 0 or min(w,h) <= 0 or x+w > 1 or y+h > 1:
            raise ValueError("Content boxes must fit inside normalized 0..1 canvas")


def quiet_mask(x, y, placement, size):
    """0 within reserved content space, feather to artwork over 20%."""
    if placement == "none":
        return np.ones(np.broadcast_shapes(x.shape, y.shape), np.float32)
    distances = {"bottom": 1 - y, "top": y, "left": x, "right": 1 - x,
                 "center": np.abs(y - .5) * 2}
    return smooth(size - .08, min(size + .16, .95), distances[placement])


def render(r):
    validate(r)
    w, h = r["width"], r["height"]
    rng = np.random.default_rng(r["seed"])
    x = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    # Orient the energetic area away from the reserved text edge.
    u, v = x, y
    if r["quiet"] == "top":
        v = 1 - y
    elif r["quiet"] == "left":
        u, v = y, 1 - x
    elif r["quiet"] == "right":
        u, v = y, x
    phase = rng.uniform(0, 2 * np.pi, 4)
    freq = rng.uniform(1.0, 2.4)
    base, support, accent, glow = map(rgb, r["palette"])
    image = np.empty((h, w, 3), dtype=np.float32)
    image[:] = base

    def layer(colour, alpha):
        nonlocal image
        a = np.clip(alpha * r["intensity"], 0, 1)[..., None]
        image = image * (1 - a) + colour * a

    if r["version"] == VERSION:
        # A separate branch preserves pixel replay for original v1 recipes.
        warp = r.get("warp", .65)
        softness = r.get("softness", 1)
        u = u - r.get("offset_x", 0)
        v = v - r.get("offset_y", 0)
        flow = np.zeros((h, w), np.float32)
        for scale, amplitude in ((1.2,.10),(2.7,.045),(5.1,.018)):
            angle = rng.uniform(-1.3,1.3)
            flow += amplitude * np.sin((u*np.cos(angle)+v*np.sin(angle))*scale*2*np.pi+rng.uniform(0,6.28))
        uu = u + warp * flow
        vv = v + warp * (.8*flow + .04*np.sin(u*9-v*4+phase[1]))
        def transition(center, width, value):
            return 1-smooth(center-width*softness,center+width*softness,value)
        if r["family"] in ("bands", "curtains"):
            bend = .055*np.sin(uu*np.pi*freq+phase[0])
            if r["family"] == "curtains":
                # Irregular lobes, rather than a repeating sine-wave comb.
                for _ in range(int(rng.integers(2,5))):
                    pos, spread, depth = rng.uniform(-.1,1.1), rng.uniform(.06,.22), rng.uniform(-.22,.19)
                    bend = bend + depth*np.exp(-((uu-pos)/spread)**2)
            field = vv+bend
            layer(support,transition(.48,.20,field))
            layer(accent,transition(.32,.13,field+.025*np.sin(uu*7+phase[2])))
            layer(glow,transition(.16,.14,field))
        elif r["family"] == "bloom":
            cx,cy = rng.uniform(.2,.8),rng.uniform(.12,.32)
            radius = np.sqrt(((uu-cx)*rng.uniform(.8,1.4))**2+((vv-cy)*rng.uniform(1,1.8))**2)
            # Offset translucent halo gives the bloom a second direction.
            halo = np.sqrt((uu-cx-.18)**2+((vv-cy+.08)*1.3)**2)
            layer(support,transition(.38,.23,halo)*.8)
            layer(support,transition(.34,.20,radius))
            layer(accent,transition(.20,.15,radius))
            layer(glow,transition(.06,.10,radius))
        else:
            side = rng.choice([-.04,1.04])
            radius = np.sqrt(((uu-side)*.85)**2+((vv+.03)*1.3)**2)
            layer(support,transition(.72,.35,radius))
            layer(accent,transition(.43,.23,radius))
            layer(glow,transition(.19,.18,radius))
    elif r["family"] in ("bands", "curtains"):
        bend = rng.uniform(.03, .09) * np.sin(u * np.pi * freq + phase[0])
        bend += .035 * np.sin(u * np.pi * (freq + 2) + phase[1])
        if r["family"] == "curtains":
            bend += .12 * np.sin(u * np.pi * rng.uniform(4, 7) + phase[2])
            bend = bend + .025 * np.sin(u * 29 + v * 8 + phase[3])
        field = v + bend
        layer(support, 1 - smooth(.34, .68, field))
        layer(accent, 1 - smooth(.22, .47, field))
        layer(glow, 1 - smooth(.04, .31, field))
    elif r["family"] == "bloom":
        cx, cy = rng.uniform(.25, .75), rng.uniform(.12, .32)
        dx, dy = u - cx, (v - cy) * rng.uniform(1.0, 1.65)
        angle = np.arctan2(dy, dx)
        radius = np.sqrt(dx * dx + dy * dy)
        radius += .025 * np.sin(angle * 3 + phase[0])
        layer(support, 1 - smooth(.24, .65, radius))
        layer(accent, 1 - smooth(.12, .40, radius))
        layer(glow, 1 - smooth(.01, .23, radius))
    else:
        side = rng.choice([-.04, 1.04])
        radius = np.sqrt(((u - side) * .85) ** 2 + ((v + .03) * 1.3) ** 2)
        radius += .05 * np.sin(u * 8 + v * 5 + phase[0])
        layer(support, 1 - smooth(.35, 1.12, radius))
        layer(accent, 1 - smooth(.22, .73, radius))
        layer(glow, 1 - smooth(.03, .40, radius))

    mask = quiet_mask(x, y, r["quiet"], r["quiet_size"])[..., None]
    if r["version"] == VERSION:
        for bx, by, bw, bh in r.get("content_boxes", []):
            dx = np.maximum(np.maximum(bx-x,x-bx-bw),0)
            dy = np.maximum(np.maximum(by-y,y-by-bh),0)
            mask = mask * smooth(0,.09,np.sqrt(dx*dx+dy*dy))[...,None]
    image = base + (image - base) * mask
    # Coarse and fine luminance grain, independent of geometry RNG.
    noise_rng = np.random.default_rng(np.random.SeedSequence([r["seed"], 991]))
    fine = noise_rng.standard_normal((h, w), dtype=np.float32)
    small = noise_rng.uniform(0, 255, (max(2, h // 4), max(2, w // 4))).astype(np.uint8)
    coarse = np.asarray(Image.fromarray(small).resize((w, h), Image.Resampling.BILINEAR), dtype=np.float32) / 255 - .5
    grain = (fine * .52 + coarse * .65)[..., None]
    # Grain is subdued, but still present, in the content area.
    strength = r["grain"] * (.20 + .80 * mask)
    if r["version"] == VERSION:
        # Texture follows chromatic transitions rather than blanketing every surface.
        strength = strength * (.55 + .45*np.clip(np.max(image,axis=2)-np.min(image,axis=2),0,1)[...,None])
    image += grain * strength
    return Image.fromarray(np.uint8(np.clip(image, 0, 1) * 255 + .5))


def font(size):
    try:
        return ImageFont.truetype("DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default(size=size)


def write_gallery(out, records):
    tw, th, gap = 240, 300, 20
    cols = min(4, len(records))
    rows = math.ceil(len(records) / cols)
    sheet = Image.new("RGB", (cols * (tw + gap) + gap, rows * (th + 64 + gap) + 88), "#eeeae4")
    draw = ImageDraw.Draw(sheet)
    draw.text((gap, 18), "AURORA / composition studies", fill="#24232b", font=font(25))
    cards = []
    for i, record in enumerate(records):
        x, y = gap + (i % cols) * (tw + gap), 76 + (i // cols) * (th + 64 + gap)
        with Image.open(out / record["image"]) as im:
            im.thumbnail((tw, th))
            sheet.paste(im, (x + (tw - im.width) // 2, y + (th - im.height) // 2))
        r = record["recipe"]
        label = f'{r["family"].upper()} / {r["seed"]}'
        draw.text((x, y + th + 10), label, fill="#24232b", font=font(15))
        draw.text((x, y + th + 32), r["name"][:28], fill="#66616a", font=font(13))
        esc = html.escape
        cards.append(f'<article><a href="{esc(record["image"])}"><img src="{esc(record["image"])}" alt="{esc(label)}"></a><h2>{esc(label)}</h2><p>{esc(r["name"])} · {r["width"]} × {r["height"]}</p><a href="{esc(record["recipe_file"])}">Recipe JSON</a></article>')
    sheet.save(out / "contact-sheet.jpg", quality=94)
    page = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Aurora studies</title><style>body{background:#eeeae4;color:#24232b;font:16px system-ui;margin:0;padding:40px}header{max-width:760px;margin-bottom:32px}h1{font-size:clamp(32px,5vw,64px);letter-spacing:-.05em;margin:8px 0}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:28px}article{min-width:0}img{width:100%;height:380px;object-fit:contain;background:#e4dfd8;border-radius:20px}h2{font-size:15px;letter-spacing:.07em;margin-bottom:6px}p{color:#655e68}a{color:inherit}header p{line-height:1.6}</style><header><small>PROCEDURAL COLOUR / REPRODUCIBLE TEXTURE</small><h1>Aurora studies.</h1><p>Four composition families. Controlled randomness. Quiet space for your interface. Select an image to inspect the full-size PNG, or save its recipe to reproduce it.</p></header><main>'''
    (out / "index.html").write_text(page + "".join(cards) + "</main></html>", encoding="utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--recipe", type=Path)
    p.add_argument("--profile", type=Path)
    p.add_argument("--preset", choices=PRESETS, default="dusk")
    p.add_argument("--family", choices=("mixed",) + FAMILIES, default="mixed")
    p.add_argument("--quiet", choices=QUIET, default="bottom")
    p.add_argument("--quiet-size", type=float, default=.45)
    p.add_argument("--grain", type=float)
    p.add_argument("--intensity", type=float)
    p.add_argument("--width", type=int, default=540)
    p.add_argument("--height", type=int, default=960)
    p.add_argument("--count", type=int, default=12)
    p.add_argument("--seed", type=int, default=420)
    p.add_argument("--set", action="store_true", help="Keep one family and common finish for a coherent series")
    p.add_argument("--warp", type=float)
    p.add_argument("--softness", type=float)
    p.add_argument("--offset-x", type=float)
    p.add_argument("--offset-y", type=float)
    args = p.parse_args(argv)
    try:
        if args.recipe:
            recipes = [json.loads(args.recipe.read_text(encoding="utf-8-sig"))]
        else:
            if not 1 <= args.count <= 48:
                raise ValueError("count must be between 1 and 48")
            profile = {"name": args.preset, "palette": PRESETS[args.preset], "source": "Named preset; no project style inferred"}
            if args.profile:
                supplied = json.loads(args.profile.read_text(encoding="utf-8-sig"))
                if not isinstance(supplied, dict) or set(supplied) - {"name", "palette", "grain", "intensity", "source", "content_boxes", "warp", "softness"}:
                    raise ValueError("Unknown profile fields or invalid profile object")
                if "palette" not in supplied:
                    raise ValueError("A custom profile must supply palette")
                profile.update(supplied)
                profile["name"] = supplied.get("name", "Custom profile")
                profile["source"] = supplied.get("source", "User-supplied profile")
            recipes = []
            for i in range(args.count):
                recipes.append(dict(version=VERSION, width=args.width, height=args.height,
                    seed=args.seed + i, family=("curtains" if args.set else FAMILIES[i % 4]) if args.family == "mixed" else args.family,
                    quiet=args.quiet, quiet_size=args.quiet_size, palette=profile["palette"],
                    grain=args.grain if args.grain is not None else profile.get("grain", .045),
                    intensity=args.intensity if args.intensity is not None else profile.get("intensity", 1),
                    name=profile["name"], source=profile["source"],
                    dependencies={"numpy": np.__version__, "Pillow": pillow_version}))
                recipes[-1].update(content_boxes=profile.get("content_boxes", []),
                    warp=profile.get("warp",.65), softness=profile.get("softness",1), offset_x=0, offset_y=0)
        # Explicit finish/direction refinements apply without reseeding geometry.
        overrides = {k:getattr(args,k) for k in ("grain","intensity","warp","softness","offset_x","offset_y") if getattr(args,k) is not None}
        for r in recipes:
            if r["version"] == "1.0.0" and any(k in overrides for k in ("warp","softness","offset_x","offset_y")):
                raise ValueError("v1 recipes cannot use v2 geometry controls; generate a new v2 study")
            r.update(overrides)
        for r in recipes:
            validate(r)
            if not all(isinstance(r.get(k), str) for k in ("name", "source")):
                raise ValueError("Recipes require string name and source")
        names = [f'{i+1:02d}-{r["family"]}-{r["seed"]}' for i, r in enumerate(recipes)]
        targets = ["index.html", "contact-sheet.jpg", "manifest.json"] + [n + ext for n in names for ext in (".png", ".json")]
        if any((args.out / n).exists() for n in targets):
            raise ValueError("Output files already exist; choose a fresh output directory")
        args.out.mkdir(parents=True, exist_ok=True)
        records = []
        for name, r in zip(names, recipes):
            render(r).save(args.out / (name + ".png"))
            (args.out / (name + ".json")).write_text(json.dumps(r, indent=2) + "\n", encoding="utf-8")
            records.append({"image": name + ".png", "recipe_file": name + ".json", "recipe": r})
        write_gallery(args.out, records)
        (args.out / "manifest.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
        print(f"Generated {len(records)} backgrounds in {args.out.resolve()}")
    except (ValueError, KeyError, TypeError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
