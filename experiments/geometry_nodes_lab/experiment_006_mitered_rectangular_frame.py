# Metalliano Geometry Nodes Lab — Experiment 006
# Blender 3.6+. Run from Blender Text Editor.
# Four-member rectangular frame with 45-degree mitered corner joints.
# Standalone experiment: does not modify the production add-on.

import bpy

OBJ = "METALLIANO_GN_TEST_MITERED_FRAME_006"
GROUP = "Metalliano | Mitered Rectangular Frame | GN Lab 006"


def math_node(nodes, op, label, xy, value=None):
    node = nodes.new("ShaderNodeMath")
    node.operation = op
    node.label = label
    node.location = xy
    if value is not None:
        node.inputs[1].default_value = value
    return node


def combine_node(nodes, label, xy):
    node = nodes.new("ShaderNodeCombineXYZ")
    node.label = label
    node.location = xy
    return node


def build_group():
    old = bpy.data.node_groups.get(GROUP)
    if old:
        bpy.data.node_groups.remove(old, do_unlink=True)

    group = bpy.data.node_groups.new(GROUP, "GeometryNodeTree")
    for name, default, minimum, maximum in (
        ("Frame Width (mm)", 700.0, 300.0, 1400.0),
        ("Frame Height (mm)", 710.0, 300.0, 1200.0),
        ("Profile Width (mm)", 80.0, 20.0, 200.0),
        ("Profile Depth (mm)", 60.0, 20.0, 200.0),
    ):
        socket = group.inputs.new("NodeSocketFloat", name)
        socket.default_value = default
        socket.min_value = minimum
        socket.max_value = maximum
    group.outputs.new("NodeSocketGeometry", "Geometry")

    nodes, links = group.nodes, group.links
    gi = nodes.new("NodeGroupInput")
    gi.location = (-1800, 0)
    go = nodes.new("NodeGroupOutput")
    go.location = (2200, 0)

    def math_link(op, a, b=None, label="Math", xy=(0, 0), constant=None):
        n = math_node(nodes, op, label, xy, constant)
        links.new(a, n.inputs[0])
        if b is not None:
            links.new(b, n.inputs[1])
        return n.outputs[0]

    def mm(value, y):
        return math_link("MULTIPLY", value, label="mm to metres",
                         xy=(-1550, y), constant=0.001)

    fw = mm(gi.outputs["Frame Width (mm)"], 700)
    fh = mm(gi.outputs["Frame Height (mm)"], 450)
    pw = mm(gi.outputs["Profile Width (mm)"], 200)
    pd = mm(gi.outputs["Profile Depth (mm)"], -50)

    half_fw = math_link("MULTIPLY", fw, label="Half frame width",
                        xy=(-1300, 700), constant=0.5)
    half_fh = math_link("MULTIPLY", fh, label="Half frame height",
                        xy=(-1300, 450), constant=0.5)
    half_pw = math_link("MULTIPLY", pw, label="Half profile width",
                        xy=(-1300, 200), constant=0.5)
    right_x = math_link("SUBTRACT", half_fw, half_pw,
                        "Right upright centre X", (-1050, 700))
    left_x = math_link("MULTIPLY", right_x, label="Left upright centre X",
                       xy=(-800, 700), constant=-1.0)
    top_z = math_link("SUBTRACT", fh, half_pw,
                      "Top cross-member centre Z", (-1050, 450))
    bottom_z = half_pw

    position = nodes.new("GeometryNodeInputPosition")
    position.location = (-1500, -500)
    separate = nodes.new("ShaderNodeSeparateXYZ")
    separate.location = (-1300, -500)
    links.new(position.outputs["Position"], separate.inputs["Vector"])
    px, py, pz = (separate.outputs["X"], separate.outputs["Y"],
                  separate.outputs["Z"])

    def make_member(label, size_x, size_y, size_z, tx, tz, mode, y):
        # A cube is deformed at its eight vertices. This produces planar
        # 45-degree end faces without Boolean cutters or overlapping parts.
        size = combine_node(nodes, label + " dimensions", (-1000, y))
        links.new(size_x, size.inputs["X"])
        links.new(size_y, size.inputs["Y"])
        links.new(size_z, size.inputs["Z"])

        cube = nodes.new("GeometryNodeMeshCube")
        cube.label = label + " source"
        cube.location = (-780, y)
        links.new(size.outputs["Vector"], cube.inputs["Size"])

        if mode == "top":
            z_plus_half = math_link("ADD", pz, half_pw,
                                    label + " local Z + half profile", (-1050, y - 220))
            sign_x = math_link("SIGN", px, label=label + " X side sign",
                               xy=(-1050, y - 390))
            shift = math_link("MULTIPLY", sign_x, z_plus_half,
                              label + " miter X shift", (-800, y - 220))
            new_x = math_link("SUBTRACT", px, shift,
                              label + " mitered X", (-550, y - 220))
            new_z = pz
        elif mode == "bottom":
            half_minus_z = math_link("SUBTRACT", half_pw, pz,
                                     label + " half profile - local Z", (-1050, y - 220))
            sign_x = math_link("SIGN", px, label=label + " X side sign",
                               xy=(-1050, y - 390))
            shift = math_link("MULTIPLY", sign_x, half_minus_z,
                              label + " miter X shift", (-800, y - 220))
            new_x = math_link("SUBTRACT", px, shift,
                              label + " mitered X", (-550, y - 220))
            new_z = pz
        elif mode == "right":
            x_plus_half = math_link("ADD", px, half_pw,
                                    label + " local X + half profile", (-1050, y - 220))
            sign_z = math_link("SIGN", pz, label=label + " Z side sign",
                               xy=(-1050, y - 390))
            shift = math_link("MULTIPLY", sign_z, x_plus_half,
                              label + " miter Z shift", (-800, y - 220))
            new_z = math_link("SUBTRACT", pz, shift,
                              label + " mitered Z", (-550, y - 220))
            new_x = px
        else:  # left
            x_minus_half = math_link("SUBTRACT", px, half_pw,
                                     label + " local X - half profile", (-1050, y - 220))
            sign_z = math_link("SIGN", pz, label=label + " Z side sign",
                               xy=(-1050, y - 390))
            shift = math_link("MULTIPLY", sign_z, x_minus_half,
                              label + " miter Z shift", (-800, y - 220))
            new_z = math_link("ADD", pz, shift,
                              label + " mitered Z", (-550, y - 220))
            new_x = px

        new_position = combine_node(nodes, label + " deformed vertex position",
                                    (-300, y - 100))
        links.new(new_x, new_position.inputs["X"])
        links.new(py, new_position.inputs["Y"])
        links.new(new_z, new_position.inputs["Z"])

        set_position = nodes.new("GeometryNodeSetPosition")
        set_position.label = label + " 45-degree miter"
        set_position.location = (-50, y)
        links.new(cube.outputs["Mesh"], set_position.inputs["Geometry"])
        links.new(new_position.outputs["Vector"], set_position.inputs["Position"])

        translation = combine_node(nodes, label + " placement", (180, y))
        links.new(tx, translation.inputs["X"])
        links.new(tz, translation.inputs["Z"])

        transform = nodes.new("GeometryNodeTransform")
        transform.label = label + " final placement"
        transform.location = (420, y)
        links.new(set_position.outputs["Geometry"], transform.inputs["Geometry"])
        links.new(translation.outputs["Vector"], transform.inputs["Translation"])
        return transform.outputs["Geometry"]

    # Horizontal members span the full outside width. Their ends are cut
    # diagonally to mate with the corresponding upright ends.
    top_geo = make_member("Top cross-member", fw, pd, pw,
                          math_link("MULTIPLY", fw, label="Top X = 0",
                                    xy=(-1050, 1100), constant=0.0),
                          top_z, "top", 1050)
    bottom_geo = make_member("Bottom cross-member", fw, pd, pw,
                             math_link("MULTIPLY", fw, label="Bottom X = 0",
                                       xy=(-1050, 1350), constant=0.0),
                             bottom_z, "bottom", 1350)

    right_geo = make_member("Right upright", pw, pd, fh,
                            right_x, half_fh, "right", -500)
    left_geo = make_member("Left upright", pw, pd, fh,
                           left_x, half_fh, "left", -1050)

    join = nodes.new("GeometryNodeJoinGeometry")
    join.label = "Assemble four mitred frame members"
    join.location = (1750, 0)
    for geometry in (top_geo, bottom_geo, right_geo, left_geo):
        links.new(geometry, join.inputs["Geometry"])
    links.new(join.outputs["Geometry"], go.inputs["Geometry"])
    return group


def main():
    old = bpy.data.objects.get(OBJ)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)

    node_group = build_group()
    mesh = bpy.data.meshes.new(OBJ + "_Mesh")
    obj = bpy.data.objects.new(OBJ, mesh)
    bpy.context.collection.objects.link(obj)
    modifier = obj.modifiers.new("Metalliano Geometry Nodes", "NODES")
    modifier.node_group = node_group

    for selected in list(bpy.context.selected_objects):
        selected.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    print("Metalliano GN Lab 006 ready. Four members have 45-degree mitered ends.")
    print("Inspect all four corners in Wireframe mode and test the four modifier inputs.")


main()
