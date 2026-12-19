"""
A colossal golden statue of a Mesopotamian king (Nimrod of legend) raising his hands over
his kingdom, with the Malwiya of Samarra behind him. 10 s animation.

    ../scripts/run_blender.sh king_statue.py -- --stills     # 3 test frames (~30 s)
    ../scripts/run_blender.sh king_statue.py -- --render     # full MP4 (~10 min on CPU EEVEE)
    options: --preset golden|sunset|...   --metal gold|bronze|silver   --res 1920x1080   --out DIR

Builds on examples/malwiya.py (imported, so the tower is identical).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
sys.path.insert(0, HERE)
import bpyk as K  # noqa: E402
from mathutils import Vector  # noqa: E402

FRAMES = 240
STATUE = Vector((44, 27, 0))
FACING = Vector((33, 20, 0)).normalized()     # toward the viewer
SCALE = 6.0                                   # 1.8 m figure x6 -> ~11 m + 4 m pedestal


def main():
    import malwiya as M     # reuse the tower builders (malwiya.main() is not run on import)
    out = K.here(__file__)
    K.reset_scene()
    brick = K.mat_mudbrick("MudBrick", (0.50, 0.33, 0.18))
    brick_old = K.mat_mudbrick("MudBrick_Weathered", (0.44, 0.31, 0.19))
    K.ground(K.mat_sand())
    M.build_malwiya(brick, brick_old)
    M.build_mosque_wall(brick_old)

    metal = K.option("--metal", "gold")
    K.collection("Statue")
    rig = K.figure("King", STATUE, FACING, SCALE, style="king",
                   body=K.mat_metal("StatueMetal", metal),
                   accent=K.mat_metal("StatueBeard", metal, rough=(0.5, 0.7), wear=0.8, ridges=0.8),
                   pedestal=K.mat_stone("Pedestal"))
    K.perform(rig, [(1, "rest"), (40, "rest"), (95, "arms_half"), (140, "arms_raised"),
                    (FRAMES, "arms_raised")])

    cam_end = STATUE + FACING * 70
    K.city(houses=70, palms=45, keep_out=[((0, 0), 22), ((STATUE.x, STATUE.y), 8)],
           corridors=[((0, 0), tuple(cam_end.xy), 8)], wall_mats=[brick_old,
           K.mat_solid("Plaster", (0.62, 0.5, 0.36), 0.95)])

    K.sky_and_sun(K.option("--preset", "golden"))
    cam, target = K.camera_rig(lens=28)
    side = Vector((-FACING.y, FACING.x, 0))
    head = STATUE + Vector((0, 0, 4.0 + 1.75 * SCALE))
    K.camera_keys(cam, target, [
        (1,      STATUE + FACING * 13 + side * 4 + Vector((0, 0, 2)), head),
        (130,    STATUE + FACING * 30 - side * 6 + Vector((0, 0, 5)), STATUE * 0.75 + Vector((0, 0, head.z + 2))),
        (FRAMES, STATUE + FACING * 62 - side * 14 + Vector((0, 0, 9)), STATUE * 0.45 + Vector((0, 0, 22))),
    ])

    res = tuple(int(x) for x in K.option("--res", "1280x720").split("x"))
    K.setup_render("EEVEE", res, frames=(1, FRAMES))
    K.save(os.path.join(out, "king_statue.blend"))
    if K.flag("--stills"):
        K.render_stills(os.path.join(out, "king_statue"), (1, 110, FRAMES))
    if K.flag("--render"):
        K.render_animation(os.path.join(out, "king_statue.mp4"))


if __name__ == "__main__":
    main()
