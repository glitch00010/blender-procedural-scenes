# Blender API notes (4.2 to 5.3) and headless gotchas

Things that broke or surprised us, with the fix. `bpyk.py` already handles all of these;
this file is for when you write bpy code yourself.

## Running headless

- `blender --background --python x.py` **exits 0 even if the script raises**. Add
  `--python-exit-code 1` (or use `scripts/run_blender.sh`).
- Pass your own arguments after `--`: `blender -b --python x.py -- --still`. Read them from
  `sys.argv[sys.argv.index("--") + 1:]`.
- Open a base file first by putting it before `--python`: `blender -b base.blend --python x.py`.
- Inside a `--python` script, `__name__ == "__main__"` and `__file__` are set, so you can
  guard `main()` and import other scene scripts as modules.
- EEVEE renders headless on Linux when a display/GPU is reachable (tested on X11/Wayland
  desktops). On a server without a GPU, use Cycles on CPU.
- Render output is very chatty (`Fra:` lines). Redirect to a log and grep.

## Renamed or changed APIs

| Topic | 4.x | 5.x |
|---|---|---|
| EEVEE engine id | `BLENDER_EEVEE_NEXT` (4.2-4.4) | `BLENDER_EEVEE` |
| Material/world nodes | set `use_nodes = True` | node tree always exists; `use_nodes` deprecated (warning) |
| Sky texture types | `NISHITA`, `HOSEK_WILKIE`, `PREETHAM` | `MULTIPLE_SCATTERING`, `SINGLE_SCATTERING` (Nishita) |
| Video output | `image_settings.file_format = "FFMPEG"` | also set `image_settings.media_type = "VIDEO"` first |
| Auto smooth | mesh `use_auto_smooth` (removed in 4.1) | `bpy.ops.object.shade_auto_smooth(angle=)` (4.1+) |
| Action F-curves | `action.fcurves` | layered actions: `action.layers[].strips[].channelbags[].fcurves` |
| Mix node | `ShaderNodeMix`, colour inputs are `inputs[6]`/`[7]`, output `outputs[2]` | same |

Pattern for version-proof setters: try each candidate in order and catch `TypeError`
(enum value not found) or `AttributeError`.

```python
for name in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scene.render.engine = name; break
    except TypeError:
        continue
```

## Operators need context

`bpy.ops.*` acts on the active/selected object and fails or does the wrong thing in
background mode without it. Prefer bmesh and the data API for geometry. When an operator is
unavoidable (applying modifiers, shade auto smooth), use a context override:

```python
with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
    bpy.ops.object.modifier_apply(modifier="cut")
```

## Booleans

- Use `solver = "EXACT"`. A cutter with inverted normals subtracts **nothing**, with no
  error. Always `bmesh.ops.recalc_face_normals` on hand-built cutters.
- The cutter must pass fully through the surface it opens; coplanar faces cause artefacts.
  Make cutters a bit deeper than the wall and offset them slightly.
- Apply booleans and delete the cutters for final geometry, or set `cutter.hide_render = True`
  if you keep them live.

## Lights and colour

- A SUN lamp shines along its local -Z. To make light come from azimuth `az` at elevation
  `el`: `rotation_euler = (radians(90 - el), 0, radians(az) - pi/2)`.
- With a physical sky, a background strength of 0.15-0.3 plus a sun of 3-4 W/m² looks
  natural. Higher sky strength makes everything look washed out.
- View transform `AgX` with look `AgX - Medium High Contrast` gives good daylight contrast.

## Parenting

- `child.parent = empty` with no inverse matrix means `child.location` is in the parent's
  local space, which is what you want when building rigs from scratch (set locations after
  parenting, in parent units).
- Parenting to an empty that is scaled ×6 scales the children too: model the figure at
  1.8 m and scale the figure empty.

## Video

- H.264 in MP4: `ffmpeg.format = "MPEG4"`, `ffmpeg.codec = "H264"`,
  `ffmpeg.constant_rate_factor = "HIGH"`.
- Check a finished video without watching it: `ffprobe` for frame count and length, then
  `scripts/contact_sheet.sh` and look at the frames.
