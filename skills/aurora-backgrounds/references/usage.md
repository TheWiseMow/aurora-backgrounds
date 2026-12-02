# Generator usage

Run with Python 3.10+ and install `scripts/requirements.txt` if needed. No network, model API, browser, or GPU is used during generation.

```sh
python /path/to/aurora-backgrounds/scripts/generate.py --out ./outputs/aurora-study --count 12 --width 540 --height 960 --seed 420 --preset dusk --quiet bottom --quiet-size 0.45
python /path/to/aurora-backgrounds/scripts/generate.py --out ./outputs/brand-study --profile ./brand.json --count 8 --width 1440 --height 900 --quiet left
python /path/to/aurora-backgrounds/scripts/generate.py --out ./outputs/selected --recipe ./outputs/aurora-study/01-bands-420.json
```

Each batch exports PNG masters, complete JSON recipes, `manifest.json`, `contact-sheet.jpg`, and a standalone `index.html` gallery. HTML is local, with relative asset paths and no external requests. Existing named outputs are protected from overwrite. Recipe replay preserves its dimensions and settings unless the explicit finish/direction overrides below are supplied. Edit a copy of the recipe to change dimensions, content boxes or palette. Read [production.md](production.md) before choosing delivery assets.

Version 2 adds domain warping, irregular curtain lobes, offset bloom halos and colour-dependent grain. Version 1 recipes still take the original rendering branch for pixel-compatible replay in the same dependency environment; they cannot use v2 geometry controls.

## Refinement and related sets

```sh
python scripts/generate.py --recipe selected.json --out ./outputs/calmer --grain 0.02 --softness 1.3
python scripts/generate.py --preset lagoon --set --family curtains --seed 800 --count 4 --out ./outputs/sequence
```

`--grain` (0..0.16) and `--intensity` (0..1) override finish without reseeding geometry. V2 additionally supports `--warp` (0..1, default .65), `--softness` (.5..1.8, default 1), `--offset-x` and `--offset-y` (-.5...5, default 0). Softness widens colour transitions. Offsets move the field along its oriented u/v axes, before quiet masking; for bottom/none quiet, positive x moves colour right and positive y moves it down. For left/right quiet, u follows screen y and v follows horizontal direction. These explicit parameters can also be edited in a v2 recipe. Geometry controls change the shapes; grain remains a separate random stream.

`--set` uses a single family (curtains when family is mixed), common palette and finish, with successive seeds. It creates a related series, not animation keyframes.

## Profiles

```json
{
  "name": "Project plum",
  "palette": ["#100D20", "#653BC4", "#FF286C", "#FFE0D9"],
  "grain": 0.045,
  "intensity": 0.9,
  "source": "Theme surface and accent tokens; supporting peach inferred"
}
```

Palette order: base surface, supporting colour, main accent, glow. All four must be six-digit hex colours. For light mode choose a light base and a soft glow; e.g. paper preset. `source` is provenance supplied by the agent, not a verified fact from the renderer. Unknown profile fields are rejected so typos cannot silently change intent. Optional profile fields: `warp`, `softness`, and `content_boxes`, e.g. `[[0.08,0.5,0.84,0.18],[0.08,0.83,0.84,0.08]]`. Rectangles use normalized x/y/width/height in the output canvas; every rectangle must fit within 0..1. Their interiors return to the base surface, with subdued grain and feathering outside. Choose rectangles from the real screen layout; they do not detect UI automatically.

Presets: `dusk` (pink/violet), `lagoon` (teal/mint), `ember` (rust/apricot), `paper` (warm light surface with lilac). These are starting points, not inferred personal preferences.

Options: `--family mixed|bands|curtains|bloom|corner`, `--quiet bottom|top|left|right|center|none`, `--quiet-size 0.2..0.65`, `--grain 0..0.16`, `--intensity 0..1`, `--count 1..48`. Defaults: 12, 540×960, seed 420, mixed families, bottom quiet area, dusk. Dimensions are 64..4096, with a 10-million-pixel limit per image. Keep previews smaller and re-render selected recipes at delivery sizes.

Randomness is local and seeded. Geometry and grain use separate random streams: changing grain does not move the shapes. Same recipe and dependency versions reproduce identical pixels. Different resolutions preserve the broad geometry but change individual grain pixels. Recipes record generator version and dependencies for provenance; future library versions are not guaranteed byte-identical.

## Integration

Use PNG as a decorative background in the existing framework. On web, use a CSS background or an empty-alt image; on native, use the project's existing image component. Honour safe areas and inspect cropping on the target aspect ratio. Compression to WebP/AVIF is a separate project-specific optimization; retain the PNG master and JSON recipe. These exports do not include interactive shaders or live animation.

## Checks

Run `python scripts/test_generator.py` for deterministic replay, variation, quiet zones, light/dark profiles, validation failures, CLI outputs and overwrite protection. The tests use temporary directories and do not alter project assets. Inspect real generated images too; numeric tests do not establish aesthetic quality or UI accessibility.
