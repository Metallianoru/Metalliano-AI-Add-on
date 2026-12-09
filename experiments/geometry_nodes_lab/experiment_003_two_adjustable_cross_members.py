# Metalliano Geometry Nodes Lab — Experiment 003
# Blender 3.6+. Run from Blender Text Editor.
# Creates a standalone test object; does not modify the Metalliano add-on.

import bpy

OBJ = "METALLIANO_GN_TEST_FRAME_003"
GROUP = "Metalliano | Side Frame | GN Lab 003"

def math_node(nodes, op, label, xy, b=None):
    n = nodes.new("ShaderNodeMath")
    n.operation = op
    n.label = label
    n.location = xy
    if b is not None:
        n.inputs[1].default_value = b
    return n

def combine(nodes, label, xy):
    n = nodes.new("ShaderNodeCombineXYZ")
    n.label = label
    n.location = xy
    return n

def cube(nodes, label, xy):
    n = nodes.new("GeometryNodeMeshCube")
    n.label = label
    n.location = xy
    return n

def transform(nodes, label, xy):
    n = nodes.new("GeometryNodeTransform")
    n.label = label
    n.location = xy
    return n

def build_group():
    old = bpy.data.node_groups.get(GROUP)
    if old:
        bpy.data.node_groups.remove(old, do_unlink=True)

    g = bpy.data.node_groups.new(GROUP, "GeometryNodeTree")
    for name, default, lo, hi in (
        ("Frame Width (mm)", 700.0, 300.0, 1400.0),
        ("Frame Height (mm)", 710.0, 300.0, 1200.0),
        ("Upper Cross-member Center Height (mm)", 670.0, 100.0, 1100.0),
        ("Profile Width (mm)", 80.0, 10.0, 200.0),
        ("Profile Depth (mm)", 60.0, 10.0, 200.0),
        ("Cross-member Center Height (mm)", 355.0, 100.0, 1100.0),
    ):
        s = g.inputs.new("NodeSocketFloat", name)
        s.default_value, s.min_value, s.max_value = default, lo, hi
    g.outputs.new("NodeSocketGeometry", "Geometry")

    n, l = g.nodes, g.links
    gi = n.new("NodeGroupInput"); gi.location = (-1000, 0)
    go = n.new("NodeGroupOutput"); go.location = (1000, 0)

    def convert(socket, y):
        m = math_node(n, "MULTIPLY", "mm to metres", (-800, y), 0.001)
        l.new(socket, m.inputs[0])
        return m.outputs[0]

    fw = convert(gi.outputs["Frame Width (mm)"], 500)
    fh = convert(gi.outputs["Frame Height (mm)"], 250)
    upper_z = convert(gi.outputs["Upper Cross-member Center Height (mm)"], 100)
    pw = convert(gi.outputs["Profile Width (mm)"], 0)
    pd = convert(gi.outputs["Profile Depth (mm)"], -250)
    mid_z = convert(gi.outputs["Cross-member Center Height (mm)"], -500)

    half_w = math_node(n, "MULTIPLY", "Half width", (-580, 600), 0.5)
    l.new(fw, half_w.inputs[0])
    half_h = math_node(n, "MULTIPLY", "Half height", (-580, 400), 0.5)
    l.new(fh, half_h.inputs[0])
    half_p = math_node(n, "MULTIPLY", "Half profile", (-580, 200), 0.5)
    l.new(pw, half_p.inputs[0])

    # Two full-height uprights, centered symmetrically.
    upr_size = combine(n, "Upright size", (-350, -100))
    l.new(pw, upr_size.inputs["X"]); l.new(pd, upr_size.inputs["Y"]); l.new(fh, upr_size.inputs["Z"])
    upr = cube(n, "Vertical uprights", (-100, -100))
    l.new(upr_size.outputs["Vector"], upr.inputs["Size"])

    x_left = math_node(n, "SUBTRACT", "Left X", (-350, 600))
    l.new(half_w.outputs[0], x_left.inputs[0]); l.new(half_p.outputs[0], x_left.inputs[1])
    x_right = math_node(n, "MULTIPLY", "Right X", (-100, 600), -1.0)
    l.new(x_left.outputs[0], x_right.inputs[0])

    p_left = combine(n, "Left upright position", (120, 500))
    l.new(x_left.outputs[0], p_left.inputs["X"]); l.new(half_h.outputs[0], p_left.inputs["Z"])
    p_right = combine(n, "Right upright position", (120, 300))
    l.new(x_right.outputs[0], p_right.inputs["X"]); l.new(half_h.outputs[0], p_right.inputs["Z"])

    t_left = transform(n, "Left upright", (360, 100))
    t_right = transform(n, "Right upright", (360, -100))
    for t, p in ((t_left, p_left), (t_right, p_right)):
        l.new(upr.outputs["Mesh"], t.inputs["Geometry"])
        l.new(p.outputs["Vector"], t.inputs["Translation"])

    # Two cross-members fit between the uprights.
    two_pw = math_node(n, "MULTIPLY", "Two profile widths", (-350, -450), 2.0)
    l.new(pw, two_pw.inputs[0])
    span = math_node(n, "SUBTRACT", "Clear span", (-100, -450))
    l.new(fw, span.inputs[0]); l.new(two_pw.outputs[0], span.inputs[1])

    cross_size = combine(n, "Cross-member size", (120, -450))
    l.new(span.outputs[0], cross_size.inputs["X"])
    l.new(pd, cross_size.inputs["Y"]); l.new(pw, cross_size.inputs["Z"])
    cross = cube(n, "Top and bottom cross-members", (360, -450))
    l.new(cross_size.outputs["Vector"], cross.inputs["Size"])

    z_bottom = math_node(n, "MULTIPLY", "Bottom Z", (-350, -700), 0.5)
    l.new(pw, z_bottom.inputs[0])

    p_bottom = combine(n, "Bottom cross-member position", (360, -700))
    p_top = combine(n, "Top cross-member position", (360, -900))
    l.new(z_bottom.outputs[0], p_bottom.inputs["Z"])
    l.new(upper_z, p_top.inputs["Z"])
    p_mid = combine(n, "Middle cross-member position", (360, -1100))
    l.new(mid_z, p_mid.inputs["Z"])

    t_bottom = transform(n, "Bottom cross-member", (600, -500))
    t_top = transform(n, "Adjustable upper cross-member", (600, -720))
    t_mid = transform(n, "Adjustable middle cross-member", (600, -940))
    for t, p in ((t_bottom, p_bottom), (t_top, p_top), (t_mid, p_mid)):
        l.new(cross.outputs["Mesh"], t.inputs["Geometry"])
        l.new(p.outputs["Vector"], t.inputs["Translation"])

    join = n.new("GeometryNodeJoinGeometry")
    join.label = "Assemble side frame"; join.location = (800, 0)
    for t in (t_left, t_right, t_bottom, t_top, t_mid):
        l.new(t.outputs["Geometry"], join.inputs["Geometry"])
    l.new(join.outputs["Geometry"], go.inputs["Geometry"])
    return g

def main():
    old = bpy.data.objects.get(OBJ)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    g = build_group()
    mesh = bpy.data.meshes.new(OBJ + "_Mesh")
    obj = bpy.data.objects.new(OBJ, mesh)
    bpy.context.collection.objects.link(obj)
    mod = obj.modifiers.new("Metalliano Geometry Nodes", "NODES")
    mod.node_group = g
    for selected in list(bpy.context.selected_objects):
        selected.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    print("Metalliano GN Lab 003 ready. Edit the six inputs in the Geometry Nodes modifier.")

main()
