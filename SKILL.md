---
name: blender-procedural-scenes
description: Build 3D scenes, landmarks, statues and short animations in Blender entirely from Python scripts, render them headless (stills or MP4) and review the result visually. Use this whenever the user asks to model, build, recreate, render or animate anything "in Blender" or "with bpy" - buildings and monuments (minarets, towers, temples, ziggurats, pyramids, castles), statues or simple characters that pose or wave, a village or city around a landmark, a camera fly-through or turntable, a product or architecture render - even if they only say "make X in 3D" or "make a Blender animation of Y". Also use it to fix or extend an existing bpy scene script.
---

# Procedural scenes in Blender

Build everything from a Python script that Blender runs headless. A script is reproducible,
easy to tweak ("make it taller", "sunset instead"), and lets you render, look at the
result and iterate without ever opening the GUI. Open the GUI only at the end, to show
the user.

The bundled library `scripts/bpyk.py` already solves the fiddly parts (geometry helpers,
procedural materials, sky presets, a posable statue rig, city scattering, camera moves,
render settings that work on Blender 4.2-5.x). Use it rather than rewriting them: every
helper in it exists because the naive version broke at least once.

## Workflow

1. **Check the tools.** `blender --version` (need 4.2+; 5.x tested) and `ffmpeg -version`.
   If Blender is missing, tell the user how to install it rather than guessing a path.
2. **Research proportions.** For a real place or object, look up its real dimensions
   (height, footprint, number of turns/floors/columns, orientation, materials) before
   modelling. Write them at the top of the script as named constants with a source
   comment. Getting the proportions right matters far more than detail.
3. **Write the scene script** next to the user's files (not in the skill folder), starting
   from the template below or from an example in `examples/`. One `build_*` function per
   part; constants at the top; CLI flags for the expensive steps.
4. **Build headless and check for errors** with `scripts/run_blender.sh scene.py`. It sets
   `--python-exit-code 1` (otherwise Blender exits 0 even when your script crashed) and
   prints only the useful lines.
5. **Look before you polish.** Render a fast still (Cycles 16-24 samples or EEVEE, ~960px)
   and actually open the image. For animations render 3 stills (start / middle / end) with
   `--stills`. Check: is the subject framed? Is anything missing (a boolean that silently
   failed), floating, inside out, overexposed or washed out? Fix and repeat. Expect 2-4
   rounds; the first render is rarely right.
6. **Final render** in the background (it takes minutes): Cycles for stills, EEVEE for
   animation (in testing, about 3 s per 720p frame in EEVEE, against minutes in Cycles on CPU).
   Then check the video with `scripts/contact_sheet.sh video.mp4` and look at the sheet.
7. **Deliver**: send the image/video, the `.blend` and the script, open the `.blend` in the
   GUI if the user wants to see it (`setsid nohup blender file.blend >/dev/null 2>&1 &`), and
   tell them which constants to change for common tweaks and how to re-run.

## Script template

```python
import os, sys, math
sys.path.insert(0, "/abs/path/to/blender-procedural-scenes/scripts")
import bpyk as K
from mathutils import Vector

def main():
    out = K.here(__file__)                       # or --out DIR
    K.reset_scene()
    K.ground(K.mat_sand())
    brick = K.mat_mudbrick("Brick")
    K.collection("Landmark")
    tower, top_z, _ = K.helix_ramp_tower("Tower", r0=16, turns=5, height=43, z0=3, mat=brick)
    K.sky_and_sun(K.option("--preset", "golden"))
    cam, target = K.camera_rig(lens=32)
    cam.location, target.location = (78, 46, 9), (0, 0, 25)
    K.setup_render("CYCLES", (1600, 900), samples=K.option("--samples", 96, int))
    K.save(os.path.join(out, "scene.blend"))
    if K.flag("--still"):
        K.render_still(os.path.join(out, "scene.png"))

if __name__ == "__main__":      # lets other scripts import your build_* functions
    main()
```

Run: `scripts/run_blender.sh scene.py -- --still --samples 16`.

## The library at a glance (`scripts/bpyk.py`)

Read the docstrings in the file for parameters; this is the map.

| Need | Use |
|---|---|
| Boxes, cylinders/cones, spheres, rings | `box` (with `bevel`), `frustum`, `sphere`, `torus` |
| Anything round with a profile (dome, column, vase, pavilion) | `lathe([(r, z), ...])` |
| Spiral tower with outside ramp | `helix_ramp_tower` (CW/CCW, batter, turns) |
| Swept surfaces of your own (ramps, ribbons, leaves) | `sweep_strip(bm, rows)` |
| Doors, windows, niches | `arch_prism` + `boolean_cut`, or `ring_of_arches` / `row_of_arches` |
| Materials without UVs | `mat_mudbrick`, `mat_stone`, `mat_metal` (gold/bronze/copper/silver/iron, wear, ridges), `mat_sand`, `mat_solid`, `mat_emission` |
| Sky + sun | `sky_and_sun("noon"/"morning"/"golden"/"sunset"/"dusk"/"night")` |
| Statue or person that poses | `figure(style="king"/"robe"/"tunic", scale=, pedestal=)` + `pose` / `perform` with `POSES` |
| Town around a landmark | `city(keep_out=..., corridors=...)`, or `house`, `palm`, `scatter_points` |
| Camera | `camera_rig` + `camera_keys` (fly-through) or `turntable` (orbit loop) |
| Render | `setup_render("EEVEE"/"CYCLES")`, `render_still`, `render_stills`, `render_animation` |

Not covered: organic characters with skinned meshes, cloth, fluids, physics. For those,
write plain bpy and read `references/blender-api-notes.md` first. The rigid `figure` is
deliberately a stylised statue; say so to the user rather than promising realism.

## Making things look right

These are the problems that came up repeatedly, and their fixes:

- **Washed-out, beige, low-contrast render**: the sky is too strong. Use the presets (they
  pair sky strength with sun energy), AgX "Medium High Contrast", exposure about -0.3.
- **Metal looks white or flat**: flat faces mirror the bright sky. Raise roughness (0.5+)
  and darken the colour on flat parts (beards, trims), or bevel them.
- **A boolean did nothing**: the cutter's normals were inverted, or it did not fully cross
  the surface. `arch_prism` recalculates normals; make cutters deeper than the wall.
- **Subject hidden behind set dressing**: keep sight-lines open with `city(corridors=...)`
  along the camera path, and keep the camera above walls.
- **Facing the wrong way**: figures face local -Y; pass `facing=` as a world direction
  toward the camera. Check a still: you should see the face, not the hair block.
- **Scale**: work in metres. A person is 1.8 m; monuments are tens of metres; put the
  camera 1.5-2x the subject's height away with a 28-35 mm lens for a monumental look.
- **Animation feels robotic**: hold poses (repeat a pose at a later frame), ease between
  keys (the default Bezier), stagger head and arms, and move the camera slowly while the
  subject moves (a reveal from close-up to wide shot works well).

## Reference files

- `references/blender-api-notes.md`: Blender 5.x API changes and headless gotchas (engine
  names, `use_nodes`, sky types, video output, layered actions, context overrides). Read it
  when writing bpy code that the library does not cover, or when you see an AttributeError.
- `references/modeling-recipes.md`: the math behind the helix ramp, arches, the statue rig
  and the camera reveal, plus recipes for other landmarks (ziggurat, pyramid, dome, minaret,
  colonnade). Read it when building a new kind of structure.
- `examples/malwiya.py`: the spiral minaret of Samarra (still or turntable).
- `examples/king_statue.py`: an animated golden statue raising its hands in front of the
  Malwiya, with a city, palms and a camera reveal. Shows how scenes import each other.
- `tests/smoke_test.py`: calls every helper; run it after changing the library.
