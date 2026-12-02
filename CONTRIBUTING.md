# Contributing

Keep the skill focused on useful background composition and reproducibility. Prefer a demonstrated workflow improvement over another preset.

1. Make a branch and edit the canonical skill files under `skills/aurora-backgrounds/`.
2. Run the Python tests if changing generation or export scripts.
3. Run `npm run build` and `npm test` if changing the playground or renderer.
4. Inspect the result at mobile and desktop sizes and with reduced motion enabled.
5. Explain the problem, resulting behaviour, and what was tested in your pull request.

Changes to recipe interpretation must retain old-recipe compatibility or use an explicit new renderer/version identifier. Imported files are data, never executable code. Keep browser file processing local. Preserve the existing project's design when the skill is used.

For bugs, include the renderer ID, recipe, browser/dependency versions and reproduction steps. Screenshots and recipes should not contain private project information. For product examples, distinguish observed usability improvements from unmeasured business outcomes.
