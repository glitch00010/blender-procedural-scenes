# Modelling recipes

How the library's builders work, and how to build other landmarks with the same parts.
All units are metres; Z is up; the ground is z = 0.

## Contents
1. Helix ramp tower (Malwiya)
2. Arches, doors and niches
3. Lathe shapes: domes, columns, minarets
4. Other landmarks
5. The statue rig and posing
6. Camera moves that work
7. Set dressing

## 1. Helix ramp tower

An outside ramp that winds up a tapering core. Parameterise by the unwrapped angle
φ ∈ [0, 2π·turns]:

- outer radius of the ramp `r(φ) = r0 − (ramp_w + batter)·φ/2π`
- ramp height `z(φ) = z0 + pitch·φ/2π`, with `pitch = height / turns`

Sweep a 3-point profile along φ: ramp outer edge `(r, z)` → ramp inner edge `(r − w, z)` →
top of the wall `(r − w − batter, z + pitch)`. That last point is exactly the outer edge
of the ramp one turn higher, so consecutive turns share vertices and the surface closes.
Add a "foot" wall under the first turn, clamp the wall top to the final height, and cap
the top with a triangle fan. `direction=-1` mirrors it (clockwise); reverse the row order
so normals still face outward.

Malwiya values: r0 16, ramp 2.0, batter 0.3, 5 turns, 43 m spiral on a 3 m plinth, 6 m
pavilion of radius 3 → 52 m total.

## 2. Arches, doors and niches

`arch_prism(width, height, depth)` is a rectangle with a semicircular top extruded along Y,
origin at the bottom-centre. Rotate it so its depth axis is the wall normal, then subtract it.

- Wall facing direction angle `a` (normal pointing outward): `rotation_euler.z = a − π/2`
  for round walls (`ring_of_arches`), or the wall's own direction for straight ones
  (`row_of_arches`).
- Niche (blind arch): depth about 0.3-0.5 m into the wall, cutter depth twice that, centred
  on the face.
- Door: cutter deeper than the wall and starting at floor level. Hollow the inside first
  (subtract a smaller cylinder or box) so the door opens into a room.
- Pointed (Islamic/Gothic) arch: build your own profile with two arcs whose centres are
  offset sideways by ~width/4, then extrude like `arch_prism`.

## 3. Lathe shapes

`lathe([(r, z), ...])` revolves a profile around Z. Start or end the profile at r = 0 to
close it.

- Onion dome: `[(0,10),(0.6,9.6),(2.6,8),(3.2,6.5),(2.8,5.2),(2.5,5)]` on a drum.
- Hemispherical dome: points `(R·cos t, R·sin t)` for t from 90° to 0°.
- Column with base and capital: `[(0,0),(0.6,0),(0.6,0.3),(0.45,0.4),(0.4,5.6),(0.5,5.8),(0.6,6),(0,6)]`.
- Cylindrical minaret with balconies: a long `frustum`, plus `torus` rings or lathed
  corbels at each balcony height, and a small dome plus spire on top.

## 4. Other landmarks with the same parts

- **Ziggurat (Ur):** 3 stacked `box` terraces, each smaller and set back, with a straight
  stair (sloped box or a sweep) up the front, using `mat_mudbrick`.
- **Step / Egyptian pyramid:** stacked boxes, or one 4-sided `frustum(r0, 0, segments=4)`
  rotated 45° for a smooth pyramid.
- **Lighthouse or round keep:** `frustum` with a slight taper, `ring_of_arches` for windows,
  a `torus` gallery, a lathed lamp room with `mat_emission` glass.
- **Colonnade / temple:** a lathed column copied along a line (use a loop; consider
  instancing by linking the same mesh data to many objects: `bpy.data.objects.new(name, mesh)`).
- **Castle wall:** long `box` + `frustum` towers every N metres + crenellations: a row of
  small boxes along the top.

## 5. Statue rig

`figure()` builds body parts as separate meshes, parented to pivot empties:

```
root (location, facing) ─ pedestal steps
  └ figure (scale) ─ robe/tunic, torso, belt, neck
      ├ head pivot ─ head, eyes, beard, crown/hair
      ├ shoulder_R/L ─ upper arm ─ elbow_R/L ─ forearm, hand
      └ hip_R/L ─ thigh ─ knee_R/L ─ shin, foot      (style="tunic" only)
```

Rotating a pivot moves everything below it; keyframing pivots animates the figure. This is
much more robust headless than armatures with weight painting, and good enough for
statues, puppets and low-poly characters.

Pose conventions (degrees): shoulder Y swings the arm sideways (−90 horizontal, −150 above
the head), shoulder X swings it forward (−90 points ahead), elbow X bends the forearm
forward. Side-less entries are written for the figure's left and mirrored; `_R`/`_L` entries
set one side. Layer poses with lists: `["arms_raised", "step"]`.

A good gesture animation: hold `rest` (1-40), pass through an intermediate pose
(`arms_half`, 95), arrive (`arms_raised`, 140), hold to the end. Tilt the head slightly
after the arms start, not with them.

## 6. Camera moves that work

- **Reveal:** start close and low looking up at the subject's face (scale and drama), pull
  back and up to a wide shot that shows the setting. Three keys with Bezier easing.
- **Turntable:** `turntable()` parents the camera to a spinning empty for constant speed; a
  full 360° loops cleanly.
- Keep the look-at target moving between keys too, otherwise the framing snaps.
- Lens: 24-28 mm close to big subjects, 32-50 mm for wide establishing shots.

## 7. Set dressing

`city()` scatters flat-roofed houses and palms in a ring, avoiding `keep_out` circles
(landmark footprints) and `corridors` (the line from the camera's end position to the
subject). Without corridors a house will block the shot. Vary materials between
mud brick and plaster, sizes 6-14 m, heights 3.5-7.5 m; 40% get a roof room.
