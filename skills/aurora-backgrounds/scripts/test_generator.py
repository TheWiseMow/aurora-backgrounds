"""Behavioural checks; run with python test_generator.py."""
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image
from generate import FAMILIES, PRESETS, QUIET, VERSION, main, render, rgb
from export_web import export


def recipe(**kw):
    r = dict(version=VERSION, width=160, height=240, seed=420, family="bands",
             quiet="bottom", quiet_size=.45, palette=PRESETS["dusk"], grain=.045,
             intensity=1, name="Test", source="Test fixture")
    r.update(kw)
    return r


class GeneratorTests(unittest.TestCase):
    def test_content_boxes(self):
        a = np.asarray(render(recipe(quiet="none",grain=0,content_boxes=[[.2,.1,.4,.3]])))
        self.assertLessEqual(np.abs(a[30:85,35:90].astype(float)-np.round(rgb(PRESETS['dusk'][0])*255)).max(),1)
        with self.assertRaises(ValueError):
            render(recipe(content_boxes=[[.8,.2,.4,.3]]))

    def test_refinement_and_set(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("AURORA_TEST_TMP")) as tmp:
            root=Path(tmp)
            main(['--out',str(root/'set'),'--set','--count','3','--width','160','--height','240'])
            records=json.loads((root/'set/manifest.json').read_text())
            self.assertEqual(len(set(r['recipe']['family'] for r in records)),1)
            self.assertEqual(len(set(r['recipe']['seed'] for r in records)),3)
            main(['--out',str(root/'refined'),'--recipe',str(root/'set'/records[0]['recipe_file']),'--grain','0','--softness','1.4'])
            refined=json.loads((root/'refined/manifest.json').read_text())[0]['recipe']
            self.assertEqual(refined['seed'],records[0]['recipe']['seed'])
            self.assertEqual(refined['grain'],0)
            self.assertEqual(refined['softness'],1.4)
            self.assertNotEqual(render(refined).tobytes(),render(records[0]['recipe']).tobytes())

    def test_web_export(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("AURORA_TEST_TMP")) as tmp:
            root=Path(tmp)
            master=root/'master.png'
            render(recipe(width=480,height=640)).save(master)
            report=export(master,root/'web',[240,480,960],88)
            self.assertEqual([r['width'] for r in report['variants']],[240,480])
            for record in report['variants']:
                path=root/'web'/record['file']
                with Image.open(path) as im:
                    self.assertEqual(im.size,(record['width'],record['height']))
                self.assertEqual(path.stat().st_size,record['bytes'])
            self.assertLess(report['variants'][-1]['bytes'],report['master_bytes'])
            with self.assertRaises(ValueError):
                export(master,root/'web')

    def test_exact_replay(self):
        r = recipe()
        self.assertEqual(render(r).tobytes(), render(json.loads(json.dumps(r))).tobytes())

    def test_seeds_change_geometry(self):
        a = np.asarray(render(recipe(grain=0)), dtype=float)
        b = np.asarray(render(recipe(grain=0, seed=421)), dtype=float)
        self.assertGreater(np.abs(a-b).mean(), 1)

    def test_families_differ(self):
        images = [np.asarray(render(recipe(family=f, grain=0)), dtype=float) for f in FAMILIES]
        for i, a in enumerate(images):
            for b in images[i+1:]:
                self.assertGreater(np.abs(a-b).mean(), 3)

    def test_all_modes_and_quiet_regions(self):
        for palette in PRESETS.values():
            for family in FAMILIES:
                for quiet in QUIET:
                    a = np.asarray(render(recipe(palette=palette, family=family, quiet=quiet, grain=0)))
                    self.assertEqual(a.shape, (240,160,3))
                    if quiet == "none":
                        continue
                    regions = dict(bottom=a[-40:], top=a[:40], left=a[:,:25],
                                   right=a[:,-25:], center=a[110:130])
                    self.assertLessEqual(np.abs(regions[quiet].astype(float)-np.round(rgb(palette[0])*255)).max(), 1)

    def test_grain_does_not_change_large_shapes(self):
        a = np.asarray(render(recipe(grain=0)), dtype=float)
        b = np.asarray(render(recipe(grain=.045)), dtype=float)
        self.assertLess(np.abs(a-b).mean(), 5)
        self.assertGreater(np.abs(a-b).mean(), .1)

    def test_bad_inputs(self):
        for bad in (dict(width=0), dict(height=5000), dict(seed=-1), dict(grain=.5),
                    dict(intensity=float("nan")), dict(palette=["red"]*4), dict(family="foo")):
            with self.assertRaises(ValueError):
                render(recipe(**bad))

    def test_cli_profile_replay_and_overwrite(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("AURORA_TEST_TMP")) as tmp:
            root = Path(tmp)
            profile = root / "brand.json"
            profile.write_text(json.dumps(dict(name="Brand <safe>", palette=PRESETS["lagoon"], grain=.02, intensity=.7)))
            out = root / "batch"
            args = ["--out", str(out), "--profile", str(profile), "--width", "160", "--height", "240", "--count", "4"]
            main(args)
            records = json.loads((out / "manifest.json").read_text())
            self.assertEqual(len(records), 4)
            self.assertEqual(records[0]["recipe"]["palette"], PRESETS["lagoon"])
            self.assertIn("Brand &lt;safe&gt;", (out/"index.html").read_text())
            replay = root / "replay"
            main(["--out", str(replay), "--recipe", str(out/records[0]["recipe_file"])])
            with Image.open(out/records[0]["image"]) as a, Image.open(replay/records[0]["image"]) as b:
                self.assertEqual(a.tobytes(), b.tobytes())
            before = (out/records[0]["image"]).read_bytes()
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(args)
            self.assertEqual(before, (out/records[0]["image"]).read_bytes())


if __name__ == "__main__":
    unittest.main(verbosity=2)
