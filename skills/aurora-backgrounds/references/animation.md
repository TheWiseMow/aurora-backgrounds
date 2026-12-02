# Animated web mode

Use when requested for a first-visit marketing/onboarding moment with slow decorative motion. Keep actual text and controls stationary. Copy all four files in `assets/animated-web/` into a fresh output directory and open `index.html`. The demo uses classic scripts and no external dependencies. `aurora.js` is reusable; `demo.js` provides playground controls. The HTML is an illustrative demo, not application integration.

```js
const effect = new Aurora(canvas, {
  seed: 421,
  colors: ['#100D20', '#6344D7', '#FF246B', '#FFE5DC'],
  speed: 1, amplitude: 0.55, grain: 0.045, quiet: 0.43
});
effect.pause(true);
effect.set({speed: 0.6});
// On component teardown:
effect.dispose();
```

Use a positioned wrapper with explicit dimensions and a canvas filling it. Keep the canvas decorative (`aria-hidden="true"`) and real accessible UI above it. The renderer sets the wrapper background for a CSS fallback; use a dedicated wrapper. Supply a CSS background before JavaScript loads. Instantiate on mount and dispose on unmount in the host framework.

## Settings and fidelity

`palette`: dusk, lagoon, ember. Optional `colors`: four six-digit hex colours ordered base/support/accent/glow, overriding the palette. Infer those from the project; the renderer itself does not recognize brands. Numeric controls: seed 0..65535; speed 0..6 (demo slider .25..6, default 1; API speed 0 freezes); amplitude 0..1; grain 0..0.16; quiet .3...8. `quiet` is a vertical fade boundary from the top; smaller values reserve more lower space. This reference supports top-flow/bottom-content placement, not arbitrary content rectangles or all Python families.

The shader smoothly evolves one seed; grain is fixed to output pixels, never randomized each frame. At speed 1 the main temporal frequency is .12 radians/second (approximately 52 seconds per main cycle). Secondary frequencies mean no short seamless loop is guaranteed. Pause freezes the clock without catch-up. Same settings/time reproduce a frame in the same environment; GPU differences can affect exact pixels.

This separate renderer is `aurora-webgl-1`, not pixel-exact animation of Python recipes. For matching still/animated output, use the same web renderer: Pause, Export PNG, and Save settings. PNG export captures only the background at the current canvas resolution (not the UI or uploaded screen). Its frame is the same composition used by animation. The CSS fallback remains an approximation.

Save settings includes options, animation time and paused state. Import settings validates the complete JSON before mutation and restores it using `effect.restore(recipe)`. Older web recipes without time/paused/offsets/softness use compatible defaults. Python recipes are rejected explicitly. `effect.recipe()` returns a copy. To export from code, `await effect.snapshot()` yields a PNG Blob. A WebGL-disabled fallback cannot export a shader frame.

Refinements keep the seed: Calmer reduces amplitude and softens transitions; Warmer blends the three highlight colours toward a warm tone while preserving the base; Glow right increments `offsetX`; Less grain reduces texture. Undo restores the previous settings and saved time. Direct API controls additionally accept `offsetX`, `offsetY` (-.5...5) and `softness` (.5..1.8). Motion presets: Ambient (speed 1, amplitude .55), Flow (3.5, .7), Expressive (5, .9). Manual controls remain available.

For real-screen comparison, upload a PNG/JPEG/WebP locally. A screenshot is shown as a reference and retains its existing background. A transparent UI PNG can be toggled as an overlay; opacity is adjustable. The reference does not remove backgrounds or automatically infer a palette. Uploaded files, heading edits and overlays are not saved in recipes and are excluded from PNG background exports. Map actual content to the lower quiet area; inspect readability throughout the motion cycle.

## Lifecycle and delivery

Honour OS reduced motion initially and on change with a still frame and no animation loop. The Resume button must not override that preference. Pause while document-hidden or outside the viewport, with no catch-up on return. Target approximately 30 draws/second, cap device pixel ratio at 1.5 and backing dimensions at 1200 pixels. These limits bound workload; they do not prove battery or frame-time performance on phones.

Use the CSS fallback if WebGL is unavailable, shader compilation fails or the context is lost. Rebuild GPU state on restoration. Disconnect observers/listeners and delete GPU objects on teardown. Profile the actual app before shipping; native integration is separate work. Do not introduce multiple full-screen instances without measuring their cost.

## Verification

Check changing pixels over time, deterministic frames, Pause/Resume, speed zero, OS reduced motion, narrow layout, hidden/offscreen suspension, WebGL-disabled fallback, context loss/restoration and teardown. Check text contrast throughout the cycle. Test asset loading in the host application; script injection does not verify deployment URLs. Show a runnable demo and distinguish browser checks from real-device profiling.

References: [WebGL best practices](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices), [context loss](https://developer.mozilla.org/en-US/docs/Web/API/HTMLCanvasElement/webglcontextlost_event). Shader uniforms are used because a CSS transform would move an image rather than evolve its shape.

Pace guidance: 1× is subtle ambience; 3–4× is visibly flowing; 6× is the exploration ceiling. The main cycle is about 13 seconds at 4× and 8.7 seconds at 6×. Use Pause to stop the demo. Increasing pace changes time progression, not draw-rate or motion amplitude.
