# 0.3.0 beta

This release adds importable settings with saved animation time, reversible refinements, Ambient/Flow/Expressive motion presets, local screen references and transparent UI overlays, and PNG export directly from the shader. Static and animated web output can now share one composition. Existing Python generation remains available as a separate path.

The repository includes installation instructions, an MIT license, development checks and a static demo in `docs/`. No npm package publication is required: `npx skills add` installs from the GitHub repository.

## Suggested announcement

Built my first agent skill: Aurora Backgrounds.

Grainy backgrounds with reproducible seeds, space for your UI, and optional animation. Refine a favourite, save it, bring it back, or export the same frame as a still.

Sharing an early version. I'd love to see what you make with it.

Demo: https://thewisemow.github.io/aurora-backgrounds/
Install: npx skills add TheWiseMow/aurora-backgrounds --skill aurora-backgrounds

## Before calling it production-proven

Use it on several real projects, verify style-inference decisions, and profile animation on real phones. Browser automation checks are useful but do not establish device battery use, universal GPU fidelity, accessibility of every composition, or conversion improvement.
