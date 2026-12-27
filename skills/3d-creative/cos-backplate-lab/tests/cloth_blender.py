# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Background Blender regression. Uses only new objects in an unsaved factory scene."""
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import assembly_build
import assembly_scene


def obj(name, verts, faces):
    data = bpy.data.meshes.new(name + " data")
    data.from_pydata(verts, [], faces)
    data.update()
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def bar(name):
    # 90 x 12 x 80 mm at a site that misses vertices, edges and both triangle centres.
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.57, 0.0, 0.19))
    rail = bpy.context.object
    rail.name = name
    for v in rail.data.vertices:
        v.co.x *= 0.09
        v.co.y *= 0.012
        v.co.z *= 0.08
    rail.data.update()
    return rail


def inspect(spec):
    result = assembly_scene.measure(bpy, {"schema": "cos-assembly-1", "checks": [spec]})
    return result["checks"][0]


def rejects(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("Unexpectedly accepted a bad input")


def same(value, target, tol=1e-3):
    assert abs(value - target) <= tol, (value, target)


def static_test(scene):
    drape = obj("Wall panel", [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)],
                [(0, 1, 2, 3)])
    drape.vertex_groups.new(name="Rail").add([2, 3], 1, "REPLACE")
    part = bar("Thin obstacle")
    spec = dict(id="cloth", kind="cloth", object=drape.name, collider=part.name, pin_group="Rail",
                pin_mm=1, sink_mm=0.25, drop_mm=[1999, 2001])
    result = []
    for y, mm in [(0.25, 0), (0.006, 0), (0.0059, 0.1), (0.00575, 0.25),
                  (0.005, 1), (0, 6), (-0.005, 1), (-0.007, 0)]:
        part.location.y = y
        row = inspect(spec)
        assert row["issues"] == (["cloth-penetration"] if mm > 0.25 else []), row
        m = row["measured"]
        same(m["max_sink_mm"], mm)
        assert sum(m["sample_counts"].values()) == m["samples"]
        if mm > 0:
            assert m["section_samples"] > 0
        if mm > spec["sink_mm"]:
            assert 0 < m["deep_samples"] <= m["section_samples"]
        result.append(round(m["max_sink_mm"], 3))
    print("PANEL_DEPTH_MM", result, flush=True)

    # The same inputs must work in centimetre-scale scenes.
    scene.unit_settings.scale_length = 0.01
    part.location.y = 0
    small = inspect(dict(spec, drop_mm=[19, 21], sink_mm=0.02))
    assert small["issues"] == ["cloth-penetration"], small
    same(small["measured"]["max_sink_mm"], 0.06)
    scene.unit_settings.scale_length = 1
    part.location.y = 0.5
    assert inspect(dict(spec, drop_mm=[10, 50]))["issues"] == ["wrong-fall"]
    assert inspect(dict(spec, pin_group="Unknown"))["issues"] == ["not-measured"]
    assert inspect(dict(spec, collider=drape.name))["issues"] == ["not-measured"]
    assert inspect(dict(spec, sink_mm=-1))["issues"] == ["not-measured"]
    part.scale.x = -1
    assert inspect(spec)["issues"] == ["not-measured"]
    part.scale.x = 1
    drape.shape_key_add(name="Basis")
    slip = drape.shape_key_add(name="Support slips")
    slip.data[2].co.x += 0.004
    slip.value = 1
    row = inspect(spec)
    assert row["issues"] == ["loose-hanger"], row
    same(row["measured"]["max_pin_shift_mm"], 4)
    slip.value = 0
    sub = drape.modifiers.new("Topology change", "SUBSURF")
    assert inspect(spec)["issues"] == ["not-measured"]
    drape.modifiers.remove(sub)
    assert inspect(spec)["issues"] == []
    # Invalid configuration must not leave a partial setup or change the active object.
    before = bpy.context.view_layer.objects.active
    def hang(**kwargs):
        return assembly_build.hang(drape, part, "Rail", **kwargs)
    rejects(lambda: hang(clearance_mm=1e20))
    rejects(lambda: hang(clearance_mm=1, quality=True))
    assert not drape.modifiers and not part.modifiers
    old = part.modifiers.new("Retain me", "COLLISION")
    old.show_render = False
    rejects(lambda: hang(clearance_mm=3))
    old.show_render = True
    rejects(lambda: hang(clearance_mm=1e20))
    assert not drape.modifiers and len(part.modifiers) == 1 and part.modifiers[0] == old
    scene.unit_settings.scale_length = 0.1
    cloth = hang(clearance_mm=2, quality=5)
    same(cloth.collision_settings.distance_min, 0.02, 1e-6)
    assert cloth.settings.quality == 5 and cloth.settings.vertex_group_mass == "Rail"
    rejects(lambda: hang(clearance_mm=3))
    assert bpy.context.view_layer.objects.active == before
    assert len(drape.modifiers) == 1 and len(part.modifiers) == 1
    drape.modifiers.remove(cloth)
    part.modifiers.remove(old)
    scene.unit_settings.scale_length = 1


def prism(label, path, bottom, top):
    n = len(path)
    loops = [(x, y, z) for z in (bottom, top) for x, y in path]
    sides = [(i, (i+1) % n, n + (i+1) % n, n+i) for i in range(n)]
    return obj(label, loops, [tuple(reversed(range(n))), tuple(range(n, 2*n))] + sides)


def contact_tests():
    cloth = obj("Screen", [(0,0,0), (1,0,0), (0,0,1), (1,0,1)], [(0,1,2), (1,3,2)])
    cloth.vertex_groups.new(name="Pin").add([2,3], 1, "REPLACE")
    outline = [(0.12,-0.1), (0.68,-0.1), (0.68,0.05), (0.64,0.05), (0.64,-0.06),
               (0.16,-0.06), (0.16,0.05), (0.12,0.05)]
    hook = prism("Twin hook", outline, 0.18, 0.22)
    spec = dict(id="hook", kind="cloth", object=cloth.name, pin_group="Pin",
                collider=hook.name, pin_mm=0.5, sink_mm=0.5, drop_mm=[0, 1500])
    for offset in (0, 10, 100):
        cloth.location = hook.location = (offset, offset, offset)
        row = inspect(spec)
        assert row["issues"] == ["cloth-penetration"], row
        same(row["measured"]["max_sink_mm"], 20)
    cloth.location = hook.location = (0, 0, 0)
    hook.scale = (0.1, 0.1, 0.1)
    row = inspect(spec)
    same(row["measured"]["max_sink_mm"], 2)

    # A sharp ridge has several candidate face normals. Its outside must remain outside.
    lip = prism("Ridge", [(0,0), (0.5,-0.08), (0.5,0.08)], 0, 1.5)
    liner = obj("Liner", [(-0.02,y,z) for z in (0.25,1.25) for y in (-0.08,0.08)],
                [(0,1,2), (1,3,2)])
    liner.vertex_groups.new(name="Pin").add([2,3], 1, "REPLACE")
    for pitch in (0, 0.12, 0.22, -0.45, 0.6, 1.1):
        liner.rotation_euler.y = lip.rotation_euler.y = pitch
        row = inspect(dict(spec, object=liner.name, collider=lip.name))
        assert row["issues"] == [] and row["measured"]["max_sink_mm"] == 0, row

    # Loose markers, unpinned islands and collapsed sheets are not support evidence.
    def bad(name, verts, faces, pins):
        part = obj(name, verts, faces)
        part.vertex_groups.new(name="Pin").add(pins, 1, "REPLACE")
        assert inspect(dict(spec, object=name))["issues"] == ["not-measured"]
    tri = [(0,0,0), (1,0,0), (0,0,1)]
    bad("Loose support", tri + [(0.1,0,0.9)], [(0,1,2)], [3])
    bad("Two sheets", tri + [(2+x,y,z) for x,y,z in tri], [(0,1,2), (3,4,5)], [2])
    bad("Flat line", [(0,0,z) for z in (0,1,2)], [(0,1,2)], [2])

    cloth.scale.x = 2
    stop = bar("Disabled")
    rejects(lambda: assembly_build.hang(cloth, stop, "Pin", clearance_mm=4))
    cloth.scale.x = 1
    stop.modifiers.new("Contact", "COLLISION")
    stop.collision.use = False
    rejects(lambda: assembly_build.hang(cloth, stop, "Pin", clearance_mm=4))
    assert not stop.collision.use and not cloth.modifiers
    cloth.vertex_groups.new(name="Changed").add([2,3], 0.1, "REPLACE")
    mix = cloth.modifiers.new("Weaken rail", "VERTEX_WEIGHT_MIX")
    mix.vertex_group_a, mix.vertex_group_b = "Pin", "Changed"
    mix.mix_mode, mix.mix_set = "SET", "A"
    assert inspect(spec)["issues"] == ["not-measured"]
    print("PANEL_CONTACT_OK", flush=True)


def live_test(scene):
    # One edge is supported and the free edge begins horizontally. Gravity must move it.
    count = 9
    panel = obj("Half metre flap",
                [(0.05 * x, 0.0625 * y, 0.0) for y in range(count) for x in range(count)],
                [(i, i+1, i+1+count, i+count)
                 for i in range(count*(count-1)) if i % count != count-1])
    panel.location = (3, 2, 1)
    panel.vertex_groups.new(name="Clip").add(list(range(count)), 1, "REPLACE")
    stop = bar("Far stop")
    stop.location = (3, 0.25, 0.5)
    scene.frame_set(1)
    cloth = assembly_build.hang(panel, stop, "Clip", clearance_mm=4.5, quality=7)
    assert cloth.collision_settings.use_collision
    assert not cloth.point_cache.is_baked
    plan = dict(id="simulation", kind="cloth", object=panel.name, collider=stop.name,
                pin_group="Clip", pin_mm=1, sink_mm=0.1, drop_mm=[0, 650])
    falls = []
    for frame in range(1, 13):
        scene.frame_set(frame)
        if frame in (1, 6, 12):
            row = inspect(plan)
            assert not row["issues"], row
            falls.append(row["measured"]["drop_mm"])
            assert row["measured"]["full_weight_pins"] == count
            assert scene.frame_current == frame and not cloth.point_cache.is_baked
    assert falls[0] < 0.1 and max(falls[1:]) > 30, falls
    print("NATIVE_CLOTH_DROP_MM", falls, flush=True)
    panel.vertex_groups.new(name="Other").add(list(range(count)), 1, "REPLACE")
    assert inspect(dict(plan, pin_group="Other"))["issues"] == ["not-measured"]


if __name__ == "__main__":
    if not bpy.app.background or bpy.data.filepath or not __debug__:
        raise RuntimeError("Run on a blank factory scene using background Blender with assertions")
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1
    static_test(scene)
    contact_tests()
    live_test(scene)
    print("CLOTH_FIT_OK", bpy.app.version_string, flush=True)
