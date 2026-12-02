# Aurora Backgrounds

Grainy backgrounds that leave room for your interface. An open-source agent skill with seeded static generation, a live web playground, and practical delivery guidance.

**[Try the playground](https://thewisemow.github.io/aurora-backgrounds/)** · [Skill instructions](skills/aurora-backgrounds/SKILL.md) · [MIT license](LICENSE)

![Aurora playground](docs/preview.png)

## Install

```sh
npx skills add TheWiseMow/aurora-backgrounds --skill aurora-backgrounds
```

The installer lets you choose your coding agent. Run it from your project; add `-g` for a global install. The current Skills CLI requires Node.js 22.20+. See the [official installer documentation](https://github.com/vercel-labs/skills).

Then ask your agent:

> Use aurora-backgrounds to inspect this project's visual style and generate backgrounds for its onboarding. Keep the text area quiet and show me a few different compositions.

For animation:

> Use aurora-backgrounds to make a slow animated web hero matching this project's colours. Include a still fallback, a pause control, and reduced-motion support.

Installing a skill provides instructions and supporting code; it does not automatically redesign your app or install Python dependencies.

## What it does

- **Match project context:** the agent inspects theme tokens, components or screenshots and records its assumptions. No hidden brand-recognition service.
- **Explore repeatably:** seeded batches across bands, curtains, blooms and corner glows.
- **Compose around content:** directional quiet areas and normalized content rectangles in the Python renderer.
- **Refine a favourite:** calmer, warmer, glow right, less grain, and Undo in the web playground.
- **Switch between still and moving:** export a PNG directly from the live shader, preserving that exact composition and moment.
- **Save and restore:** JSON recipes retain settings, animation time and paused state. Import them later or share them with a friend.
- **Preview your UI:** compare a local screenshot, or overlay a transparent PNG of your interface. Uploads stay in the browser.
- **Choose motion:** Ambient, Flow and Expressive presets, plus manual pace from 0.25× to 6×.
- **Deliver sensibly:** PNG masters, responsive WebP exports, and guidance for CSS/native gradients or shaders.

## Try without installing

Use the [playground](https://thewisemow.github.io/aurora-backgrounds/), or clone/download this repository and open `docs/standalone.html` in a browser. The standalone demo needs no server, accounts or build step. Its PNG export contains the background only, not your UI overlay.

**Save settings → Import settings** restores the same background after closing the page, on another computer, or from a friend's recipe. Pause before saving when you want to restore a specific still frame. Screenshots and heading edits are intentionally not included in the recipe.

## Batch generation

Python 3.10+ is needed only for the static batch renderer:

```sh
python -m pip install -r skills/aurora-backgrounds/scripts/requirements.txt
python skills/aurora-backgrounds/scripts/generate.py --out ./study --count 12 --preset dusk --seed 420
```

This writes PNG masters, recipes, a contact sheet and an HTML gallery. Refine or reproduce a recipe:

```sh
python skills/aurora-backgrounds/scripts/generate.py --recipe ./study/01-bands-420.json --out ./refined --grain 0.02 --softness 1.3
python skills/aurora-backgrounds/scripts/export_web.py --master ./refined/01-bands-420.png --out ./delivery --widths 320 540 1080
```

Read [generator usage](skills/aurora-backgrounds/references/usage.md), [animation integration](skills/aurora-backgrounds/references/animation.md), and [production choices](skills/aurora-backgrounds/references/production.md).

## Two rendering paths

| Path | Best use | Limits |
|---|---|---|
| Python/NumPy/Pillow | Batch exploration, four families, layout rectangles | Static; recipes do not import into the web shader |
| WebGL playground | Flowing web backgrounds and matching still-frame PNGs | One top-flow composition; bounded output resolution |

Matching static/animated output uses the **same web renderer**, not an approximation of Python recipes. The CSS fallback is an approximation. Live PNG exports use the current canvas dimensions (maximum backing dimension 1200px); use the Python renderer for larger static assets. Exact cross-device GPU pixels are not guaranteed.

## Development and testing

```sh
npm ci
npm run build
npx playwright install chromium
npm test
python skills/aurora-backgrounds/scripts/test_generator.py
```

You can set `CHROME_PATH` to an installed Chrome executable instead of downloading Chromium. `npm run build` copies the skill's web assets into `docs/` and generates `docs/standalone.html`. Edit the source in `skills/aurora-backgrounds/assets/animated-web/`, then rebuild; do not edit the generated copies.

Browser tests cover recipe import/export, invalid imports, presets, refinements, Undo, sampled PNG/live-frame fidelity, local screen overlays, reduced motion, narrow layouts, offscreen suspension, context loss and fallback. Python tests cover generation, reproducibility, masks and delivery exports. A ready-to-enable CI template at `scripts/checks.workflow.yml` runs both suites. Move it to `.github/workflows/checks.yml` with a GitHub login that has workflow permission to enable automatic checks.

## Beta limits

This is a working beta, not a promise of conversion improvement or universal device performance. Inspect contrast under your actual UI and test motion on target phones. Reduced-motion preferences are respected; live rendering pauses when hidden/offscreen. No animation library, cloud rendering service or image-generation API is required. Native-app shader integration is separate work.

The examples are illustrative, not customer endorsements. The skill asks the agent to inspect your project's style; it has not been validated against every design system.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Useful feedback includes the prompt, renderer, recipe, expected result and a screenshot with private information removed. Please don't submit credentials or private project files.

## License

MIT © 2026 Mohamed El Amrite. Use, modify and share with the license notice included. You can use generated backgrounds in your projects; the tool adds no separate output restriction. Rights in any inputs you supply remain your responsibility.
