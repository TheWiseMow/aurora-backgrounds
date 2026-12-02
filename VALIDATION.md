# Beta validation — December 2, 2026

- Six Playwright tests passed against local files and again against the deployed GitHub Pages site, including real asset loading.
- Ten Python tests passed for generation, reproducibility, layout masks, profiles and WebP export.
- The skill-creator structure validator passed.
- The public `npx skills add TheWiseMow/aurora-backgrounds --skill aurora-backgrounds -a codex --copy -y` command succeeded in an isolated project, discovered one skill, and copied it correctly. Its installed generator then rendered two images successfully.
- Browser export testing compared a sampled decoded PNG pixel with the live WebGL pixel and with the restored recipe at the same time: all matched. This is sampled fidelity verification, not a proof of every pixel on every GPU.
- Other browser checks covered import round-trip and invalid-input rejection, saved time, refinement and Undo, presets, transparent overlays, reduced motion, narrow layout, offscreen suspension, unavailable WebGL, and context restoration.
- The desktop preview was visually inspected. Actual app screenshots were not supplied; the interface in the demo is illustrative.

## Remaining limits

Real-phone battery/performance, Safari/Firefox, automated contrast analysis over a whole cycle, and style inference across real user projects remain unverified. A fresh CLI install was tested, but an independent agent's design judgement was not evaluated.

GitHub Actions is not enabled. The authenticated publishing account lacked permission to create workflow files; the equivalent configuration is provided as `scripts/checks.workflow.yml` for later activation. Local and deployed-site tests were run successfully without Actions.
