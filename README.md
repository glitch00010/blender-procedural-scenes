# blender-procedural-scenes

A [Claude skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview) and a
small Python toolkit for building 3D scenes, landmarks, statues and short animations in
**Blender, entirely from code**. Claude writes the scene script, renders it headless, looks at
the result, fixes it, and hands you the image, the video and the `.blend` file.

![The Malwiya of Samarra](assets/malwiya.png)

![Golden king statue raising his hands in front of the Malwiya](assets/king_statue.gif)

## What's inside

```
SKILL.md                     instructions Claude follows (workflow, pitfalls, library map)
scripts/bpyk.py              the toolkit: geometry, materials, sky, statue rig, city, camera, render
scripts/run_blender.sh       run a scene headless; fails loudly if the Python script fails
scripts/contact_sheet.sh     turn a video into one review image, or into a README GIF
references/                  Blender 4.2-5.3 API notes and modelling recipes
examples/malwiya.py          the spiral minaret of Samarra, Iraq (still or turntable)
examples/king_statue.py      animated golden statue + city + camera reveal (10 s MP4)
tests/smoke_test.py          calls every helper and renders all sky presets
```

### Toolkit highlights (`bpyk`)

- **Geometry without operators:** `box`, `frustum`, `sphere`, `torus`, `lathe` (domes,
  columns), `helix_ramp_tower` (spiral ramps, clockwise or counter-clockwise),
  `arch_prism` + `boolean_cut`, `ring_of_arches`, `row_of_arches`.
- **Procedural materials that need no UVs:** mud brick with courses, stone, sand, gold,
  bronze, copper, silver or iron with wear and patina, beard/hair ridges, emission.
- **Sky presets:** `noon`, `morning`, `golden`, `sunset`, `dusk`, `night` (physical sky
  plus a matching sun lamp and AgX colour).
- **Posable statue rig:** `figure(style="king" | "robe" | "tunic")` with optional pedestal
  and inlaid eyes, 10 named poses (`arms_raised`, `bless`, `point`, `salute`, `bow`,
  `step`…), layering, and `perform()` for timelines.
- **Set dressing:** `city()` scatters mud-brick houses and palm groves while keeping
  landmarks and camera sight-lines clear.
- **Camera:** look-at rig, keyframed fly-throughs, constant-speed turntables.
- **Render:** EEVEE or Cycles (uses the GPU when one is found), PNG stills, H.264 MP4,
  engine and API differences between Blender 4.2 and 5.x handled for you.

![All sky presets](assets/sky_presets.png)

## Install the skill

**Claude Code:** clone into your skills folder.

```bash
git clone https://github.com/glitch00010/blender-procedural-scenes ~/.claude/skills/blender-procedural-scenes
```

**Claude apps:** download the repo as a ZIP and upload it in *Settings → Capabilities → Skills*.

Then ask for something like *"Build the Leaning Tower of Pisa in Blender and render it at
sunset"* or *"Make a Blender animation of a bronze statue that bows, with a turntable camera"*.

Needs **Blender 4.2+** (developed on 5.3) and **ffmpeg** on the machine that runs the scripts.

## Use the toolkit without Claude

```bash
cd examples
../scripts/run_blender.sh malwiya.py -- --still                 # Cycles still
../scripts/run_blender.sh malwiya.py -- --turntable --preset sunset
../scripts/run_blender.sh king_statue.py -- --stills            # 3 quick test frames
../scripts/run_blender.sh king_statue.py -- --render --metal bronze
../scripts/contact_sheet.sh king_statue.mp4                     # review the video at a glance
```

All scripts accept `--out DIR` and `--res WIDTHxHEIGHT`.

A minimal scene:

```python
import sys; sys.path.insert(0, "/path/to/blender-procedural-scenes/scripts")
import bpyk as K

K.reset_scene()
K.ground(K.mat_sand())
K.helix_ramp_tower("Tower", r0=14, turns=4, height=30, mat=K.mat_mudbrick("Brick"))
rig = K.figure("Statue", (25, 0, 0), facing=(1, -1, 0), scale=3, pedestal=K.mat_stone("Stone"))
K.perform(rig, [(1, "rest"), (60, "arms_raised"), (120, "bless")])
K.sky_and_sun("sunset")
cam, target = K.camera_rig()
K.turntable(cam, target, radius=70, height=12, look_z=12, frames=120)
K.setup_render("EEVEE", (1280, 720))
K.render_animation("/tmp/scene.mp4")
```

## Limits

The statue rig is stylised and built from rigid parts: great for monuments, puppets and
low-poly characters, not for realistic people. There is no cloth, fluid or physics, and no
character skinning.

## About the examples

The Malwiya (ملوية) is the 52 m spiral minaret of the Great Mosque of Samarra, Iraq,
built 848-851 AD. Proportions are approximate. The king statue is an imaginative scene
(the legendary King Nimrod of Mesopotamia), not a historical artefact.

## License

MIT
