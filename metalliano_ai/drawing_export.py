# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Metalliano
# This file is part of Metalliano AI Add-on.
# It is distributed under the GNU GPL v3.0 or later.

# -*- coding: utf-8 -*-
"""Metalliano v0.5.36 A4 portrait ESKD drawing exporter for Blender 3.6."""
import html
import math
import os
import re

from .localization import tr


PAGE_W = 210.0
PAGE_H = 297.0
MARGIN = 5.0
VIEW_PAD = 12.0

# Set True temporarily to append non-rendering assembly diagnostics to SVG files.
DRAWING_DIAGNOSTICS = False


def _is_side_mounting_plate_name(value):
    """Match the clean display name used by the current generator, including Blender suffixes."""
    return str(value or "").startswith("Side mounting plate | ")


def _safe_name(value):
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", str(value)).strip("_")
    return value or "drawing"


def _fmt(value):
    return ("%.1f" % float(value)).rstrip("0").rstrip(".")


def _svg_text(x, y, value, size=2.7, weight="normal", anchor="start"):
    return '<text x="%.2f" y="%.2f" font-family="Arial,sans-serif" font-size="%.2f" font-weight="%s" text-anchor="%s">%s</text>' % (
        x, y, size, weight, anchor, html.escape(str(value))
    )


def _line(x1, y1, x2, y2, css="object-line"):
    return '<line class="%s" x1="%.3f" y1="%.3f" x2="%.3f" y2="%.3f"/>' % (
        css, x1, y1, x2, y2
    )


def _document(title, drawing_no):
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
        '<title>%s</title>' % html.escape(title),
        '<style>',
        'text{fill:#111;font-family:Arial,sans-serif} .object-line{stroke:#111;stroke-width:.35;fill:none;stroke-linejoin:round}',
        '',
        '.thin{stroke:#555;stroke-width:.18;fill:none} .dim{stroke:#111;stroke-width:.18;fill:none}',
        '.frame{stroke:#111;stroke-width:.35;fill:none}',
        '.stamp{stroke:#111;stroke-width:.25;fill:none}',
        '</style>',
        # A4 portrait, 20 mm binding margin on the left and 5 mm elsewhere.
        '<rect x="20" y="5" width="185" height="287" class="frame"/>',
    ]
    return out


def _append_title_block(out, title, drawing_no, material="", scale_label="—",
                        sheet="1", sheets="1", revision="", quantity=0):
    """GOST 2.104-2006 form 1 main inscription, 185 x 55 mm."""
    x0, y0 = 20.0, 237.0
    out.append('<rect x="20" y="237" width="185" height="55" class="stamp"/>')

    # Left change table: column widths 7, 10, 23, 15, 10 mm; eleven 5 mm rows.
    x_columns = (27.0, 37.0, 60.0, 75.0, 85.0)
    for xx in x_columns:
        out.append(_line(xx, y0, xx, y0 + 55.0, "stamp"))
    for row in range(1, 11):
        yy = y0 + row * 5.0
        out.append(_line(x0, yy, 85.0, yy, "stamp"))
    headers = [
        (23.5, tr("Изм.")),
        (32.0, tr("Лист")),
        (48.5, tr("№ докум.")),
        (67.5, tr("Подп.")),
        (80.0, tr("Дата")),
    ]
    # Keep change-table headings horizontal, centered in each 5 mm header cell.
    for cx, label in headers:
        out.append('<text x="%.2f" y="%.2f" font-size="1.25" text-anchor="middle">%s</text>' %
                   (cx, 240.0, html.escape(label)))

    # Right-hand fields of form 1: graphs 1-9.
    # Graph 2: document designation, 120 x 15 mm.
    out.append(_line(85, 252, 205, 252, "stamp"))
    # Graph 1: drawing/product name, 70 x 25 mm.
    out.append(_line(155, 252, 155, 277, "stamp"))
    out.append(_line(85, 277, 205, 277, "stamp"))
    # Graphs 4, 5 and 6: letter, mass and scale.
    out.append(_line(155, 262, 205, 262, "stamp"))
    out.append(_line(165, 252, 165, 262, "stamp"))
    out.append(_line(180, 252, 180, 262, "stamp"))
    # Graphs 7 and 8: sheet and total sheets.
    out.append(_line(180, 262, 180, 277, "stamp"))
    # Graphs 3 and 9 are the bottom row.
    out.append(_line(155, 277, 155, 292, "stamp"))

    out.extend([
        _svg_text(87, 240.5, tr("Обозначение документа"), 1.6),
        _svg_text(87, 249.5, drawing_no, 2.8, "bold"),
        _svg_text(87, 256, tr("Наименование изделия / документа"), 1.6),
        _svg_text(87, 269, title, 2.8, "bold"),
        _svg_text(157, 255.5, tr("Лит."), 1.3),
        _svg_text(167, 255.5, tr("Масса"), 1.3),
        _svg_text(182, 255.5, tr("Масштаб"), 1.3),
        _svg_text(182, 260.5, scale_label, 1.8, "bold"),
        _svg_text(157, 270, tr("Лист"), 1.4),
        _svg_text(157, 275, sheet, 1.8, "bold"),
        _svg_text(182, 270, tr("Листов"), 1.4),
        _svg_text(182, 275, sheets, 1.8, "bold"),
        _svg_text(87, 281, tr("Обозначение материала"), 1.5),
        _svg_text(87, 289, material or "—", 2.0),
        _svg_text(157, 281, tr("Организация"), 1.5),
        _svg_text(157, 289, "Metalliano", 1.9, "bold"),
    ])
    if quantity:
        out.append(_svg_text(87, 274.5, tr("Количество: %s шт.") % quantity, 1.8, "bold"))


def _arrow_pair(out, x, y, direction, size=1.8):
    if direction == "in":
        out.append('<path d="M %.2f %.2f l %.2f %.2f l %.2f %.2f" class="dim"/>' %
                   (x, y, size, -size * 0.45, 0, size * 0.9))
    else:
        out.append('<path d="M %.2f %.2f l %.2f %.2f l %.2f %.2f" class="dim"/>' %
                   (x, y, -size, -size * 0.45, 0, size * 0.9))


def _draw_horizontal_dimension(out, x1, x2, edge_y, dim_y, value):
    if x2 - x1 < 3.0:
        return
    out.append(_line(x1, edge_y, x1, dim_y + (1 if dim_y > edge_y else -1), "dim"))
    out.append(_line(x2, edge_y, x2, dim_y + (1 if dim_y > edge_y else -1), "dim"))
    out.append(_line(x1, dim_y, x2, dim_y, "dim"))
    _arrow_pair(out, x1, dim_y, "in")
    _arrow_pair(out, x2, dim_y, "out")
    out.append(_svg_text((x1 + x2) / 2.0, dim_y - 1.2, value, 2.4, "normal", "middle"))


def _draw_vertical_dimension(out, y1, y2, edge_x, dim_x, value):
    if y2 - y1 < 3.0:
        return
    out.append(_line(edge_x, y1, dim_x + (1 if dim_x > edge_x else -1), y1, "dim"))
    out.append(_line(edge_x, y2, dim_x + (1 if dim_x > edge_x else -1), y2, "dim"))
    out.append(_line(dim_x, y1, dim_x, y2, "dim"))
    out.append('<path d="M %.2f %.2f l -0.45 1.8 l 0.9 0" class="dim"/>' % (dim_x, y1))
    out.append('<path d="M %.2f %.2f l -0.45 -1.8 l 0.9 0" class="dim"/>' % (dim_x, y2))
    mid_y = (y1 + y2) / 2.0
    out.append('<text x="%.2f" y="%.2f" font-size="2.4" text-anchor="middle" transform="rotate(-90 %.2f %.2f)">%s</text>' %
               (dim_x - 1.2, mid_y, dim_x - 1.2, mid_y, html.escape(value)))


def _draw_view_dimensions(out, view, drawing):
    if not drawing:
        return
    left, top, right, bottom = drawing["screen_bounds"]
    span_x, span_y = drawing["span_mm"]
    if view == "FRONT":
        _draw_horizontal_dimension(out, left, right, bottom, bottom + 4.0, _fmt(span_x))
        _draw_vertical_dimension(out, top, bottom, left, left - 4.0, _fmt(span_y))
    elif view == "TOP":
        _draw_vertical_dimension(out, top, bottom, right, right + 4.0, _fmt(span_y))

def _mesh_data(obj, depsgraph):
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    if mesh is None:
        return None
    try:
        matrix = evaluated.matrix_world
        vertices = [matrix @ vertex.co for vertex in mesh.vertices]
        edges = [(edge.vertices[0], edge.vertices[1]) for edge in mesh.edges]
        edge_faces = {}
        face_data = []
        materials = list(mesh.materials)
        for polygon in mesh.polygons:
            normal = (matrix.to_3x3() @ polygon.normal).normalized()
            normal_tuple = tuple(normal)
            for key in polygon.edge_keys:
                edge_faces.setdefault(tuple(sorted(key)), []).append(normal_tuple)
            material_name = ""
            if 0 <= polygon.material_index < len(materials):
                material = materials[polygon.material_index]
                material_name = material.name if material else ""
            face_data.append((tuple(polygon.vertices), normal_tuple, material_name))
        return vertices, edges, edge_faces, face_data, obj.name
    finally:
        evaluated.to_mesh_clear()


def _geometry_signature(obj, depsgraph):
    """Return a canonical signature of physical boundary/crease geometry."""
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    if mesh is None:
        return None
    try:
        matrix = evaluated.matrix_world.to_3x3()
        axis_scales = [matrix.col[index].length for index in range(3)]
        raw_vertices = [
            tuple(float(vertex.co[index]) * axis_scales[index]
                  for index in range(3))
            for vertex in mesh.vertices
        ]
        if not raw_vertices:
            return ((),)

        # Ignore internal coplanar tessellation edges. Keep open boundaries
        # and real creases; these describe the part's manufacturing-relevant
        # shape without depending on how a planar face was triangulated.
        edge_faces = {}
        for polygon in mesh.polygons:
            normal = tuple(float(value) for value in polygon.normal)
            for edge_key in polygon.edge_keys:
                edge_faces.setdefault(tuple(sorted(edge_key)), []).append(normal)

        feature_edges = []
        crease_limit = math.cos(math.radians(30.0))
        for edge in mesh.edges:
            edge_key = tuple(sorted(edge.vertices))
            normals = edge_faces.get(edge_key, [])
            keep = len(normals) != 2
            if len(normals) == 2:
                dot = sum(normals[0][i] * normals[1][i] for i in range(3))
                keep = dot <= crease_limit
            if keep:
                feature_edges.append(edge_key)

        # Canonicalize the part across all 24 proper axis-aligned rotations.
        # Reflections are intentionally excluded so genuinely handed parts
        # remain separate unless their actual geometry is symmetric.
        permutations = (
            (0, 1, 2), (0, 2, 1), (1, 0, 2),
            (1, 2, 0), (2, 0, 1), (2, 1, 0),
        )
        best_signature = None
        for permutation in permutations:
            inversions = sum(
                1 for i in range(3) for j in range(i + 1, 3)
                if permutation[i] > permutation[j]
            )
            parity = -1 if inversions % 2 else 1
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    for sz in (-1.0, 1.0):
                        if parity * sx * sy * sz < 0:
                            continue
                        signs = (sx, sy, sz)
                        transformed = [
                            tuple(vertex[permutation[i]] * signs[i]
                                  for i in range(3))
                            for vertex in raw_vertices
                        ]
                        mins = [min(v[i] for v in transformed) for i in range(3)]
                        maxs = [max(v[i] for v in transformed) for i in range(3)]
                        origin = [(mins[i] + maxs[i]) * 0.5 for i in range(3)]
                        vertices = [
                            tuple(round(v[i] - origin[i], 5) for i in range(3))
                            for v in transformed
                        ]
                        edges = tuple(sorted(
                            tuple(sorted((vertices[edge[0]], vertices[edge[1]])))
                            for edge in feature_edges
                        ))
                        if best_signature is None or edges < best_signature:
                            best_signature = edges
        return best_signature
    finally:
        evaluated.to_mesh_clear()


def _freeze_signature_value(value):
    if isinstance(value, dict):
        return tuple(sorted((str(key), _freeze_signature_value(item))
                            for key, item in value.items()))
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_signature_value(item) for item in value)
    if isinstance(value, float):
        return round(value, 6)
    return value


def _part_group_key(row, obj, depsgraph):
    """Group physically equivalent parts by production data and canonical mesh shape.

    The display name and Blender duplicate suffix are intentionally excluded:
    part names can contain inconsistent left/right labels even when the actual
    evaluated geometry and manufacturing requirements are identical.
    """
    dimensions = row.get("dimensions_mm") or []
    try:
        dimensions = tuple(sorted(round(float(value), 1) for value in dimensions))
    except (TypeError, ValueError):
        dimensions = _freeze_signature_value(dimensions)

    profile_kind = _freeze_signature_value(row.get("profile_kind"))
    if profile_kind:
        profile_data = (
            profile_kind,
            _freeze_signature_value(row.get("profile_section_mm")),
            _freeze_signature_value(row.get("cut_length_mm")),
            _freeze_signature_value(row.get("axis_length_mm")),
            _freeze_signature_value(row.get("start_cut_deg")),
            _freeze_signature_value(row.get("end_cut_deg")),
        )
    else:
        # Profile-only manufacturing fields do not distinguish plates,
        # hardware or other non-profile parts when they are absent/defaulted.
        profile_data = (None, None, None, None, None, None)

    manufacturing = (
        row.get("category"),
        row.get("part_type"),
        row.get("material"),
        row.get("material_finish"),
        dimensions,
        profile_data,
    )
    return (manufacturing, _geometry_signature(obj, depsgraph))


def _projection_point(point, projection_mode=None):
    x, y, z = point
    if projection_mode == "X_TO_Z":
        # Rotate the drawing coordinate frame 90 degrees about Y.
        return (z, y, -x)
    return (x, y, z)


def _project(point, view, projection_mode=None):
    x, y, z = _projection_point(point, projection_mode)
    if view == "TOP":
        return (x, y)
    if view == "FRONT":
        return (x, z)
    if view == "SIDE":
        return (y, z)
    if view == "ISO":
        return ((x - y) * 0.70710678, (x + y) * 0.40824829 - z * 0.81649658)
    raise ValueError("Unknown projection: " + view)


def _view_direction(view, projection_mode=None):
    # Direction from the part toward the observer in world coordinates.
    if view == "FRONT":
        direction = (0.0, -1.0, 0.0)
    elif view == "TOP":
        direction = (0.0, 0.0, 1.0)
    elif view == "SIDE":
        direction = (-1.0, 0.0, 0.0)
    else:
        length = math.sqrt(3.0)
        return (1.0 / length, 1.0 / length, 1.0 / length)

    if projection_mode == "X_TO_Z":
        return (-direction[2], direction[1], direction[0])
    return direction


def _part_projection_mode(data):
    """Detect an X-axis cylindrical detail for the local drawing coordinate frame."""
    vertices, edges, edge_faces, face_data, object_name = data
    if len(vertices) < 12:
        return None
    spans = [
        max(float(vertex[index]) for vertex in vertices) -
        min(float(vertex[index]) for vertex in vertices)
        for index in range(3)
    ]
    sx, sy, sz = spans
    diameter = max(sy, sz)
    # X-oriented cylinder: short extent along X, equal radial extents along Y/Z.
    if diameter <= 1e-9 or sx >= diameter * 0.75:
        return None
    if abs(sy - sz) > diameter * 0.12:
        return None
    radial_bins = set()
    for indices, normal, material_name in face_data:
        if abs(normal[0]) < 0.35:
            angle = math.atan2(normal[2], normal[1]) % (2.0 * math.pi)
            radial_bins.add(int(round(angle * 12.0 / (2.0 * math.pi))) % 12)
    return "X_TO_Z" if len(radial_bins) >= 6 else None


def _is_drawing_edge(edge_normals, view, projection_mode=None):
    """Keep silhouette, boundary and real crease edges; suppress mesh tessellation.

    Evaluated bevels and low-poly cylinders contain many edges that only divide
    adjacent surface facets. Those are not useful drafting edges. A real silhouette
    is retained when adjacent face normals lie on opposite sides of the view plane.
    A crease is retained when the dihedral angle is at least 30 degrees.
    """
    if len(edge_normals) != 2:
        return True

    direction = _view_direction(view, projection_mode)
    facing = [
        sum(normal[i] * direction[i] for i in range(3))
        for normal in edge_normals
    ]
    if facing[0] * facing[1] <= 1e-4:
        return True

    dot = sum(edge_normals[0][i] * edge_normals[1][i] for i in range(3))
    dot = max(-1.0, min(1.0, dot))
    return dot <= math.cos(math.radians(30.0))


def _ray_is_occluded(point, view_direction, ray_distance, scene,
                     depsgraph, target_names):
    from mathutils import Vector

    toward_viewer = Vector(view_direction).normalized()
    ray_direction = -toward_viewer
    origin = Vector(point) + toward_viewer * ray_distance
    remaining = ray_distance - 0.0005
    # Keep endpoint tolerance below the thickness of small hardware.
    # A 2 mm tolerance hid occlusion of 2 mm washers and screw heads.
    # Blender scene units are metres.
    endpoint_tolerance = 0.00025

    # Ignore unrelated scene objects, but continue the ray beyond them.
    for _ in range(12):
        hit, location, normal, face_index, hit_object, matrix = scene.ray_cast(
            depsgraph, origin, ray_direction, distance=remaining
        )
        if not hit:
            return False
        travelled = (location - origin).length
        remaining_after_hit = remaining - travelled
        if hit_object and hit_object.name in target_names:
            return remaining_after_hit > endpoint_tolerance
        step = travelled + 0.0005
        remaining -= step
        if remaining <= 0.0005:
            return False
        origin = location + ray_direction * 0.0005
    return False


def _ray_occlusion_detail(point, view_direction, ray_distance, scene, depsgraph, target_names):
    """Diagnostic equivalent of _ray_is_occluded, returning the first target hit."""
    from mathutils import Vector
    toward_viewer = Vector(view_direction).normalized()
    ray_direction = -toward_viewer
    origin = Vector(point) + toward_viewer * ray_distance
    remaining = ray_distance - 0.0005
    endpoint_tolerance = 0.00025
    for _ in range(12):
        hit, location, normal, face_index, hit_object, matrix = scene.ray_cast(
            depsgraph, origin, ray_direction, distance=remaining
        )
        if not hit:
            return False, "", remaining
        travelled = (location - origin).length
        remaining_after_hit = remaining - travelled
        if hit_object and hit_object.name in target_names:
            return remaining_after_hit > endpoint_tolerance, hit_object.name, remaining_after_hit
        remaining -= travelled + 0.0005
        if remaining <= 0.0005:
            return False, "", remaining
        origin = location + ray_direction * 0.0005
    return False, "", remaining


def _dedupe_projected_segments(segments, tolerance=0.02):
    """Merge coincident/overlapping projected edges; visible wins over hidden."""
    groups = {}
    for point_a, point_b, css in segments:
        dx = point_b[0] - point_a[0]
        dy = point_b[1] - point_a[1]
        length = math.hypot(dx, dy)
        if length < 0.05:
            continue
        ux, uy = dx / length, dy / length
        if ux < 0.0 or (abs(ux) < 1e-9 and uy < 0.0):
            ux, uy = -ux, -uy
        nx, ny = -uy, ux
        offset = nx * point_a[0] + ny * point_a[1]
        key = (int(round(ux * 10000.0)), int(round(uy * 10000.0)),
               int(round(offset / tolerance)))
        start = ux * point_a[0] + uy * point_a[1]
        end = ux * point_b[0] + uy * point_b[1]
        if end < start:
            start, end = end, start
        group = groups.setdefault(key, (ux, uy, offset, []))
        group[3].append((start, end, css))

    result = []
    for ux, uy, offset, intervals in groups.values():
        nx, ny = -uy, ux
        boundaries = sorted(set(value for item in intervals for value in item[:2]))
        pieces = []
        for index in range(len(boundaries) - 1):
            start, end = boundaries[index], boundaries[index + 1]
            if end - start < 0.05:
                continue
            middle = (start + end) * 0.5
            covering = [item[2] for item in intervals
                        if item[0] - tolerance <= middle <= item[1] + tolerance]
            if not covering:
                continue
            iso_colors = [value for value in covering if value.startswith("iso_")]
            css = iso_colors[0] if iso_colors else ("object-line" if "object-line" in covering else "hidden")
            if pieces and pieces[-1][2] == css and start - pieces[-1][1] <= tolerance:
                pieces[-1] = (pieces[-1][0], end, css)
            else:
                pieces.append((start, end, css))
        for start, end, css in pieces:
            point_a = (ux * start + nx * offset, uy * start + ny * offset)
            point_b = (ux * end + nx * offset, uy * end + ny * offset)
            result.append((point_a, point_b, css))
    return result


def _draw_edge_visibility(out, world_a, world_b, screen_a, screen_b,
                          view, scene, depsgraph, target_names, ray_distance,
                          line_css="object-line", projection_mode=None):
    # Keep a maximum sampling pitch of 15 mm while avoiding 32 redundant
    # ray casts on short fasteners, pads and small plate edges.
    world_length = (world_b - world_a).length
    intervals = max(2, min(32, int(math.ceil(world_length / 0.015))))
    direction = _view_direction(view, projection_mode)
    states = []
    for index in range(intervals):
        tm = (float(index) + 0.5) / intervals
        world_mid = world_a.lerp(world_b, tm)
        states.append(_ray_is_occluded(
            world_mid, direction, ray_distance, scene, depsgraph, target_names
        ))

    # A single unstable ray must not create two false visibility boundaries.
    smoothed = list(states)
    for index in range(intervals):
        left = states[max(0, index - 1)]
        right = states[min(intervals - 1, index + 1)]
        if left == right and states[index] != left:
            smoothed[index] = left
    states = smoothed

    run_start = 0
    run_state = states[0]
    for index in range(1, intervals + 1):
        if index == intervals or states[index] != run_state:
            t0 = float(run_start) / intervals
            t1 = float(index) / intervals
            x0 = screen_a[0] + (screen_b[0] - screen_a[0]) * t0
            y0 = screen_a[1] + (screen_b[1] - screen_a[1]) * t0
            x1 = screen_a[0] + (screen_b[0] - screen_a[0]) * t1
            y1 = screen_a[1] + (screen_b[1] - screen_a[1]) * t1
            # Hidden (occluded) edge portions are intentionally omitted.
            # Production drawings for this product show visible contours only.
            if not run_state:
                out.append(((x0, y0), (x1, y1), line_css))
            if index < intervals:
                run_start = index
                run_state = states[index]


def _view_bounds(objects_data, view, projection_mode=None):
    all_points = []
    projected = []
    for vertices, edges, edge_faces, face_data, object_name in objects_data:
        points = [_project(v, view, projection_mode) for v in vertices]
        projected.append((points, edges, edge_faces, vertices, face_data, object_name))
        all_points.extend(points)
    if not all_points:
        return None
    min_x = min(p[0] for p in all_points)
    max_x = max(p[0] for p in all_points)
    min_y = min(p[1] for p in all_points)
    max_y = max(p[1] for p in all_points)
    return (min_x, max_x, min_y, max_y,
            max(max_x - min_x, 0.001), max(max_y - min_y, 0.001), projected)


def _fit_common_scale(objects_data, view_boxes, projection_mode=None):
    scales = []
    for view, box in view_boxes.items():
        bounds = _view_bounds(objects_data, view, projection_mode)
        if bounds is None:
            continue
        span_x, span_y = bounds[4], bounds[5]
        scales.append(min((box[2] - 2 * VIEW_PAD) / span_x,
                          (box[3] - 2 * VIEW_PAD) / span_y))
    return min(scales) if scales else 0.01


def _filter_assembly_segments(segments, min_hidden_length=0.45,
                              min_visible_length=0.08):
    """Remove sheet-scale fragments that add noise to assembly views.

    Individual part drawings retain the complete v0.5.4 edge treatment.
    In an assembly sheet, very short hidden dashes are not legible at A4
    scale and obscure the main construction lines.
    """
    result = []
    for point_a, point_b, css in segments:
        length = math.hypot(point_b[0] - point_a[0],
                            point_b[1] - point_a[1])
        threshold = min_hidden_length if css == "hidden" else min_visible_length
        if length >= threshold:
            result.append((point_a, point_b, css))
    return result


def _face_fill_style(normal, material_name):
    """Return a restrained vector fill/stroke pair for an axonometric face."""
    light = (0.30, -0.45, 0.84)
    light_length = math.sqrt(sum(value * value for value in light))
    illumination = sum(normal[i] * light[i] for i in range(3)) / light_length
    wood = any(token in str(material_name).lower()
               for token in ("oak", "walnut", "wood"))
    dark_hardware = any(token in str(material_name).lower()
                        for token in ("darkened", "recess"))
    if wood:
        palette = ("#B49A78", "#8D7254", "#65503B")
        stroke = "#55432F"
    elif dark_hardware:
        palette = ("#89939A", "#626D75", "#424C54")
        stroke = "#303940"
    else:
        palette = ("#B8C0C5", "#929BA2", "#626D75")
        stroke = "#59656D"
    if illumination >= 0.42:
        return palette[0], stroke
    if illumination >= -0.12:
        return palette[1], stroke
    return palette[2], stroke



def _emit_projection_diagnostic(out, projected):
    """Append a compact, non-rendering object-name diagnostic for assembly ISO views."""
    names = sorted(set(str(item[5]) for item in projected if len(item) > 5))
    candidates = [name for name in names if re.search(r"plate|mount", name, re.IGNORECASE)]
    selected = candidates if candidates else names
    name_text = " | ".join(selected).replace("--", "- -")
    name_text = name_text.replace("\\n", " ").replace("\\r", " ")
    if len(name_text) > 2400:
        name_text = name_text[:2400] + "...[truncated]"
    out.append(
        "<!-- METALLIANO_PROJECTION_DIAGNOSTICS projected_objects=%d "
        "name_candidates=%d names=%s -->" % (len(names), len(candidates), name_text)
    )


def _polygon_area(poly):
    if len(poly) < 3:
        return 0.0
    return sum(
        poly[index][0] * poly[(index + 1) % len(poly)][1] -
        poly[(index + 1) % len(poly)][0] * poly[index][1]
        for index in range(len(poly))
    ) * 0.5


def _clip_polygon_half_plane(poly, a, b, c, keep_positive=True):
    """Clip a 2D polygon by a*x + b*y + c >= 0 (or <= 0)."""
    if len(poly) < 3:
        return []
    output = []
    epsilon = 1e-10
    for point, following in zip(poly, poly[1:] + poly[:1]):
        value = a * point[0] + b * point[1] + c
        next_value = a * following[0] + b * following[1] + c
        inside = value >= -epsilon if keep_positive else value <= epsilon
        next_inside = next_value >= -epsilon if keep_positive else next_value <= epsilon
        if inside and next_inside:
            output.append(following)
        elif inside and not next_inside:
            factor = value / (value - next_value)
            output.append((
                point[0] + factor * (following[0] - point[0]),
                point[1] + factor * (following[1] - point[1])
            ))
        elif not inside and next_inside:
            factor = value / (value - next_value)
            output.append((
                point[0] + factor * (following[0] - point[0]),
                point[1] + factor * (following[1] - point[1])
            ))
            output.append(following)

    cleaned = []
    for point in output:
        if not cleaned or math.hypot(
                point[0] - cleaned[-1][0], point[1] - cleaned[-1][1]) > 1e-8:
            cleaned.append(point)
    if len(cleaned) > 1 and math.hypot(
            cleaned[0][0] - cleaned[-1][0],
            cleaned[0][1] - cleaned[-1][1]) <= 1e-8:
        cleaned.pop()
    if len(cleaned) < 3 or abs(_polygon_area(cleaned)) <= 1e-10:
        return []
    return cleaned


def _polygon_is_convex(poly):
    if len(poly) < 4:
        return True
    signs = []
    for index in range(len(poly)):
        first = poly[index]
        second = poly[(index + 1) % len(poly)]
        third = poly[(index + 2) % len(poly)]
        cross = (
            (second[0] - first[0]) * (third[1] - second[1]) -
            (second[1] - first[1]) * (third[0] - second[0])
        )
        if abs(cross) > 1e-9:
            signs.append(cross > 0.0)
    return not signs or all(sign == signs[0] for sign in signs)


def _point_in_triangle_2d(point, a, b, c, orientation):
    cross_values = []
    for first, second in ((a, b), (b, c), (c, a)):
        cross_values.append(
            (second[0] - first[0]) * (point[1] - first[1]) -
            (second[1] - first[1]) * (point[0] - first[0])
        )
    return all(value * orientation >= -1e-9 for value in cross_values)


def _convex_polygon_pieces(poly):
    """Return convex pieces for clipping; normal generated faces remain one polygon."""
    if len(poly) < 3:
        return []
    if _polygon_is_convex(poly):
        return [poly]
    orientation = 1.0 if _polygon_area(poly) >= 0.0 else -1.0
    remaining = list(range(len(poly)))
    triangles = []
    guard = len(poly) * len(poly)
    while len(remaining) > 3 and guard > 0:
        guard -= 1
        ear_found = False
        for offset in range(len(remaining)):
            previous = remaining[offset - 1]
            current = remaining[offset]
            following = remaining[(offset + 1) % len(remaining)]
            a, b, c = poly[previous], poly[current], poly[following]
            cross = (
                (b[0] - a[0]) * (c[1] - b[1]) -
                (b[1] - a[1]) * (c[0] - b[0])
            )
            if cross * orientation <= 1e-9:
                continue
            if any(
                _point_in_triangle_2d(poly[index], a, b, c, orientation)
                for index in remaining
                if index not in (previous, current, following)
            ):
                continue
            triangles.append([a, b, c])
            del remaining[offset]
            ear_found = True
            break
        if not ear_found:
            break
    if len(remaining) == 3:
        triangles.append([poly[index] for index in remaining])
    if triangles and len(remaining) == 3:
        return triangles
    # Defensive fallback for malformed/self-intersecting source polygons.
    return [[poly[0], poly[index], poly[index + 1]]
            for index in range(1, len(poly) - 1)]


def _subtract_convex_polygon(subject, clip):
    """Return non-overlapping subject pieces outside one convex clip polygon."""
    if len(subject) < 3 or len(clip) < 3:
        return [subject] if len(subject) >= 3 else []
    clip_polygon = clip if _polygon_area(clip) >= 0.0 else list(reversed(clip))
    remaining = subject
    outside = []
    for first, second in zip(clip_polygon, clip_polygon[1:] + clip_polygon[:1]):
        dx = second[0] - first[0]
        dy = second[1] - first[1]
        # The interior of a counter-clockwise clip edge is its left half-plane.
        a, b = -dy, dx
        c = dy * first[0] - dx * first[1]
        outside_piece = _clip_polygon_half_plane(
            remaining, a, b, c, keep_positive=False
        )
        if outside_piece:
            outside.append(outside_piece)
        remaining = _clip_polygon_half_plane(
            remaining, a, b, c, keep_positive=True
        )
        if not remaining:
            break
    return outside


def _depth_plane(screen_points, world_points, direction):
    """Fit view-depth = A*x + B*y + C over one planar mesh face."""
    if len(screen_points) < 3 or len(world_points) != len(screen_points):
        return None
    depths = [
        sum(float(world[i]) * direction[i] for i in range(3))
        for world in world_points
    ]
    first = screen_points[0]
    for index in range(1, len(screen_points) - 1):
        second = screen_points[index]
        third = screen_points[index + 1]
        dx1, dy1 = second[0] - first[0], second[1] - first[1]
        dx2, dy2 = third[0] - first[0], third[1] - first[1]
        determinant = dx1 * dy2 - dx2 * dy1
        if abs(determinant) <= 1e-10:
            continue
        dz1 = depths[index] - depths[0]
        dz2 = depths[index + 1] - depths[0]
        a = (dz1 * dy2 - dz2 * dy1) / determinant
        b = (dx1 * dz2 - dx2 * dz1) / determinant
        c = depths[0] - a * first[0] - b * first[1]
        return (a, b, c)
    return None


def _polygon_bounds(poly):
    return (
        min(point[0] for point in poly), min(point[1] for point in poly),
        max(point[0] for point in poly), max(point[1] for point in poly)
    )


def _bounds_overlap(first, second, tolerance=1e-7):
    return not (
        first[2] < second[0] - tolerance or
        second[2] < first[0] - tolerance or
        first[3] < second[1] - tolerance or
        second[3] < first[1] - tolerance
    )


def _visible_plate_fragments(target, occluders, depth_tolerance=0.00005):
    """Clip a plate face to the exact projected regions not covered by nearer faces."""
    target_plane = target["depth_plane"]
    if target_plane is None:
        return [target["polygon"]]
    target_bounds = target["bounds"]
    visible = _convex_polygon_pieces(target["polygon"])
    for occluder in occluders:
        if occluder["face_id"] == target["face_id"]:
            continue
        if not _bounds_overlap(target_bounds, occluder["bounds"]):
            continue
        occ_plane = occluder["depth_plane"]
        if occ_plane is None:
            continue
        # Positive depth points toward the ISO observer. Keep only the part
        # of the occluder's projection that is nearer than the target face.
        a = occ_plane[0] - target_plane[0]
        b = occ_plane[1] - target_plane[1]
        c = occ_plane[2] - target_plane[2] - depth_tolerance
        for occ_piece in occluder["convex_pieces"]:
            nearer_region = _clip_polygon_half_plane(
                occ_piece, a, b, c, keep_positive=True
            )
            if not nearer_region:
                continue
            region_bounds = _polygon_bounds(nearer_region)
            if not _bounds_overlap(target_bounds, region_bounds):
                continue
            next_visible = []
            for visible_piece in visible:
                if not _bounds_overlap(_polygon_bounds(visible_piece), region_bounds):
                    next_visible.append(visible_piece)
                    continue
                next_visible.extend(
                    _subtract_convex_polygon(visible_piece, nearer_region)
                )
            visible = next_visible
            if not visible:
                return []
    return visible


def _draw_iso_callouts(out, projected, screen, callouts, visible_anchors=None):
    """Draw indexed leader lines for the eight individual mounting plates."""
    if not callouts:
        return
    projected_by_name = {item[5]: item for item in projected}
    visible_anchors = visible_anchors or {}
    anchors = []
    for object_name, part_number in callouts:
        item = projected_by_name.get(object_name)
        if item is None or not item[0]:
            continue
        screen_points = [screen(point) for point in item[0]]
        anchor = visible_anchors.get(object_name)
        if anchor is None:
            anchor = (
                (min(point[0] for point in screen_points) +
                 max(point[0] for point in screen_points)) * 0.5,
                (min(point[1] for point in screen_points) +
                 max(point[1] for point in screen_points)) * 0.5
            )
        anchors.append((str(part_number), anchor))
    if not anchors:
        return

    all_points = [screen(point) for item in projected for point in item[0]]
    min_x = min(point[0] for point in all_points)
    max_x = max(point[0] for point in all_points)
    min_y = min(point[1] for point in all_points)
    max_y = max(point[1] for point in all_points)
    center_x = (min_x + max_x) * 0.5

    for side in ("left", "right"):
        group = [
            item for item in anchors
            if (item[1][0] <= center_x if side == "left" else item[1][0] > center_x)
        ]
        group.sort(key=lambda item: item[1][1])
        if not group:
            continue
        slots = [
            min_y + (max_y - min_y) * (index + 1) / (len(group) + 1)
            for index in range(len(group))
        ]
        edge_x = min_x - 2.0 if side == "left" else max_x + 2.0
        text_x = edge_x - 1.2 if side == "left" else edge_x + 1.2
        anchor_mode = "end" if side == "left" else "start"
        for (part_number, anchor), label_y in zip(group, slots):
            elbow_x = edge_x
            points_text = "%.2f,%.2f %.2f,%.2f %.2f,%.2f" % (
                anchor[0], anchor[1], elbow_x, anchor[1], elbow_x, label_y
            )
            out.append('<polyline points="%s" class="thin"/>' % points_text)
            out.append('<circle cx="%.2f" cy="%.2f" r="0.55" fill="#111"/>' %
                       (anchor[0], anchor[1]))
            out.append(_svg_text(text_x, label_y + 0.9, part_number,
                                 2.8, "bold", anchor_mode))


def _draw_iso_faces(out, projected, screen, scene, depsgraph,
                    target_names, ray_distance, screen_transform,
                    assembly_mode=False, plate_visibility=False):
    """Draw ISO faces with exact projected occlusion for assembly drawings.

    Assembly mode clips every visible face against all nearer projected faces.
    Individual-part ISO drawings retain the lightweight painter's algorithm.
    """
    direction = _view_direction("ISO")
    records = []
    for object_index, item in enumerate(projected):
        points, edges, edge_faces, world_vertices, face_data, object_name = item
        for face_index, face in enumerate(face_data):
            indices, normal, material_name = face
            if len(indices) < 3:
                continue
            facing = sum(normal[i] * direction[i] for i in range(3))
            if facing <= 0.015:
                continue
            face_world = [world_vertices[index] for index in indices]
            face_screen = [screen(points[index]) for index in indices]
            if abs(_polygon_area(face_screen)) <= 1e-9:
                continue
            plane = _depth_plane(face_screen, face_world, direction)
            if plane is None:
                continue
            fill, unused_stroke = _face_fill_style(normal, material_name)
            records.append({
                "polygon": face_screen,
                "convex_pieces": _convex_polygon_pieces(face_screen),
                "bounds": _polygon_bounds(face_screen),
                "depth_plane": plane,
                "depth": sum(
                    sum(float(vertex[i]) * direction[i] for i in range(3))
                    for vertex in face_world
                ) / float(len(face_world)),
                "fill": fill,
                "face_id": (object_index, face_index),
                "object_name": object_name
            })

    # The average-depth painter's algorithm is adequate for isolated parts,
    # but fails for assemblies: intersecting projected faces can exchange
    # front/back order across their area. Clip every assembly face to the
    # regions where its depth is in front of all overlapping faces.
    exact_visibility = assembly_mode or plate_visibility
    if not exact_visibility:
        records.sort(key=lambda record: record["depth"])
        for record in records:
            points_text = " ".join(
                "%.3f,%.3f" % point for point in record["polygon"]
            )
            out.append('<polygon points="%s" fill="%s" fill-opacity="1" stroke="none"/>' %
                       (points_text, record["fill"]))
        return {}

    occluders = []
    for record in records:
        for piece in record["convex_pieces"]:
            occluders.append({
                "face_id": record["face_id"],
                "polygon": piece,
                "convex_pieces": [piece],
                "bounds": _polygon_bounds(piece),
                "depth_plane": record["depth_plane"]
            })

    visible_records = []
    anchor_totals = {}
    for target in records:
        fragments = _visible_plate_fragments(target, occluders)
        for fragment in fragments:
            if len(fragment) < 3 or abs(_polygon_area(fragment)) <= 1e-8:
                continue
            center_x = sum(point[0] for point in fragment) / float(len(fragment))
            center_y = sum(point[1] for point in fragment) / float(len(fragment))
            depth = (
                target["depth_plane"][0] * center_x +
                target["depth_plane"][1] * center_y +
                target["depth_plane"][2]
            )
            visible_records.append((
                depth, fragment, target["fill"], target["object_name"]
            ))
            area = abs(_polygon_area(fragment))
            total = anchor_totals.setdefault(
                target["object_name"], [0.0, 0.0, 0.0]
            )
            total[0] += center_x * area
            total[1] += center_y * area
            total[2] += area

    visible_anchors = {
        name: (value[0] / value[2], value[1] / value[2])
        for name, value in anchor_totals.items() if value[2] > 0.0
    }
    # Paint remaining fragments from far to near. Their projected interiors
    # no longer overlap where a nearer face exists, so order is now stable.
    visible_records.sort(key=lambda record: record[0])
    for depth, fragment, fill, object_name in visible_records:
        points_text = " ".join(
            "%.3f,%.3f" % point for point in fragment
        )
        out.append('<polygon points="%s" fill="%s" fill-opacity="1" stroke="none"/>' %
                   (points_text, fill))

    if assembly_mode and DRAWING_DIAGNOSTICS:
        _emit_projection_diagnostic(out, projected)
    return visible_anchors


def _draw_view(out, objects_data, view, box, label=None, common_scale=None,
               scene=None, depsgraph=None, target_names=None, ray_distance=10.0,
               assembly_mode=False, projection_mode=None, plate_visibility=False, iso_callouts=None):
    x, y, width, height = box
    bounds = _view_bounds(objects_data, view, projection_mode if view != "ISO" else None)
    if bounds is None:
        return None
    min_x, max_x, min_y, max_y, span_x, span_y, projected = bounds
    scale = common_scale if common_scale is not None else min(
        (width - 2 * VIEW_PAD) / span_x, (height - 2 * VIEW_PAD) / span_y
    )
    used_w = span_x * scale
    used_h = span_y * scale
    ox = x + (width - used_w) / 2.0
    oy = y + (height - used_h) / 2.0

    def screen(point):
        return (ox + (point[0] - min_x) * scale,
                oy + (max_y - point[1]) * scale)

    target_names = target_names or set()
    if view == "ISO":
        # Axonometry is intentionally polygon-only: no mesh edges, outlines,
        # edge visibility rays, or edge segmentation are generated.
        visible_anchors = _draw_iso_faces(
            out, projected, screen, scene, depsgraph, target_names,
            ray_distance, (ox, oy, scale, min_x, max_y),
            assembly_mode=assembly_mode, plate_visibility=plate_visibility
        )
        _draw_iso_callouts(out, projected, screen, iso_callouts, visible_anchors)
    else:
        view_segments = []
        for points, edges, edge_faces, world_vertices, face_data, object_name in projected:
            for a, b in edges:
                if a >= len(points) or b >= len(points):
                    continue
                edge_key = tuple(sorted((a, b)))
                if not _is_drawing_edge(edge_faces.get(edge_key, []), view,
                                        projection_mode):
                    continue
                p1 = screen(points[a])
                p2 = screen(points[b])
                if math.hypot(p2[0] - p1[0], p2[1] - p1[1]) < 0.05:
                    continue
                if scene is None or depsgraph is None:
                    view_segments.append((p1, p2, "object-line"))
                else:
                    _draw_edge_visibility(
                        view_segments, world_vertices[a], world_vertices[b],
                        p1, p2, view, scene, depsgraph, target_names,
                        ray_distance, "object-line",
                        projection_mode=projection_mode
                    )
        merge_tolerance = 0.06 if assembly_mode else 0.02
        final_segments = _dedupe_projected_segments(
            view_segments, tolerance=merge_tolerance
        )
        if assembly_mode:
            final_segments = _filter_assembly_segments(final_segments)
        for point_a, point_b, css in final_segments:
            out.append(_line(point_a[0], point_a[1], point_b[0], point_b[1], css))
    return {
        "scale": scale,
        "span_mm": (span_x * 1000.0, span_y * 1000.0),
        "screen_bounds": (ox, oy, ox + used_w, oy + used_h),
    }


def _draw_orthographic_group(out, objects_data, layout, scene,
                              depsgraph, target_names, ray_distance,
                              assembly_mode=False, projection_mode=None):
    scale = _fit_common_scale(objects_data, layout, projection_mode)
    for view in ("FRONT", "SIDE", "TOP"):
        drawing = _draw_view(out, objects_data, view, layout[view], None, scale,
                             scene, depsgraph, target_names, ray_distance,
                             assembly_mode=assembly_mode,
                             projection_mode=projection_mode)
        _draw_view_dimensions(out, view, drawing)
    denominator = (1000.0 / scale) if scale > 0 else 0.0
    return tr("М 1:%s") % _fmt(denominator)




def _material_label(value):
    material = str(value or "").strip()
    if material.lower() in ("steel", "сталь"):
        return tr("Сталь")
    if material.lower() in ("wood", "древесина"):
        return tr("Древесина")
    return material




def _write_svg(path, parts):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(parts + ["</svg>"]) + "\n")


def _display_part_name(value):
    """Remove internal category and part-number prefixes from drawing display names."""
    name = str(value or "Деталь").strip()
    categories = {
        "FRAME PART", "FRAME PLATE", "RAIL", "JOINT", "JOINT HARDWARE",
        "TOP FIXING", "FOOT", "TOP", "HARDWARE",
    }
    if " | " in name and name.split(" | ", 1)[0].strip().upper() in categories:
        name = name.split(" | ", 1)[1].strip()
    # Part numbers remain in the drawing designation and index, not in the title.
    name = re.sub(r"^P-\d+_", "", name, flags=re.IGNORECASE)
    return name

def _localized_part_name(value):
    """Translate stable generator display-name prefixes without changing geometry IDs."""
    name = _display_part_name(value)
    translations = (
        ("Solid timber slab", "Массивная деревянная столешница"),
        ("Left upright", "Левая стойка"),
        ("Right upright", "Правая стойка"),
        ("Lower side cross-member", "Нижняя боковая поперечина"),
        ("Side cross-member", "Боковая поперечина"),
        ("Top cross-member", "Верхняя поперечина"),
        ("Upper tabletop support", "Верхняя опорная пластина столешницы"),
        ("Detachable longitudinal tube", "Съёмная продольная связь"),
        ("Rail end plate", "Торцевая пластина продольной связи"),
        ("Washer", "Шайба"),
        ("Bolt head", "Головка болта"),
        ("Side mounting plate", "Боковая монтажная пластина"),
        ("Countersunk screw head", "Головка потайного самореза"),
        ("Levelling pad", "Регулируемая опора"),
    )
    for source, translated in translations:
        if name == source or name.startswith(source + " | "):
            return tr(translated) + name[len(source):]
    return name


def export_drawings(context, specification, output_dir):
    """Export A4 portrait ESKD-style SVG sheets; model geometry and BOM stay untouched."""
    if not isinstance(specification, dict):
        raise ValueError("Техническая спецификация отсутствует или имеет неверный формат.")
    rows = specification.get("parts") or []
    if not rows:
        raise ValueError("В BOM нет деталей для построения чертежей.")
    if not os.path.isdir(output_dir):
        os.makedirs(output_dir)

    depsgraph = context.evaluated_depsgraph_get()
    object_by_name = {obj.name: obj for obj in context.scene.objects}
    matched = []
    missing = []
    for row in rows:
        part_id = row.get("part_id") or row.get("name")
        obj = object_by_name.get(part_id)
        if obj is None or obj.type != "MESH":
            missing.append(str(part_id))
            continue
        data = _mesh_data(obj, depsgraph)
        if data and data[0]:
            matched.append((row, obj, data))

    if missing:
        raise ValueError("Не найдены mesh-объекты для позиций BOM: " + ", ".join(missing[:8]))
    if not matched:
        raise ValueError("Не найдено ни одной геометрической детали для чертежей.")

    created = []
    # A4 portrait drawing field above the 185 x 55 mm title block.
    view_layout = {
        "FRONT": (27.0, 16.0, 82.0, 91.0),
        "SIDE": (116.0, 16.0, 82.0, 91.0),
        "TOP": (27.0, 122.0, 82.0, 91.0),
    }
    iso_box = (116.0, 122.0, 82.0, 91.0)

    # Collapse repeated physical instances into one detail sheet. The assembly
    # below deliberately continues to use every matched object.
    grouped_parts = {}
    for row, obj, data in matched:
        key = _part_group_key(row, obj, depsgraph)
        group = grouped_parts.get(key)
        if group is None:
            group = {
                "row": row,
                "obj": obj,
                "data": data,
                "quantity": 0,
                "part_numbers": [],
                "object_names": set(),
            }
            grouped_parts[key] = group
        try:
            group["quantity"] += int(row.get("quantity", 1) or 1)
        except (TypeError, ValueError):
            group["quantity"] += 1
        part_number = row.get("part_number")
        if part_number and part_number not in group["part_numbers"]:
            group["part_numbers"].append(part_number)
        group["object_names"].add(obj.name)

    unique_parts = list(grouped_parts.values())
    for index, group in enumerate(unique_parts, 1):
        row, obj, data = group["row"], group["obj"], group["data"]
        number = row.get("part_number") or ("P-%03d" % index)
        raw_name = _display_part_name(row.get("name") or obj.name)
        name = _localized_part_name(row.get("name") or obj.name)
        drawing_no = "M-" + str(number)
        out = _document(name, drawing_no)
        object_names = group["object_names"]
        ray_distance = max((v.length for v in data[0]), default=1.0) * 8.0 + 1.0
        projection_mode = _part_projection_mode(data)
        scale_label = _draw_orthographic_group(
            out, [data], view_layout, context.scene, depsgraph,
            object_names, ray_distance, projection_mode=projection_mode
        )
        _draw_view(out, [data], "ISO", iso_box, None, None, context.scene,
                   depsgraph, object_names, ray_distance)
        _append_title_block(out, name, drawing_no,
                            _material_label(row.get("material")), scale_label,
                            quantity=group["quantity"])
        filename = "%s_%s.svg" % (_safe_name(number), _safe_name(raw_name)[:48])
        path = os.path.join(output_dir, filename)
        _write_svg(path, out)
        created.append(path)

    # Main table assembly: retain the existing four-view drawing.
    assembly_data = [item[2] for item in matched]
    assembly_names = {item[1].name for item in matched}
    all_world_vertices = [vertex for data in assembly_data for vertex in data[0]]
    ray_distance = max((v.length for v in all_world_vertices), default=1.0) * 8.0 + 1.0
    assembly_layout = {
        "FRONT": (27.0, 16.0, 82.0, 91.0),
        "SIDE": (116.0, 16.0, 82.0, 91.0),
        "TOP": (27.0, 122.0, 82.0, 91.0),
    }
    out = _document(tr("СБОРОЧНЫЙ ЧЕРТЁЖ — ОБЕДЕННЫЙ СТОЛ"), "M-ASM-001")
    scale_label = _draw_orthographic_group(
        out, assembly_data, assembly_layout, context.scene,
        depsgraph, assembly_names, ray_distance, assembly_mode=True
    )
    _draw_view(out, assembly_data, "ISO", iso_box, None, None, context.scene,
               depsgraph, assembly_names, ray_distance, assembly_mode=True)
    _append_title_block(out, tr("Стол обеденный. Сборочный чертёж"),
                        "M-ASM-001", "", scale_label)
    assembly_path = os.path.join(output_dir, "M-ASM-001_assembly.svg")
    _write_svg(assembly_path, out)
    created.append(assembly_path)

    # Underframe assembly: all generated metal parts, excluding the timber top.
    underframe_items = [
        item for item in matched
        if str(item[0].get("category", "")).upper() != "TOP"
    ]
    if not underframe_items:
        raise ValueError("Не удалось сформировать сборочный чертёж подстолья: металлические детали не найдены.")
    underframe_data = [item[2] for item in underframe_items]
    underframe_names = {item[1].name for item in underframe_items}
    underframe_vertices = [vertex for data in underframe_data for vertex in data[0]]
    underframe_ray_distance = max(
        (vertex.length for vertex in underframe_vertices), default=1.0
    ) * 8.0 + 1.0
    plate_callouts = [
        (item[1].name, item[0].get("part_number", "P-???"))
        for item in underframe_items
        if _is_side_mounting_plate_name(item[1].name)
    ]
    # Mounting plates are optional: export the underframe in its actual configuration.
    # When plates exist, their BOM indices must remain unique for drawing callouts.
    plate_numbers = [number for name, number in plate_callouts]
    if plate_callouts and len(set(plate_numbers)) != len(plate_numbers):
        raise ValueError("Боковые монтажные пластины имеют повторяющиеся индексы BOM.")
    out = _document(tr("СБОРОЧНЫЙ ЧЕРТЁЖ — ПОДСТОЛЬЕ"), "M-ASM-002")
    _draw_view(
        out, underframe_data, "ISO", (27.0, 16.0, 171.0, 205.0),
        None, None, context.scene, depsgraph, underframe_names,
        underframe_ray_distance, assembly_mode=True, plate_visibility=True,
        iso_callouts=plate_callouts
    )
    _append_title_block(
        out, tr("Подстолье. Сборочный чертёж"), "M-ASM-002", "",
        tr("Без масштаба"), quantity=1
    )
    underframe_path = os.path.join(output_dir, "M-ASM-002_underframe.svg")
    _write_svg(underframe_path, out)
    created.append(underframe_path)

    # One side support is the three FRAME PART members on the negative-X side.
    # The opposite side is its mirrored mate, so the drawing quantity is two.
    frame_items = [
        item for item in matched
        if str(item[0].get("category", "")).upper() == "FRAME PART"
    ]
    if not frame_items:
        raise ValueError("Не удалось сформировать сборочный чертёж боковой опоры: детали рамы не найдены.")
    frame_centres_x = [
        (min(vertex.x for vertex in item[2][0]) +
         max(vertex.x for vertex in item[2][0])) * 0.5
        for item in frame_items
    ]
    side_x = min(frame_centres_x)
    side_tolerance = max(0.001, abs(side_x) * 1e-5)
    side_support_items = [
        item for item, centre_x in zip(frame_items, frame_centres_x)
        if abs(centre_x - side_x) <= side_tolerance
    ]
    # Side-support composition is configuration-dependent: optional lower
    # cross-members and other enabled frame members change the item count.
    # Include every FRAME PART on the selected side; only an empty result is invalid.
    if not side_support_items:
        raise ValueError(
            "Не удалось сформировать сборочный чертёж боковой опоры: "
            "на выбранной стороне не найдены элементы рамы."
        )
    side_support_data = [item[2] for item in side_support_items]
    side_support_names = {item[1].name for item in side_support_items}
    side_support_vertices = [
        vertex for data in side_support_data for vertex in data[0]
    ]
    side_support_ray_distance = max(
        (vertex.length for vertex in side_support_vertices), default=1.0
    ) * 8.0 + 1.0
    out = _document(tr("СБОРОЧНЫЙ ЧЕРТЁЖ — БОКОВАЯ ОПОРА"), "M-ASM-003")
    side_scale_label = _draw_orthographic_group(
        out, side_support_data, assembly_layout, context.scene,
        depsgraph, side_support_names, side_support_ray_distance,
        assembly_mode=True
    )
    _draw_view(
        out, side_support_data, "ISO", iso_box, None, None, context.scene,
        depsgraph, side_support_names, side_support_ray_distance,
        assembly_mode=True
    )
    _append_title_block(
        out, tr("Боковая опора. Сборочный чертёж"), "M-ASM-003", "",
        side_scale_label, quantity=2
    )
    side_support_path = os.path.join(output_dir, "M-ASM-003_side_support.svg")
    _write_svg(side_support_path, out)
    created.append(side_support_path)

    index_path = os.path.join(output_dir, "DRAWING_INDEX.csv")
    with open(index_path, "w", encoding="utf-8-sig", newline="") as handle:
        handle.write(";".join(tr(label) for label in ("Чертёж", "Наименование детали", "Количество", "Материал", "Файл", "Обозначения деталей")) + "\n")
        for index, group in enumerate(unique_parts, 1):
            row, obj = group["row"], group["obj"]
            number = row.get("part_number") or ("P-%03d" % index)
            raw_display_name = _display_part_name(row.get("name") or obj.name)
            display_name = _localized_part_name(row.get("name") or obj.name)
            filename = "%s_%s.svg" % (_safe_name(number), _safe_name(raw_display_name)[:48])
            part_numbers = ", ".join(group["part_numbers"]) or number
            values = ["M-" + str(number), display_name, group["quantity"],
                      _material_label(row.get("material")), filename, part_numbers]
            handle.write(";".join('"%s"' % str(v).replace('"', '""') for v in values) + "\n")
    created.append(index_path)
    return created
