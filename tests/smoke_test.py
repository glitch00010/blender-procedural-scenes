"""
Exercise every public bpyk helper and render one small still per sky preset.

    scripts/run_blender.sh tests/smoke_test.py -- --out /tmp/bpyk-test
Fails (non-zero exit) on any exception.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import bpyk as K  # noqa: E402
import bpy  # noqa: E402

out = K.here(__file__)
K.reset_scene()
stone = K.mat_stone("Stone")
marble = K.mat_stone("Marble", (0.75, 0.74, 0.72), (0.92, 0.91, 0.9), 0.35)
K.ground(K.mat_sand())

# geometry
dome = K.lathe("Dome", [(0, 14), (3, 13.2), (4.6, 11), (5, 8), (5, 0)], marble)
K.ring_of_arches(dome, 5, 8, 1.4, 3.0, 1.2, z=0.0, through=(0, 4))
K.torus("Ring", 5.1, 0.2, (0, 0, 8), stone)
K.box("Bevelled", (3, 3, 1), (12, 0, 0.5), stone, bevel=0.15)
tower, top, r = K.helix_ramp_tower("CW_Tower", r0=6, ramp_w=1.2, batter=0.2, turns=3, height=14,
                                   direction=-1, seg_per_turn=64, mat=stone)
tower.location = (-18, 0, 0)
assert len(tower.data.polygons) > 0 and top == 14

# figures: every pose, both styles, layered poses
names = list(K.POSES)
for i, p in enumerate(names):
    style = ("king", "robe", "tunic")[i % 3]
    rig = K.figure(f"Fig{i}", (-20 + i * 4.5, -14, 0), (0, -1, 0), 1.0, style=style,
                   body=K.mat_metal(f"M{i}", list(K.METALS)[i % len(K.METALS)]))
    K.pose(rig, [p, "step"] if style == "tunic" else p)
K.perform(rig, [(1, "rest"), (20, "arms_raised"), (40, ["bless", "step"])])
assert bpy.context.scene.frame_end >= 40

# set dressing
K.city(houses=8, palms=6, rmin=30, rmax=60, keep_out=[((0, 0), 10)],
       corridors=[((0, 0), (0, -80), 6)], seed=3)
K.mat_emission("Torch")

# camera + render
cam, target = K.camera_rig(lens=24)
K.turntable(cam, target, radius=45, height=8, look_z=4, frames=48, start_deg=-90)
bpy.context.scene.frame_set(1)
K.setup_render("EEVEE", (640, 360), samples=8)
for preset in K.SKY_PRESETS:
    K.sky_and_sun(preset)
    K.render_still(os.path.join(out, f"smoke_{preset}.png"), frame=12)
    for ob in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(ob, do_unlink=True)
K.save(os.path.join(out, "smoke_test.blend"))
print("[bpyk] SMOKE TEST PASSED")
