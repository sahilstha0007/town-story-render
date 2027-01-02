"""Street lamp posts, festoon bulbs and practical point lights."""
import math

import bpy
from mathutils import Vector
from sets import Batch, emit_mat, hexcol
from .materials import rod


def _light(name, kind, loc, color, energy, radius, shadow=False, target=None, angle=70.0):
    L = bpy.data.lights.new(name, kind)
    L.energy = energy
    L.color = hexcol(color)[:3]
    L.shadow_soft_size = radius
    L.use_shadow = shadow
    if kind == "SPOT":
        L.spot_size = math.radians(angle)
        L.spot_blend = 0.55
    ob = bpy.data.objects.new(name, L)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    if target is not None:
        d = Vector(target) - Vector(loc)
        ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def _pool_mat(name, color, strength):
    """Blended radial-gradient emission: warm road glow that keeps markings and puddles visible."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hexcol(color)
    em.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    gr = nt.nodes.new("ShaderNodeTexGradient")
    gr.gradient_type = "SPHERICAL"
    nt.links.new(tc.outputs["Object"], gr.inputs["Vector"])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    nt.links.new(gr.outputs["Fac"], pw.inputs[0])
    pw.inputs[1].default_value = 1.6
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(pw.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    m.diffuse_color = hexcol(color)
    m["no_haze"] = True
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        try:
            m.blend_method = "BLEND"
        except Exception:
            pass
    return m


def _pool_mesh(name, matl, segs=20):
    vs = [(0.0, 0.0, 0.0)] + [(math.cos(2 * math.pi * i / segs),
                                math.sin(2 * math.pi * i / segs), 0.0) for i in range(segs)]
    fs = [(0, 1 + i, 1 + (i + 1) % segs) for i in range(segs)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.materials.append(matl)
    me.update()
    return me


def _pool(name, mesh, x, y, rx, ry, z=0.045):
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = (x, y, z)
    ob.scale = (rx, ry, 1.0)
    ob.visible_shadow = False
    return ob


def build(k):
    darkwood, lampglow, wirem = k["darkwood"], k["lampglow"], k["wirem"]
    posts = [(lx, ly) for lx in (-20, -7, 7, 20) for ly in (-7.5, 8.5)]
    Bl = Batch("pct_lamp_posts")
    for lx, ly in posts:
        Bl.box((lx, ly, 2.0), (0.16, 0.16, 4.0), darkwood)
        # lantern roof cap on top of the post (4.28 .. 4.44)
        Bl.cone((lx, ly, 4.28), 0.34, 0.0, 0.16, darkwood, sides=4, rot=math.pi / 4)
    # wall hooks for the festoon cord anchors on the shopfront wall
    for fx0 in (-19.5, 6.5):
        for ax in (fx0 - 0.3, fx0 + 13.3):
            Bl.box((ax, -11.17, 4.4), (0.10, 0.10, 0.26), darkwood)
    Bl.build()

    # lantern glow panes (non-shadow-casting so they never block their own practical light)
    Bg = Batch("pct_lamp_lanterns")
    for lx, ly in posts:
        Bg.box((lx, ly, 4.14), (0.28, 0.28, 0.28), lampglow)
    Bg.build(shadows=False)

    # festoon cords (catenary rods) + bulbs hanging just under the wire
    festmat = emit_mat("pct_festoonm", "#ffb85c", 1.7)
    Bw = Batch("pct_festoonwires")
    for fx0 in (-19.5, 6.5):
        pts = [(fx0 - 0.3, -11.2, 4.4)]
        for i in range(10):
            t = i / 9.0
            wz = 4.1 - 0.5 * (1 - (2 * t - 1) ** 2)
            pts.append((fx0 + 13.0 * t, -9.6, wz))
        pts.append((fx0 + 13.3, -11.2, 4.4))
        for a, b in zip(pts, pts[1:]):
            rod(Bw, wirem, a, b, 0.035, 0.035)
    Bw.build()
    for fx0 in (-19.5, 6.5):
        for i in range(10):
            t = i / 9.0
            bz = 4.1 - 0.5 * (1 - (2 * t - 1) ** 2) - 0.10
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.085, location=(fx0 + 13.0 * t, -9.6, bz))
            ob = bpy.context.object
            ob.name = "pct_festoonbulb"
            ob.data.materials.append(festmat)

    # warm practical pools at the lamps: tighter source size for shaped pools, stronger on the shop side
    pool_main = _pool_mat("pct_lamp_poolglow", "#ffb45c", 0.9)
    pool_soft = _pool_mat("pct_lamp_poolglow_soft", "#ffb45c", 0.5)
    mesh_main = _pool_mesh("pct_lamp_poolglow_mesh", pool_main)
    mesh_soft = _pool_mesh("pct_lamp_poolglow_mesh_soft", pool_soft)
    for i, (lx, ly) in enumerate(posts):
        if ly < 0:
            energy = 640 if abs(lx) == 20 else 800
            _light("pct_light_lantern_%d" % i, "POINT", (lx, ly, 3.9), "#ffc27a", energy, 0.55,
                   shadow=abs(lx) == 7)
            _pool("pct_lamp_pool_%d" % i, mesh_main, lx, -5.7, 3.6, 2.9)
        elif lx in (-20, 20):
            _light("pct_light_lantern_%d" % i, "POINT", (lx, ly, 3.9), "#ffc27a", 360, 0.55)
            _pool("pct_lamp_pool_%d" % i, mesh_soft, lx, 6.0, 2.8, 2.2)
    # two shaped spot pools from the middle camera-side posts, aimed down at the road
    for i, lx in enumerate((-7.0, 7.0)):
        _light("pct_light_roadspot_%d" % i, "SPOT", (lx, 8.5, 3.9), "#ffc27a", 520, 0.5,
               target=(lx, 4.3, 0.0), angle=76.0)
        _pool("pct_lamp_pool_south_%d" % i, mesh_soft, lx, 6.0, 2.8, 2.2)
    for i, lx in enumerate((-17.0, 16.0)):
        _light("pct_light_prop_%d" % i, "POINT", (lx, 8.6, 1.45), "#ffc27a", 36, 0.5)
    # soft warm fills under the awnings, spread along the bay row to lift facades between windows
    for i, fx in enumerate((-19.5, -6.5, 6.5, 19.5)):
        _light("pct_light_facade_%d" % i, "POINT", (fx, -10.15, 2.25), "#ffb870", 78, 0.9)
    # kerb-level pools along the shop-side kerb, visible in street/shop/lane frames
    for i, fx in enumerate((-16.5, -3.5, 3.5, 13.5)):
        _light("pct_light_kerb_%d" % i, "POINT", (fx, -6.9, 1.4), "#ffc27a", 165, 0.55)
        _pool("pct_lamp_pool_kerb_%d" % i, mesh_soft, fx, -5.75, 2.4, 1.6)
