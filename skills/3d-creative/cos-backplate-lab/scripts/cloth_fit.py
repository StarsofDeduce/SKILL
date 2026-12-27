# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Pinned panels for Blender. Construction is opt-in. Inspection uses one evaluated frame."""
from __future__ import annotations

from contextlib import ExitStack
from math import atan2, fsum, isclose, isfinite, pi

from assembly_metrics import band, require, scalar


def _supports(panel, name):
    require(isinstance(name, str) and name.strip(), "Give the attachment group a name")
    slot = panel.vertex_groups.get(name)
    require(slot is not None, "No attachment group " + name)
    supported = [v.index for v in panel.data.vertices
                 if any(w.group == slot.index and w.weight >= 1 - 1e-6 for w in v.groups)]
    require(len(panel.data.polygons) and supported, "The panel needs a fixed support and faces")
    # A loose edge or a single unconnected marker must never support another panel.
    owners = list(range(len(panel.data.vertices)))

    def root(i):
        while owners[i] != i:
            owners[i] = owners[owners[i]]
            i = owners[i]
        return i

    for face in panel.data.polygons:
        first, *rest = face.vertices
        for i in rest:
            owners[root(i)] = root(first)
    pinned = set(supported)
    anchors = {root(i) for i in pinned}
    loose = {root(i) for i in range(len(owners)) if i not in pinned}
    require(anchors == loose,
            "Each connected sheet needs both attached and free material. Remove isolated points")
    return supported


def _unit_transform(obj):
    axes = obj.matrix_world.to_3x3()
    for i in range(3):
        for j in range(i, 3):
            require(abs(axes.col[i].dot(axes.col[j]) - int(i == j)) < 1e-5,
                    "Apply object and parent scaling on a copy of " + obj.name)
    require(axes.determinant() > 0, "Apply the reflection on " + obj.name)


def attach(scene, panel, obstacle, rail, gap_mm, steps):
    """Configure Blender's native solver. Leave existing obstacle settings and caches alone."""
    import bpy
    bpy.context.view_layer.update()
    require(panel != obstacle, "A panel cannot be its own obstacle")
    for obj in (panel, obstacle):
        require(obj.type == "MESH" and obj.mode == "OBJECT" and
                obj.library is None and obj.data.library is None and
                scene.objects.get(obj.name) == obj, "Use two local scene meshes in Object Mode")
        _unit_transform(obj)
    _supports(panel, rail)
    _triangles(panel.data)
    require(len(obstacle.data.polygons), "The obstacle has no faces")
    require(type(steps) is int and 1 <= steps <= 80, "Quality must be an integer from 1 to 80")
    require(not any(m.type == "CLOTH" for m in panel.modifiers), "Panel already has a solver")
    existing = [m for m in obstacle.modifiers if m.type == "COLLISION"]
    require(len(existing) <= 1 and all(m.show_viewport and m.show_render for m in existing),
            "Check the obstacle's collision modifier")
    require(not existing or (obstacle.collision and obstacle.collision.use),
            "Enable object collision on the obstacle before attaching")
    units = scalar(scene.unit_settings.scale_length, "scene scale", 1e-15)
    distance = scalar(gap_mm, "clearance_mm", 1e-5) / (1000.0 * units)

    # Record only our additions. Undo them in reverse order on any failed RNA assignment.
    with ExitStack() as undo:
        if not existing:
            contact = obstacle.modifiers.new("Panel contact", "COLLISION")
            undo.callback(obstacle.modifiers.remove, contact)
        cloth = panel.modifiers.new("Suspended panel", "CLOTH")
        undo.callback(panel.modifiers.remove, cloth)
        material, collision = cloth.settings, cloth.collision_settings
        limits = collision.bl_rna.properties["distance_min"]
        require(limits.hard_min <= distance <= limits.hard_max,
                "Clearance is outside the solver's range at this unit scale")
        collision.use_collision = True
        collision.distance_min = distance
        material.quality = steps
        material.vertex_group_mass = rail
        require(material.vertex_group_mass == rail and material.quality == steps and
                collision.use_collision and isclose(collision.distance_min, distance, rel_tol=1e-5),
                "Solver did not retain the requested settings")
        require(obstacle.collision and obstacle.collision.use,
                "The obstacle's collision setting is inactive")
        undo.pop_all()
    return cloth


def _triangles(mesh):
    mesh.calc_loop_triangles()
    faces = []
    for t in mesh.loop_triangles:
        require(isfinite(t.area) and t.area > 0, "Remove collapsed or invalid triangles")
        faces.append(tuple(t.vertices))
    require(faces, "No triangles available for contact inspection")
    return faces


def _single_shell(mesh):
    # A closed disconnected component may have opposite winding even if total volume is positive.
    adj = [[] for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        adj[a].append(b)
        adj[b].append(a)
    found = {0}
    queue = [0]
    while queue:
        for j in adj[queue.pop()]:
            if j not in found:
                found.add(j)
                queue.append(j)
    require(len(found) == len(adj), "Use one connected solid per obstacle")


def _cuts(face, other):
    """Intersect finite edges with the opposite triangle, not with its infinite plane."""
    from mathutils.geometry import intersect_ray_tri
    for points, target in ((face, other), (other, face)):
        for i in range(3):
            tail, tip = points[i - 1], points[i]
            span = tip - tail
            if not span.length_squared:
                continue
            hit = intersect_ray_tri(*target, span, tail, True)
            if hit is not None and 0 <= (hit - tail).dot(span) <= span.length_squared * 1.000001:
                yield hit


def _whole_turn(point, triangles):
    """At edges and vertices, sum oriented solid angles of the closed shell."""
    def terms():
        for triangle in triangles:
            u, v, w = ((p - point).normalized() for p in triangle)
            yield atan2(u.dot(v.cross(w)), 1 + u.dot(v) + v.dot(w) + w.dot(u))
    turns = abs(fsum(terms()) / (2 * pi))
    require(min(turns, abs(turns - 1)) < 0.01, "Ambiguous inside/outside near a contact")
    return turns > 0.5


class _Obstacle:
    """Triangulated obstacle in a translated, world-aligned frame, in Blender units."""

    def __init__(self, mesh, pose):
        from mathutils.bvhtree import BVHTree
        from assembly_scene import topology
        topo = topology(mesh)
        defects = ("open_edges", "invalid_edges", "nonmanifold_vertices",
                   "inconsistent_winding", "zero_faces", "loose_vertices")
        require(topo.get("oriented_volume_bu3", 0) > 0 and not any(topo[k] for k in defects),
                "Contact inspection needs a closed, outward facing obstacle")
        _single_shell(mesh)
        basis = pose.to_3x3()
        require(basis.determinant() > 0, "Remove mirrored or collapsed obstacle transforms")
        ref = mesh.vertices[0].co.copy()
        self.origin = pose.translation.copy()
        self.reference = basis @ ref
        points = [basis @ (v.co - ref) for v in mesh.vertices]
        require(all(isfinite(c) for pt in points for c in pt), "Invalid obstacle coordinates")
        self.bounds = [(min(axis), max(axis)) for axis in zip(*points)]
        self.roundoff = max(hi - lo for lo, hi in self.bounds) * (2.0 ** -21)
        indices = _triangles(mesh)
        self.triangles = [tuple(points[i] for i in tri) for tri in indices]
        self.tree = BVHTree.FromPolygons(points, indices, all_triangles=True)
        for i, j in self.tree.overlap(self.tree):
            if i < j and set(indices[i]).isdisjoint(indices[j]):
                raise ValueError("Separate crossing obstacle faces before checking the cloth")

    def depth(self, point):
        if any(v < lo or v > hi for v, (lo, hi) in zip(point, self.bounds)):
            return 0.0
        nearest, normal, _, dist = self.tree.find_nearest(point)
        require(nearest is not None and isfinite(dist), "No finite obstacle contact")
        if dist <= self.roundoff:
            return 0.0
        side = (point - nearest).dot(normal)
        # At a sharp edge the nearest triangle alone may point to the wrong side.
        if abs(side) <= self.roundoff or abs(side) < (1.0 - 1e-6) * dist:
            return dist if _whole_turn(point, self.triangles) else 0.0
        return dist if side < 0 else 0.0

    def _span(self, origin, direction, planes, margin=0.0):
        """Clip a line to this triangle and the first wall ahead."""
        limit = float("inf")
        for start, edge in planes:
            rate = -edge.dot(direction)
            if rate > 0:
                limit = min(limit, (origin - start).dot(edge) / rate)
        if not isfinite(limit) or limit <= margin:
            return 0.0
        hit, _, _, gap = self.tree.ray_cast(origin + direction * margin, direction, limit - margin)
        return min(limit, gap + margin) if hit is not None else limit

    def sections(self, points, triangles):
        """Walk inward from each cut, bounded by this cloth triangle and the next solid wall."""
        from mathutils.bvhtree import BVHTree
        surface = BVHTree.FromPolygons(points, triangles, all_triangles=True)
        margin = 4 * self.roundoff
        for f, g in surface.overlap(self.tree):
            panel = tuple(points[k] for k in triangles[f])
            wall = self.triangles[g]
            marks = list(_cuts(panel, wall))
            if len(marks) < 2:
                continue
            origin = sum(marks[1:], marks[0].copy()) / len(marks)
            a, b, c = panel
            normal = (b - a).cross(c - a).normalized()
            a, b, c = wall
            outside = (b - a).cross(c - a).normalized()
            inward = normal * normal.dot(outside) - outside
            if inward.length_squared < 1e-12:
                continue
            inward.normalize()
            planes = [(panel[i-1], normal.cross(end-panel[i-1])) for i, end in enumerate(panel)]
            span = self._span(origin, inward, planes, margin)
            if not span:
                continue
            # Work locally even when two arms of one bracket cross a single triangle.
            for fraction in (0.25, 0.5, 0.75):
                yield origin + (span * fraction) * inward
            # A diagonal in a triangulated wall can place the first chord off-centre.
            # Bisect its perpendicular section as a second depth witness.
            middle = origin + (0.5 * span) * inward
            side = normal.cross(inward).normalized()
            across = self._span(middle, side, planes)
            back = self._span(middle, -side, planes)
            if min(across, back) > 0:
                yield middle + (0.5 * (across - back)) * side


def _read_panel(mesh, pose, original, pins, solid, unit, spec):
    require(len(mesh.vertices) == len(original.vertices) and
            len(mesh.polygons) == len(original.polygons) and
            all(tuple(i.vertices) == tuple(j.vertices)
                for i, j in zip(mesh.polygons, original.polygons)),
            "Measure the simulation mesh before remeshing, subdivision or thickness")
    # Compute world-axis offsets before adding large scene translations.
    linear = pose.to_3x3()
    require(abs(linear.determinant()) > 0, "Collapsed panel transform")
    delta = (pose.translation - solid.origin) - solid.reference
    points = [linear @ v.co + delta for v in mesh.vertices]
    require(all(isfinite(c) for pt in points for c in pt), "Invalid cloth coordinates")
    moved = [(linear @ (mesh.vertices[i].co - original.vertices[i].co)).length for i in pins]
    drift = max(moved) * unit
    z = [(linear @ v.co).z for v in mesh.vertices]
    fall = (max(z[i] for i in pins) - min(z)) * unit
    pin_limit = scalar(spec["pin_mm"], "pin_mm", 0)
    sink_limit = scalar(spec["sink_mm"], "sink_mm", 0)
    lower, upper = band(spec["drop_mm"], "drop_mm", 0)
    faces = _triangles(mesh)
    counts = {"vertex": 0, "edge": 0, "face": 0, "section": 0}
    peak = 0.0
    over = 0

    def sample(point, kind):
        nonlocal peak, over
        depth = solid.depth(point) * unit
        counts[kind] += 1
        peak = max(peak, depth)
        over += int(depth > sink_limit + solid.roundoff * unit)

    for p in points:
        sample(p, "vertex")
    for edge in mesh.edges:
        left, right = edge.vertices
        sample((points[left] + points[right]) * 0.5, "edge")
    for i, j, k in faces:
        sample((points[i] + points[j] + points[k]) / 3, "face")
    for probe in solid.sections(points, faces):
        sample(probe, "section")

    problems = []
    if drift > pin_limit:
        problems.append("loose-hanger")
    if over:
        problems.append("cloth-penetration")
    if not lower <= fall <= upper:
        problems.append("wrong-fall")
    return {
        "full_weight_pins": len(pins), "max_pin_shift_mm": drift, "drop_mm": fall,
        "samples": sum(counts.values()), "deep_samples": over,
        "worst_violation_mm": peak if over else 0.0, "max_sink_mm": peak,
        "section_samples": counts["section"], "sample_counts": counts,
        "contact_precision_mm": solid.roundoff * unit,
    }, problems


def inspect(spec, scene, graph):
    from assembly_scene import unique, evaluated, mm
    panel = unique(scene, spec["object"])
    obstacle = unique(scene, spec["collider"])
    require(panel != obstacle and panel.type == "MESH" and obstacle.type == "MESH",
            "Use distinct panel and obstacle meshes")
    pins = _supports(panel, spec["pin_group"])
    for mod in panel.modifiers:
        if mod.type == "CLOTH" and mod.show_viewport:
            require(mod.settings.vertex_group_mass == spec["pin_group"],
                    "The plan and solver must refer to the same support group")
    with evaluated(obstacle, graph) as (shell, transform):
        solid = _Obstacle(shell, transform)
    with evaluated(panel, graph) as (mesh, matrix):
        index = panel.vertex_groups[spec["pin_group"]].index
        current = [v.index for v in mesh.vertices
                   if any(w.group == index and w.weight >= 1 - 1e-6 for w in v.groups)]
        require(current == pins, "Support weights changed in the evaluated mesh")
        return _read_panel(mesh, matrix, panel.data, pins, solid, mm(scene), spec)
