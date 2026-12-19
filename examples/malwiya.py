"""
The Malwiya - spiral minaret of the Great Mosque of Samarra, Iraq (848-851 AD).

    ../scripts/run_blender.sh malwiya.py                       # build + save malwiya.blend
    ../scripts/run_blender.sh malwiya.py -- --still            # + Cycles still malwiya.png
    ../scripts/run_blender.sh malwiya.py -- --turntable        # + 10 s orbit malwiya.mp4
    options: --preset golden|noon|sunset|night   --res 1920x1080   --out DIR

Approximate real dimensions: square base 33 x 33 x 3 m, 52 m total height,
5 counter-clockwise turns, ramp ~2 m wide, round pavilion with arched niches on top.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import bpyk as K  # noqa: E402

BASE_SIDE, BASE_H = 33.0, 3.0
PAV_R, PAV_H = 3.0, 6.0
START = -math.pi / 2          # ramp starts on the south side


def build_malwiya(brick, brick_old):
    K.collection("Malwiya")
    plinth = K.box("Plinth", (BASE_SIDE, BASE_SIDE, BASE_H), (0, 0, BASE_H / 2), brick_old)
    h = BASE_SIDE / 2
    for a, b in (((-h, h), (h, h)), ((h, -h), (-h, -h)), ((h, h), (h, -h)), ((-h, -h), (-h, h))):
        K.row_of_arches(plinth, a, b, 9, 1.6, 2.1, 0.7, z=0.35)

    tower, top_z, _ = K.helix_ramp_tower("Spiral", r0=16.0, ramp_w=2.0, batter=0.3, turns=5,
                                         height=43.0, z0=BASE_H, start_angle=START, mat=brick)
    pav = K.frustum("Pavilion", PAV_R, PAV_R, top_z, top_z + PAV_H, brick, segments=64)
    inner = K.frustum("PavilionHollow", PAV_R - 0.7, PAV_R - 0.7, top_z + 0.8, top_z + PAV_H - 0.4)
    K.boolean_cut(pav, [inner])
    K.ring_of_arches(pav, PAV_R, 8, 1.3, 3.4, 0.9, z=top_z + 0.8, start_angle=START, through=(0,))
    K.frustum("PavilionCornice", PAV_R + 0.15, PAV_R + 0.15, top_z + PAV_H - 0.35, top_z + PAV_H,
              brick, segments=64)

    # straight ramp from the ground up to the plinth, south side
    import bmesh
    bm = bmesh.new()
    w, y0, y1 = 2.3, -h - 14, -h
    v = [bm.verts.new(p) for p in ((-w / 2, y0, 0), (w / 2, y0, 0), (w / 2, y1, 0), (-w / 2, y1, 0),
                                   (-w / 2, y1, BASE_H), (w / 2, y1, BASE_H))]
    for f in ((0, 1, 5, 4), (0, 4, 3), (1, 2, 5), (3, 4, 5, 2), (0, 3, 2, 1)):
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    K.from_bmesh("ApproachRamp", bm, brick_old)
    return top_z + PAV_H


def build_mosque_wall(mat, y=-(BASE_SIDE / 2 + 27.0)):
    """Part of the Great Mosque's north wall with half-round buttress towers and a gate."""
    K.collection("Mosque")
    wall = K.box("MosqueWall", (160, 2.6, 10.5), (0, y - 1.3, 5.25), mat)
    gate = K.arch_prism("Gate", 4.0, 7.0, 5.0)
    gate.location = (0, y - 1.3, 0)
    K.boolean_cut(wall, [gate])
    for k in range(-5, 6):
        K.frustum(f"WallTower{k + 5}", 2.1, 2.1, 0, 11.1, mat, segments=32).location = (k * 15.0, y, 0)


def main():
    out = K.here(__file__)
    K.reset_scene()
    brick = K.mat_mudbrick("MudBrick", (0.50, 0.33, 0.18))
    brick_old = K.mat_mudbrick("MudBrick_Weathered", (0.44, 0.31, 0.19))
    K.ground(K.mat_sand())
    height = build_malwiya(brick, brick_old)
    build_mosque_wall(brick_old)
    K.sky_and_sun(K.option("--preset", "golden"))
    cam, target = K.camera_rig(lens=32)
    cam.location, target.location = (78, 46, 9), (-4, -6, 25)
    res = tuple(int(x) for x in K.option("--res", "1600x900").split("x"))
    print(f"[bpyk] Malwiya height ~{height:.1f} m")

    if K.flag("--turntable"):
        K.turntable(cam, target, radius=95, height=14, look_z=22, frames=240, start_deg=30)
        K.setup_render("EEVEE", res)
        K.save(os.path.join(out, "malwiya.blend"))
        K.render_animation(os.path.join(out, "malwiya.mp4"))
        return
    K.setup_render("CYCLES", res, samples=K.option("--samples", 96, int))
    K.save(os.path.join(out, "malwiya.blend"))
    if K.flag("--still"):
        K.render_still(os.path.join(out, "malwiya.png"))


if __name__ == "__main__":
    main()
