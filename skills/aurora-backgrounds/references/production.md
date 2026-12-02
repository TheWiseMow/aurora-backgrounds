# Production rendering choices

Choose based on visual complexity, platform support, dynamic behaviour, and measured cost—not a universal format preference.

| Need | Starting point | Tradeoff |
|---|---|---|
| Complex static grain/organic colour | Raster image, resized and compressed | Predictable appearance; texture can cost bytes |
| Simple responsive glow, changing theme colours | Layered CSS gradients on web; existing native gradient primitive on mobile | Easy to theme; does not reproduce warped, grainy artwork exactly |
| Simple crisp geometry | SVG/vector | Scalable; large filter/noise effects need profiling |
| Continuously moving or pointer-reactive flow | Existing framework's shader/rendering facilities | Live control; adds GPU, battery and implementation cost |
| Static mobile art | App-supported compressed asset at appropriate density | Confirm decoder support and decoded memory on target devices |

## Master versus delivery

Preserve the recipe and PNG master. Ship only the selected, appropriately sized assets. For web, use the app's image optimizer/CDN when available; otherwise export responsive WebP with the bundled helper:

```sh
python /path/to/skill/scripts/export_web.py --master selected.png --out ./outputs/web-delivery --widths 480 960 1440 --quality 88
```

The helper never upscales. It writes WebP variants, byte counts, and a starter HTML snippet. It does not negotiate AVIF or automatically integrate into a framework. AVIF may offer better compression, but compare real encodes and confirm the delivery pipeline supports it. Lossy compression can erase grain or introduce banding; inspect at display size and choose quality deliberately. Smaller encoded files do not imply smaller decoded pixel buffers: dimensions matter for memory too.

Set `sizes` to the actual rendered container, not automatically 100vw. Adapt the supplied snippet to the host framework. Avoid lazy loading the critical above-the-fold hero; lazy-load offscreen imagery when appropriate. Keep decorative images out of the accessibility tree and reserve layout dimensions. Art-direct mobile separately when cropping would compromise the quiet area. Set a base background colour so content stays readable while the asset loads.

On mobile, confirm image-format support in the app's actual image library, OS targets and asset pipeline before choosing WebP or AVIF. Test downsampling, cache behaviour and memory on a target device. This skill does not add a new image library just to use a format.

For CSS alternatives, explain that a layered radial/linear gradient is an approximation. Do not advertise byte-identical parity with this raster renderer. Add a reusable small noise texture only if the visual benefit survives compression and scaling. For animation, start with the existing rendering stack, provide reduced-motion behaviour, and profile frame time and energy before recommending a full-screen shader.

## Sources

- [MDN: CSS gradients](https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Images/Using_gradients) — layered procedural gradients.
- [web.dev: Image performance](https://web.dev/learn/performance/image-performance) — formats, responsive delivery and compression.
- [Chrome: Improve image delivery](https://developer.chrome.com/docs/performance/insights/image-delivery) — sizing and modern formats.

Checked December 2026. Re-check platform-specific decoder and framework support when integrating.
