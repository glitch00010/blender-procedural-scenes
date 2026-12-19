"""
bpyk - a small procedural-scene toolkit for Blender (tested on Blender 5.3, works on 4.2+).

Import it from a script that Blender runs:

    import sys, os
    sys.path.insert(0, "/path/to/blender-procedural-scenes/scripts")
    import bpyk as K

Everything builds with bmesh/data API (no bpy.ops for geometry), so it runs headless
(`blender --background --python my_scene.py`) and is deterministic.

Sections
    CLI / files        args(), flag(), option(), here()
    Scene              reset_scene(), collection(), empty(), save()
    Geometry           box, frustum, sphere, torus, lathe, sweep_strip, helix_ramp_tower,
                       arch_prism, boolean_cut, ring_of_arches, row_of_arches, smooth_by_angle
    Materials          material, mat_solid, mat_mudbrick, mat_metal, mat_stone, mat_sand,
                       mat_emission
    Environment        sky_and_sun (presets), ground
    Figures            figure(), pose(), POSES  - rigid statue/person rig driven by pivot empties
    Set dressing       scatter_points, house, palm, city
    Camera             camera_rig, camera_keys, turntable
    Render             setup_render, render_stills, render_animation
"""
import bpy
import bmesh
import math
import os
import random
import sys
from mathutils import Vector

# ============================================================== CLI / files


def args():
    """Arguments after `--` on the Blender command line."""
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def flag(name):
    return name in args()


def option(name, default=None, cast=str):
    a = args()
    if name in a and a.index(name) + 1 < len(a):
        return cast(a[a.index(name) + 1])
    return default


def here(script_file=None):
    """Output folder: --out DIR, else the folder of the running script, else cwd."""
    out = option("--out")
    if out:
        os.makedirs(out, exist_ok=True)
        return os.path.abspath(out)
    if script_file:
        return os.path.dirname(os.path.abspath(script_file))
    return os.getcwd()


# ============================================================== scene


def reset_scene():
    """Delete every object and orphan data block: a clean, empty scene."""
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras,
                 bpy.data.worlds, bpy.data.curves, bpy.data.images, bpy.data.node_groups):
        for block in list(coll):
            if block.users == 0:
                coll.remove(block)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 1
    return sc


_ACTIVE = [None]


def collection(name):
    """Create (or reuse) a collection under the scene and make it the default target."""
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(coll)
    _ACTIVE[0] = coll
    return coll


def _link(ob, coll=None):
    (coll or _ACTIVE[0] or bpy.context.scene.collection).objects.link(ob)
    return ob


def empty(name, loc=(0, 0, 0), parent=None, size=0.5, coll=None):
    e = _link(bpy.data.objects.new(name, None), coll)
    e.empty_display_size = size
    e.location = loc
    if parent:
        e.parent = parent
    return e


def from_bmesh(name, bm, mat=None, parent=None, smooth=False, coll=None):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = _link(bpy.data.objects.new(name, me), coll)
    if mat:
        ob.data.materials.append(mat)
    if parent:
        ob.parent = parent
    return ob


def save(path):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path))
    print("[bpyk] saved", path)


# ============================================================== geometry


def box(name, size, loc=(0, 0, 0), mat=None, parent=None, bevel=0.0):
    """Axis-aligned box. size=(x,y,z), loc = its centre. bevel>0 rounds the edges."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bevel, segments=2,
                        affect="EDGES", profile=0.5)
    return from_bmesh(name, bm, mat, parent, smooth=bevel > 0)


def frustum(name, r0, r1, z0, z1, mat=None, parent=None, sx=1.0, sy=1.0, segments=40, cap=True):
    """Cylinder/cone along Z from z0 (radius r0) to z1 (radius r1); sx/sy make it oval."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, segments=segments, radius1=r0, radius2=r1,
                          depth=z1 - z0)
    bmesh.ops.translate(bm, vec=(0, 0, (z0 + z1) / 2), verts=bm.verts)
    bmesh.ops.scale(bm, vec=(sx, sy, 1), verts=bm.verts)
    return from_bmesh(name, bm, mat, parent, smooth=True)


def sphere(name, r, loc=(0, 0, 0), mat=None, parent=None, scale=(1, 1, 1), segments=32):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=segments // 2, radius=r)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    return from_bmesh(name, bm, mat, parent, smooth=True)


def torus(name, R, r, loc=(0, 0, 0), mat=None, parent=None, major=48, minor=12, sx=1.0, sy=1.0):
    """Ring in the XY plane (bands, belts, crowns, column rings)."""
    bm = bmesh.new()
    rows = []
    for i in range(major):
        a = 2 * math.pi * i / major
        row = []
        for j in range(minor):
            b = 2 * math.pi * j / minor
            rr = R + r * math.cos(b)
            row.append(bm.verts.new((rr * math.cos(a) * sx + loc[0], rr * math.sin(a) * sy + loc[1],
                                     r * math.sin(b) + loc[2])))
        rows.append(row)
    for i in range(major):
        for j in range(minor):
            a, b = rows[i], rows[(i + 1) % major]
            bm.faces.new((a[j], b[j], b[(j + 1) % minor], a[(j + 1) % minor]))
    return from_bmesh(name, bm, mat, parent, smooth=True)


def lathe(name, profile, mat=None, parent=None, segments=48, loc=(0, 0, 0)):
    """Revolve a 2D profile [(radius, z), ...] around Z. Great for domes, columns, vases,
    pavilions. Points with radius 0 close the top/bottom."""
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in profile]
    edges = [bm.edges.new((a, b)) for a, b in zip(vs, vs[1:])]
    bmesh.ops.spin(bm, geom=vs + edges, cent=(0, 0, 0), axis=(0, 0, 1),
                   angle=2 * math.pi, steps=segments, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    return from_bmesh(name, bm, mat, parent, smooth=True)


def sweep_strip(bm, rows):
    """Add quads between consecutive rows of points (same length) to bm.
    The basic building block for any swept surface: ramps, walls, ribbons, leaves."""
    prev = None
    for row in rows:
        cur = [bm.verts.new(p) for p in row]
        if prev:
            for j in range(len(cur) - 1):
                bm.faces.new((prev[j], prev[j + 1], cur[j + 1], cur[j]))
        prev = cur


def helix_ramp_tower(name, r0=16.0, ramp_w=2.0, batter=0.3, turns=5, height=43.0, z0=0.0,
                     start_angle=-math.pi / 2, direction=1, seg_per_turn=256, mat=None):
    """Spiral tower with an outside ramp (Samarra's Malwiya, ziggurat-like towers, helter-skelters).

    The ramp's outer radius shrinks by (ramp_w + batter) every turn. A 3-point profile
    (ramp outer edge -> ramp inner edge -> top of the wall = next turn's ramp edge) is swept
    along the helix, so consecutive turns meet exactly and the mesh is closed.
    direction=1 is counter-clockwise seen from above, -1 clockwise.
    Returns (object, top_z, top_radius)."""
    pitch = height / turns
    step = ramp_w + batter
    top_core = r0 - turns * step - ramp_w
    if top_core < 0.5:
        raise ValueError(
            f"helix_ramp_tower: the core at the top would be {top_core:.2f} m wide - the ramp "
            f"runs past the centre. Use r0 >= {turns * step + ramp_w + 1.5:.1f}, fewer turns, "
            f"or a narrower ramp_w/batter.")
    phi_end = turns * 2 * math.pi
    z_end = z0 + height

    def r_out(phi):
        return r0 - step * phi / (2 * math.pi)

    def z_at(phi):
        return z0 + pitch * phi / (2 * math.pi)

    def P(r, phi, z):
        a = start_angle + direction * phi
        return (r * math.cos(a), r * math.sin(a), z)

    bm = bmesh.new()
    n = seg_per_turn * turns
    ramp, wall, foot = [], [], []
    for i in range(n + 1):
        phi = phi_end * i / n
        ro, z = r_out(phi), z_at(phi)
        z2 = min(z + pitch, z_end)
        r2 = ro - ramp_w - batter * (z2 - z) / pitch
        ramp.append([P(ro, phi, z), P(ro - ramp_w, phi, z)])
        wall.append([P(ro - ramp_w, phi, z), P(r2, phi, z2)])
        if phi <= 2 * math.pi + 1e-6:
            foot.append([P(ro + batter * (z - z0) / pitch, phi, z0), P(ro, phi, z)])
    if direction < 0:   # keep faces pointing outward
        ramp, wall, foot = ([r[::-1] for r in rows] for rows in (ramp, wall, foot))
    for rows in (ramp, wall, foot):
        sweep_strip(bm, rows)
    edge = []
    for k in range(seg_per_turn + 1):
        phi = phi_end - 2 * math.pi + 2 * math.pi * k / seg_per_turn
        edge.append(P(r_out(phi) - ramp_w - batter * (z_end - z_at(phi)) / pitch, phi, z_end))
    c = bm.verts.new((0, 0, z_end))
    vs = [bm.verts.new(p) for p in edge]
    for a, b in zip(vs, vs[1:] + vs[:1]):
        try:
            bm.faces.new((c, a, b))
        except ValueError:
            pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = from_bmesh(name, bm, mat)
    smooth_by_angle(ob, 30)
    return ob, z_end, r_out(phi_end) - ramp_w


def arch_prism(name, width, height, depth, segments=16):
    """Cutter shaped like a round-topped arch (rectangle + semicircle), extruded along Y.
    Origin at the bottom-centre. Use with boolean_cut for doors, windows and niches."""
    bm = bmesh.new()
    rad = width / 2
    rect_h = max(height - rad, 0)
    pts = [(-rad, 0), (rad, 0), (rad, rect_h)]
    pts += [(rad * math.cos(t), rect_h + rad * math.sin(t))
            for t in (i / segments * math.pi for i in range(1, segments))]
    pts.append((-rad, rect_h))
    front = [bm.verts.new((x, -depth / 2, z)) for x, z in pts]
    back = [bm.verts.new((x, depth / 2, z)) for x, z in pts]
    bm.faces.new(front)
    bm.faces.new(back)
    n = len(pts)
    for i in range(n):
        bm.faces.new((front[i], front[(i + 1) % n], back[(i + 1) % n], back[i]))
    # Wrong normals make the EXACT boolean silently do nothing: always recalc.
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = from_bmesh(name, bm)
    ob.display_type = "WIRE"
    return ob


def boolean_cut(target, cutters, apply=True, solver="EXACT"):
    """Subtract every cutter from target. With apply=True the modifiers are applied and
    the cutters deleted (final geometry); with False they stay live and editable."""
    for c in cutters:
        m = target.modifiers.new("cut_" + c.name, "BOOLEAN")
        m.operation = "DIFFERENCE"
        m.object = c
        m.solver = solver
        c.hide_render = True
    if not apply:
        return target
    with bpy.context.temp_override(object=target, active_object=target,
                                   selected_objects=[target]):
        for m in list(target.modifiers):
            if m.type == "BOOLEAN":
                bpy.ops.object.modifier_apply(modifier=m.name)
    for c in cutters:
        bpy.data.objects.remove(c, do_unlink=True)
    return target


def ring_of_arches(target, radius, count, width, height, depth, z=0.0, center=(0, 0),
                   start_angle=0.0, through=()):
    """Cut `count` arched niches around a round object (towers, pavilions, domes' drums).
    Indices in `through` are cut deep, as real openings."""
    cutters = []
    for k in range(count):
        a = start_angle + k * 2 * math.pi / count
        c = arch_prism(f"{target.name}_arch{k}", width, height, depth * (4 if k in through else 1))
        c.location = (center[0] + radius * math.cos(a), center[1] + radius * math.sin(a), z)
        c.rotation_euler = (0, 0, a - math.pi / 2)
        cutters.append(c)
    return boolean_cut(target, cutters)


def row_of_arches(target, start, end, count, width, height, depth, z=0.0):
    """Cut `count` niches evenly along a straight wall face from point start to end (x, y)."""
    s, e = Vector((*start, 0)), Vector((*end, 0))
    d = e - s
    ang = math.atan2(d.y, d.x)
    cutters = []
    for k in range(count):
        p = s + d * ((k + 0.5) / count)
        c = arch_prism(f"{target.name}_niche{k}", width, height, depth)
        c.location = (p.x, p.y, z)
        c.rotation_euler = (0, 0, ang)
        cutters.append(c)
    return boolean_cut(target, cutters)


def smooth_by_angle(ob, degrees=30):
    """Smooth shading but keep hard edges sharper than `degrees`."""
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob],
                                   selected_editable_objects=[ob]):
        for op in ("shade_auto_smooth", "shade_smooth_by_angle"):
            try:
                getattr(bpy.ops.object, op)(angle=math.radians(degrees))
                return ob
            except Exception:
                continue
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


# ============================================================== materials


def material(name):
    """New material with a Principled BSDF node tree, on Blender 4.x and 5.x alike."""
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None or "Principled BSDF" not in mat.node_tree.nodes:
        mat.use_nodes = True          # needed before 5.0, deprecated after
    return mat, mat.node_tree.nodes, mat.node_tree.links, mat.node_tree.nodes["Principled BSDF"]


def mat_solid(name, rgb, rough=0.8, metallic=0.0):
    mat, n, l, b = material(name)
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    return mat


def _noise_ramp(n, l, dark, light, scale, detail=8, coord=None):
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    if coord is not None:
        l.new(coord, noise.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].color = (*light, 1)
    l.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    return noise, ramp


def _bump(n, l, bsdf, height_socket, strength=0.3, distance=0.05):
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = distance
    l.new(height_socket, bump.inputs["Height"])
    l.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return bump


def mat_mudbrick(name, rgb=(0.50, 0.33, 0.18), course=0.22, bump=0.25):
    """Sun-dried brick / adobe / sandstone with horizontal courses (object-space, so it
    works on any shape without UVs)."""
    mat, n, l, b = material(name)
    b.inputs["Roughness"].default_value = 0.92
    coord = n.new("ShaderNodeTexCoord").outputs["Object"]
    wave = n.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction, wave.wave_profile = "BANDS", "Z", "SAW"
    wave.inputs["Scale"].default_value = 0.16 / course
    wave.inputs["Distortion"].default_value = 0.4
    l.new(coord, wave.inputs["Vector"])
    r, g, bb = rgb
    noise, ramp = _noise_ramp(n, l, (r * .72, g * .68, bb * .62), (r * 1.12, g * 1.1, bb * 1.08), 0.6,
                              coord=coord)
    mix = n.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.15
    l.new(ramp.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = (0.85, 0.82, 0.78, 1)
    l.new(mix.outputs[2], b.inputs["Base Color"])
    add = n.new("ShaderNodeMath")
    add.operation = "ADD"
    l.new(wave.outputs["Fac"], add.inputs[0])
    l.new(noise.outputs["Fac"], add.inputs[1])
    _bump(n, l, b, add.outputs[0], bump)
    return mat


METALS = {   # light, dark (worn) base colours
    "gold":   ((0.85, 0.58, 0.22), (0.42, 0.30, 0.16)),
    "bronze": ((0.62, 0.38, 0.20), (0.18, 0.24, 0.17)),   # dark tone = green patina
    "copper": ((0.86, 0.45, 0.30), (0.20, 0.38, 0.32)),
    "silver": ((0.90, 0.90, 0.88), (0.45, 0.45, 0.45)),
    "iron":   ((0.45, 0.43, 0.42), (0.28, 0.16, 0.10)),   # dark tone = rust
}


def mat_metal(name, kind="gold", rough=(0.3, 0.55), wear=0.5, ridges=0.0):
    """Statue metal with worn patches. kind: gold, bronze, copper, silver, iron.
    wear 0..1 how much of the dark tone shows. ridges>0 adds horizontal curl bumps
    (beards, hair, fabric folds)."""
    light, dark = METALS[kind]
    mat, n, l, b = material(name)
    b.inputs["Metallic"].default_value = 1.0
    noise, ramp = _noise_ramp(n, l, light, dark, 4.0, 10)
    ramp.color_ramp.elements[0].position = 0.6 - 0.3 * wear
    ramp.color_ramp.elements[1].position = 0.9 - 0.25 * wear
    l.new(ramp.outputs["Color"], b.inputs["Base Color"])
    mr = n.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = rough
    l.new(noise.outputs["Fac"], mr.inputs["Value"])
    l.new(mr.outputs["Result"], b.inputs["Roughness"])
    if ridges > 0:
        wave = n.new("ShaderNodeTexWave")
        wave.bands_direction = "Z"
        wave.inputs["Scale"].default_value = 12.0
        wave.inputs["Distortion"].default_value = 3.0
        l.new(n.new("ShaderNodeTexCoord").outputs["Object"], wave.inputs["Vector"])
        _bump(n, l, b, wave.outputs["Fac"], ridges)
    return mat


def mat_stone(name, dark=(0.30, 0.22, 0.14), light=(0.42, 0.32, 0.21), rough=0.8):
    """Limestone / sandstone / marble-ish blocks (pass greys for granite, whites for marble)."""
    mat, n, l, b = material(name)
    b.inputs["Roughness"].default_value = rough
    noise, ramp = _noise_ramp(n, l, dark, light, 2.0, 12)
    l.new(ramp.outputs["Color"], b.inputs["Base Color"])
    _bump(n, l, b, noise.outputs["Fac"], 0.15)
    return mat


def mat_sand(name="Sand", dark=(0.40, 0.25, 0.11), light=(0.58, 0.40, 0.20)):
    mat, n, l, b = material(name)
    b.inputs["Roughness"].default_value = 1.0
    noise, ramp = _noise_ramp(n, l, dark, light, 60.0, 10)
    l.new(ramp.outputs["Color"], b.inputs["Base Color"])
    fine = n.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 3000.0
    _bump(n, l, b, fine.outputs["Fac"], 0.3)
    return mat


def mat_emission(name, rgb=(1.0, 0.6, 0.25), strength=5.0):
    """Glowing material: torches, windows at night, magic, lava."""
    mat, n, l, b = material(name)
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Emission Color"].default_value = (*rgb, 1)
    b.inputs["Emission Strength"].default_value = strength
    return mat


# ============================================================== environment

SKY_PRESETS = {
    #            sun elevation, sun azimuth (deg), sun energy, sun colour, sky strength
    "noon":    (65, 200, 4.0, (1.0, 0.97, 0.92), 0.25),
    "morning": (22, 110, 3.2, (1.0, 0.88, 0.72), 0.2),
    "golden":  (24, 215, 3.2, (1.0, 0.85, 0.65), 0.18),
    "sunset":  (6, 250, 2.6, (1.0, 0.62, 0.35), 0.22),
    "dusk":    (-3, 260, 0.0, (1.0, 0.5, 0.3), 0.35),
    "night":   (-20, 260, 0.0, (0.6, 0.7, 1.0), 0.02),
}


def sky_and_sun(preset="golden", exposure=-0.3):
    """Physical sky + a matching sun lamp. Presets: noon, morning, golden, sunset, dusk, night.
    Returns the sun object (None if the sun is below the horizon)."""
    elev, azim, energy, colour, strength = SKY_PRESETS[preset]
    sc = bpy.context.scene
    world = bpy.data.worlds.new("Sky_" + preset)
    sc.world = world
    if world.node_tree is None:
        world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "HOSEK_WILKIE"):
        try:
            sky.sky_type = t
            break
        except TypeError:
            continue
    for attr, val in (("sun_elevation", math.radians(max(elev, -10))),
                      ("sun_rotation", math.radians(azim)), ("altitude", 30.0),
                      ("air_density", 1.2), ("dust_density", 2.5), ("sun_disc", False)):
        if hasattr(sky, attr):
            try:
                setattr(sky, attr, val)
            except Exception:
                pass
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    if preset == "night":     # flat moonlit blue instead of a black physical sky
        nt.links.remove(bg.inputs["Color"].links[0])
        bg.inputs["Color"].default_value = (0.02, 0.03, 0.08, 1)
        bg.inputs["Strength"].default_value = 1.0
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
        sc.view_settings.exposure = exposure
    except Exception:
        pass
    if energy <= 0:
        return None
    data = bpy.data.lights.new("Sun", "SUN")
    data.energy, data.color, data.angle = energy, colour, math.radians(0.6)
    sun = _link(bpy.data.objects.new("Sun", data))
    # Sun lamp shines along its local -Z: tilt it down from the zenith, then turn it so the
    # light comes FROM `azim` (same convention as the sky texture's sun_rotation).
    sun.rotation_euler = (math.radians(90 - elev), 0, math.radians(azim) - math.pi / 2)
    return sun


def ground(mat, size=8000.0, name="Ground"):
    bm = bmesh.new()
    h = size / 2
    vs = [bm.verts.new(p) for p in ((-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0))]
    bm.faces.new(vs)
    return from_bmesh(name, bm, mat)


# ============================================================== figures
#
# A rigid "statue rig": body parts are separate meshes parented to pivot empties
# (root -> figure -> head / shoulder -> elbow / hip -> knee). Rotating pivots poses the
# figure; keyframing them animates it. No skinning, no weight painting, nothing to break.
# Units are a 1.8 m person; `scale` makes colossal statues (scale=6 -> ~11 m).
# The figure faces local -Y. `facing` is the world direction it should look at.

POSES = {
    # pivot: (x, y, z) degrees. Side-less keys are written for the figure's LEFT side and
    # mirrored to the right; "_R"/"_L" keys set one side only (R = the figure's own right).
    # Shoulder Y swings the arm sideways (negative = up and out), X swings it forward.
    "rest":         {"shoulder": (0, -7, 0), "elbow": (-8, 0, 0), "head": (0, 0, 0),
                     "hip": (0, 0, 0), "knee": (0, 0, 0)},
    "arms_raised":  {"shoulder": (-8, -152, 0), "elbow": (-6, -12, 0), "head": (-14, 0, 0)},
    "arms_half":    {"shoulder": (-20, -90, 0), "elbow": (-35, -25, 0), "head": (-6, 0, 0)},
    "arms_out":     {"shoulder": (0, -88, 0), "elbow": (0, -5, 0), "head": (0, 0, 0)},
    "arms_forward": {"shoulder": (-85, -8, 0), "elbow": (-10, 0, 0), "head": (0, 0, 0)},
    "bless":        {"shoulder_R": (-120, 20, 0), "elbow_R": (-30, 0, 0),
                     "shoulder_L": (0, -7, 0), "elbow_L": (-60, 0, 0), "head": (6, 0, 0)},
    "point":        {"shoulder_R": (-95, 15, 0), "elbow_R": (0, 0, 0),
                     "shoulder_L": (0, -7, 0), "elbow_L": (-8, 0, 0), "head": (0, 0, 10)},
    "salute":       {"shoulder_R": (-40, 60, 0), "elbow_R": (-130, 0, 0),
                     "shoulder_L": (0, -7, 0), "elbow_L": (-8, 0, 0)},
    "bow":          {"shoulder": (-30, -5, 0), "elbow": (-60, 0, 0), "head": (30, 0, 0)},
    "step":         {"hip_R": (-25, 0, 0), "knee_R": (20, 0, 0), "hip_L": (15, 0, 0),
                     "knee_L": (5, 0, 0)},
}


def figure(name, loc=(0, 0, 0), facing=(0, -1, 0), scale=1.0, body=None, accent=None,
           style="king", pedestal=None, eyes=True):
    """Build a rigid statue/person. style: "king" (robe, crown, long beard),
    "robe" (robe, hair, no crown), "tunic" (knee tunic with posable legs).
    body/accent: materials (accent = beard, hair, trims). pedestal: material for a stepped
    plinth, or None. Returns a rig dict of pivots for pose()."""
    body = body or mat_metal(name + "_Body", "gold")
    accent = accent or body
    face_angle = math.atan2(facing[1], facing[0]) + math.pi / 2
    root = empty(name, loc)
    root.rotation_euler = (0, 0, face_angle)
    base_z = 0.0
    if pedestal is not None:
        w = 1.6 * scale
        steps = [(w * 1.5, 0.0, 0.2 * scale), (w * 1.27, 0.2 * scale, 0.23 * scale),
                 (w, 0.43 * scale, 0.23 * scale)]
        for i, (sw, z0, h) in enumerate(steps):
            box(f"{name}_Pedestal{i}", (sw, sw, h), (0, 0, z0 + h / 2), pedestal, root)
        box(f"{name}_PedestalBand", (w * 1.02, w * 1.02, 0.04 * scale),
            (0, 0, 0.6 * scale), body, root)
        base_z = 0.66 * scale
    fig = empty(name + "_Figure", (0, 0, base_z), root)
    fig.scale = (scale,) * 3
    P = lambda part: f"{name}_{part}"

    rig = {"root": root, "figure": fig}
    if style == "tunic":
        frustum(P("Tunic"), 0.26, 0.2, 0.5, 1.04, body, fig, sx=1.1, sy=0.85)
        for side, tag in ((-1, "R"), (1, "L")):
            hip = empty(P("Hip_" + tag), (0.1 * side, 0, 0.92), fig, 0.1)
            frustum(P("Thigh_" + tag), 0.075, 0.06, -0.44, 0.0, body, hip)
            knee = empty(P("Knee_" + tag), (0, 0, -0.44), hip, 0.08)
            frustum(P("Shin_" + tag), 0.058, 0.045, -0.44, 0.0, body, knee)
            box(P("Foot_" + tag), (0.09, 0.22, 0.06), (0, -0.05, -0.47), body, knee, bevel=0.02)
            rig["hip_" + tag], rig["knee_" + tag] = hip, knee
    else:
        frustum(P("Robe"), 0.34, 0.2, 0.0, 1.04, body, fig, sx=1.1, sy=0.9)
        box(P("RobeFringe"), (0.06, 0.02, 0.95), (0.0, -0.3, 0.5), accent, fig)
    frustum(P("Torso"), 0.2, 0.25, 1.0, 1.47, body, fig, sx=1.2, sy=0.78)
    frustum(P("Shoulders"), 0.25, 0.16, 1.45, 1.53, body, fig, sx=1.2, sy=0.78)
    torus(P("Belt"), 0.215, 0.025, (0, 0, 1.04), body, fig, sx=1.15, sy=0.9)
    frustum(P("Neck"), 0.065, 0.06, 1.5, 1.6, body, fig)

    head = empty(P("Head_Pivot"), (0, 0, 1.57), fig, 0.1)
    rig["head"] = head
    sphere(P("Head"), 0.125, (0, 0, 0.13), body, head, (0.9, 1.0, 1.12))
    sphere(P("Nose"), 0.028, (0, -0.118, 0.125), body, head, (0.65, 1.0, 1.3))
    white = mat_solid(name + "_EyeWhite", (0.85, 0.82, 0.74), 0.3) if eyes else body
    black = mat_solid(name + "_EyeBlack", (0.02, 0.02, 0.02), 0.2) if eyes else body
    for sx in (-1, 1):
        sphere(P(f"Eye{sx}"), 0.02, (0.045 * sx, -0.104, 0.158), white, head, (1.4, 0.55, 0.75))
        sphere(P(f"Pupil{sx}"), 0.009, (0.045 * sx, -0.114, 0.158), black, head)
        box(P(f"Brow{sx}"), (0.055, 0.02, 0.012), (0.045 * sx, -0.108, 0.183), accent, head)
        sphere(P(f"Ear{sx}"), 0.028, (0.113 * sx, 0.0, 0.13), body, head, (0.4, 0.8, 1.25))
    if style == "king":
        box(P("Moustache"), (0.12, 0.03, 0.022), (0, -0.118, 0.092), accent, head)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            top = v.co.z > 0
            v.co.x *= 0.2 if top else 0.17
            v.co.y = v.co.y * (0.1 if top else 0.08) - 0.085
            v.co.z = 0.09 if top else -0.3
        from_bmesh(P("Beard"), bm, accent, head)
        box(P("Hair"), (0.22, 0.1, 0.3), (0, 0.07, 0.0), accent, head)
        frustum(P("Crown"), 0.118, 0.135, 0.19, 0.4, body, head)
        torus(P("CrownBandLow"), 0.121, 0.012, (0, 0, 0.2), body, head)
        torus(P("CrownBandHigh"), 0.135, 0.012, (0, 0, 0.39), body, head)
        for k in range(10):
            a = k * 2 * math.pi / 10
            sphere(P(f"Rosette{k}"), 0.016, (0.128 * math.cos(a), 0.128 * math.sin(a), 0.3),
                   accent, head)
        frustum(P("CrownTop"), 0.06, 0.0, 0.4, 0.48, body, head)
    else:
        sphere(P("HairCap"), 0.13, (0, 0.012, 0.16), accent, head, (0.93, 1.0, 1.0))
        box(P("HairBack"), (0.2, 0.08, 0.16), (0, 0.06, 0.04), accent, head)

    for side, tag in ((-1, "R"), (1, "L")):
        sh = empty(P("Shoulder_" + tag), (0.29 * side, 0, 1.46), fig, 0.1)
        frustum(P("UpperArm_" + tag), 0.06, 0.05, -0.3, 0.0, body, sh)
        sphere(P("ShoulderBall_" + tag), 0.065, (0, 0, 0), body, sh)
        el = empty(P("Elbow_" + tag), (0, 0, -0.3), sh, 0.08)
        sphere(P("ElbowBall_" + tag), 0.05, (0, 0, 0), body, el)
        frustum(P("Forearm_" + tag), 0.048, 0.038, -0.27, 0.0, body, el)
        sphere(P("Bracelet_" + tag), 0.045, (0, 0, -0.22), accent, el, (1, 1, 0.35))
        sphere(P("Hand_" + tag), 0.045, (0, -0.005, -0.32), body, el, (0.75, 0.45, 1.2))
        th = frustum(P("Thumb_" + tag), 0.012, 0.009, -0.33, -0.28, body, el)
        th.location.x = -0.03 * side
        rig["shoulder_" + tag], rig["elbow_" + tag] = sh, el
    pose(rig, "rest")
    return rig


def _resolve_pose(p):
    spec = dict(POSES["rest"])
    for part in (p if isinstance(p, (list, tuple)) else [p]):
        spec.update(POSES[part] if isinstance(part, str) else part)
    return spec


def pose(rig, p, frame=None, interpolation="BEZIER"):
    """Set the rig to a pose and (if frame is given) keyframe it.
    p: a POSES name, a dict like the POSES entries, or a list that layers them
    (e.g. ["arms_raised", "step"]).
    Side-less entries ("shoulder") are written for the figure's LEFT side and mirrored
    (Y and Z negated) onto the right. Sided entries ("shoulder_R") are used as written."""
    spec = _resolve_pose(p)
    for key, ob in rig.items():
        if key.startswith("_") or key in ("root", "figure"):
            continue
        base, _, tag = key.partition("_")
        if key in spec:
            x, y, z = spec[key]
        elif base in spec:
            x, y, z = spec[base]
            if tag == "R":
                y, z = -y, -z
        else:
            continue
        ob.rotation_euler = (math.radians(x), math.radians(y), math.radians(z))
        if frame is not None:
            ob.keyframe_insert("rotation_euler", frame=frame)
            _set_interp(ob, interpolation)


def _set_interp(ob, interpolation):
    ad = ob.animation_data
    if not ad or not ad.action:
        return
    curves = getattr(ad.action, "fcurves", None)
    if curves is None:   # layered actions (Blender 4.4+/5.x)
        try:
            curves = [fc for layer in ad.action.layers for strip in layer.strips
                      for bag in strip.channelbags for fc in bag.fcurves]
        except Exception:
            return
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = interpolation


def perform(rig, timeline):
    """Animate a rig from a list of (frame, pose). Holding a pose = repeat it at a later frame.
    Example: perform(rig, [(1, "rest"), (40, "rest"), (100, "arms_half"), (150, "arms_raised")])"""
    for frame, p in timeline:
        pose(rig, p, frame)
    sc = bpy.context.scene
    sc.frame_end = max(sc.frame_end, max(f for f, _ in timeline))


# ============================================================== set dressing


def scatter_points(count, rmin, rmax, keep_out=(), corridors=(), seed=1, center=(0, 0),
                   max_tries=20000):
    """Random points in a ring, avoiding circles keep_out=[((x,y), radius)] and
    corridors=[((x1,y1),(x2,y2), half_width)] (keep camera sight-lines open!)."""
    rng = random.Random(seed)
    pts = []
    for _ in range(max_tries):
        if len(pts) >= count:
            break
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(rmin, rmax)
        p = Vector((center[0] + d * math.cos(a), center[1] + d * math.sin(a), 0))
        if any((p - Vector((*c, 0))).length < r for c, r in keep_out):
            continue
        ok = True
        for a2, b2, w in corridors:
            A, B = Vector((*a2, 0)), Vector((*b2, 0))
            t = max(0, min(1, (p - A).dot(B - A) / max((B - A).length_squared, 1e-9)))
            if (p - (A + t * (B - A))).length < w:
                ok = False
                break
        if ok:
            pts.append(p)
    return pts


def house(name, loc, w, d, h, mat, rot=0.0, roof_room=False, door_mat=None):
    """Flat-roofed Middle-Eastern house with parapet, optional roof room and a dark doorway."""
    ob = box(name, (w, d, h), (0, 0, h / 2), mat)
    ob.location = loc
    ob.rotation_euler.z = rot
    box(name + "_Parapet", (w + 0.3, d + 0.3, 0.6), (0, 0, h + 0.3), mat, ob)
    if roof_room:
        rw = w * 0.35
        box(name + "_RoofRoom", (rw, rw, 2.4), (w * 0.2, d * 0.2, h + 1.2), mat, ob)
    if door_mat:
        box(name + "_Door", (1.2, 0.1, 2.2), (0, -d / 2 - 0.03, 1.1), door_mat, ob)
    return ob


def palm(name, loc, height=11.0, frond_mat=None, trunk_mat=None, seed=0, fronds=11):
    rng = random.Random(seed)
    frond_mat = frond_mat or mat_solid("PalmFrond", (0.12, 0.2, 0.05), 0.7)
    trunk_mat = trunk_mat or mat_solid("PalmTrunk", (0.2, 0.13, 0.07), 0.95)
    root = empty(name, loc)
    root.rotation_euler = (rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), rng.uniform(0, 6.28))
    frustum(name + "_Trunk", 0.35, 0.22, 0, height, trunk_mat, root, segments=12)
    for k in range(fronds):
        bm = bmesh.new()
        L = rng.uniform(3.2, 4.2)
        rows = []
        for i in range(9):
            t = i / 8
            z = 1.4 * math.sin(t * math.pi * 0.7) - 1.8 * t * t
            w = 0.55 * math.sin(t * math.pi) + 0.05
            rows.append([(t * L, -w, z), (t * L, w, z + 0.1)])
        sweep_strip(bm, rows)
        f = from_bmesh(f"{name}_Frond{k}", bm, frond_mat, root, smooth=True)
        f.location = (0, 0, height)
        f.rotation_euler = (0, rng.uniform(-0.2, 0.25), k * 2 * math.pi / fronds + rng.uniform(-.2, .2))
    return root


def city(houses=70, palms=45, rmin=40, rmax=220, keep_out=(), corridors=(), seed=7,
         wall_mats=None, center=(0, 0)):
    """Scatter a mud-brick town with palm groves around a landmark."""
    rng = random.Random(seed)
    wall_mats = wall_mats or [mat_mudbrick("CityBrick", (0.45, 0.31, 0.18)),
                              mat_solid("Plaster", (0.62, 0.5, 0.36), 0.95)]
    door = mat_solid("DarkDoor", (0.05, 0.035, 0.02), 0.9)
    frond = mat_solid("PalmFrond", (0.12, 0.2, 0.05), 0.7)
    trunk = mat_solid("PalmTrunk", (0.2, 0.13, 0.07), 0.95)
    coll = collection("City")
    pts = scatter_points(houses, rmin, rmax, [(c, r + 8) for c, r in keep_out],
                         [(a, b, w + 8) for a, b, w in corridors], seed, center)
    for i, p in enumerate(pts):
        house(f"House_{i}", p, rng.uniform(6, 14), rng.uniform(6, 14), rng.uniform(3.5, 7.5),
              rng.choice(wall_mats), rng.choice((0, math.pi / 2)) + rng.uniform(-.05, .05),
              rng.random() < 0.4, door)
    pts = scatter_points(palms, rmin * 0.7, rmax * 0.8, [(c, r + 3) for c, r in keep_out],
                         [(a, b, w + 3) for a, b, w in corridors], seed + 1, center)
    for i, p in enumerate(pts):
        palm(f"Palm_{i}", p, rng.uniform(8, 14), frond, trunk, seed=seed * 100 + i)
    _ACTIVE[0] = None
    return coll


# ============================================================== camera


def camera_rig(name="Camera", lens=32, clip_end=5000):
    """Camera that always looks at an empty `<name>_Target`. Move/keyframe the target to
    aim; move/keyframe the camera to travel. Returns (camera, target)."""
    data = bpy.data.cameras.new(name)
    data.lens, data.clip_end = lens, clip_end
    cam = _link(bpy.data.objects.new(name, data))
    target = empty(name + "_Target", (0, 0, 0), size=1)
    con = cam.constraints.new("TRACK_TO")
    con.target, con.track_axis, con.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
    bpy.context.scene.camera = cam
    return cam, target


def camera_keys(cam, target, shots):
    """shots: [(frame, camera_xyz, look_at_xyz[, lens])]. Bezier easing between shots."""
    for s in shots:
        f, pos, look = s[0], s[1], s[2]
        cam.location = pos
        cam.keyframe_insert("location", frame=f)
        target.location = look
        target.keyframe_insert("location", frame=f)
        if len(s) > 3:
            cam.data.lens = s[3]
            cam.data.keyframe_insert("lens", frame=f)
    sc = bpy.context.scene
    sc.frame_end = max(sc.frame_end, max(s[0] for s in shots))


def turntable(cam, target, center=(0, 0, 0), radius=80, height=15, look_z=20, frames=240,
              degrees=360, start_deg=0):
    """Orbit the camera around `center` at constant speed (parents it to a spinning empty).
    A full 360 loops seamlessly. Returns the pivot empty."""
    target.location = (center[0], center[1], look_z)
    pivot = empty(cam.name + "_Orbit", (center[0], center[1], 0), size=2)
    cam.parent = pivot
    a0 = math.radians(start_deg)
    cam.location = (radius * math.cos(a0), radius * math.sin(a0), height)
    pivot.rotation_euler = (0, 0, 0)
    pivot.keyframe_insert("rotation_euler", frame=1)
    pivot.rotation_euler = (0, 0, math.radians(degrees))
    # for a loop, key one frame past the end so the last and first frames differ
    pivot.keyframe_insert("rotation_euler", frame=frames + (1 if degrees % 360 == 0 else 0))
    _set_interp(pivot, "LINEAR")
    sc = bpy.context.scene
    sc.frame_end = max(sc.frame_end, frames)
    return pivot


# ============================================================== render


def setup_render(engine="EEVEE", res=(1280, 720), samples=None, fps=24, frames=None,
                 transparent=False):
    """engine: "EEVEE" (fast, ~2-4 s/frame, good for animation) or "CYCLES" (path traced,
    slower, best for stills). Picks the right internal engine name for the Blender version."""
    sc = bpy.context.scene
    if engine.upper() == "CYCLES":
        sc.render.engine = "CYCLES"
        sc.cycles.samples = samples or 96
        sc.cycles.use_denoising = True
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            for dev in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
                try:
                    prefs.compute_device_type = dev
                    prefs.get_devices()
                    if any(d.type == dev for d in prefs.devices):
                        for d in prefs.devices:
                            d.use = True
                        sc.cycles.device = "GPU"
                        break
                except Exception:
                    continue
        except Exception:
            pass
    else:
        for name in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
            try:
                sc.render.engine = name
                break
            except TypeError:
                continue
        for attr, val in (("taa_render_samples", samples or 32), ("use_shadows", True),
                          ("use_raytracing", True), ("shadow_ray_count", 2)):
            if hasattr(sc.eevee, attr):
                try:
                    setattr(sc.eevee, attr, val)
                except Exception:
                    pass
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.fps = fps
    sc.render.film_transparent = transparent
    if frames:
        sc.frame_start, sc.frame_end = frames
    return sc


def _image_output(path):
    sc = bpy.context.scene
    img = sc.render.image_settings
    try:
        img.media_type = "IMAGE"
    except Exception:
        pass
    img.file_format = "PNG"
    sc.render.filepath = path


def render_still(path, frame=None):
    sc = bpy.context.scene
    if frame is not None:
        sc.frame_set(frame)
    _image_output(path)
    bpy.ops.render.render(write_still=True)
    print("[bpyk] rendered", path)
    return path


def render_stills(prefix, frames):
    """Quick check of an animation: render a few frames as PNGs (prefix_f###.png)."""
    return [render_still(f"{prefix}_f{f:03d}.png", f) for f in frames]


def render_animation(path):
    """Render the scene's frame range to an H.264 MP4."""
    sc = bpy.context.scene
    img = sc.render.image_settings
    try:
        img.media_type = "VIDEO"      # Blender 5.x
    except Exception:
        pass
    img.file_format = "FFMPEG"
    sc.render.ffmpeg.format = "MPEG4"
    sc.render.ffmpeg.codec = "H264"
    sc.render.ffmpeg.constant_rate_factor = "HIGH"
    sc.render.filepath = path
    bpy.ops.render.render(animation=True)
    print("[bpyk] rendered", path)
    return path
