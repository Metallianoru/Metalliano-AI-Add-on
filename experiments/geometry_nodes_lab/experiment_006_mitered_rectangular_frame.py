# Metalliano Geometry Nodes Lab — Experiment 006
# Blender 3.6+. Run from Blender Text Editor.
# Four-member rectangular frame with matching 45-degree miter joints.
# Standalone experiment: does not modify the production add-on.

import bpy

OBJ = "METALLIANO_GN_TEST_MITERED_FRAME_006"
GROUP = "Metalliano | Mitered Rectangular Frame | GN Lab 006"


def math_node(nodes, links, operation, label, location, a, b=None, constant=None):
    node = nodes.new("ShaderNodeMath")
    node.operation = operation
    node.label = label
    node.location = location
    links.new(a, node.inputs[0])
    if b is not None:
        links.new(b, node.inputs[1])
    elif constant is not None:
        node.inputs[1].default_value = constant
    return node.outputs[0]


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
    gi.location = (-1500, 500)
    go = nodes.new("NodeGroupOutput")
    go.location = (1700, 0)

    def to_metres(socket, y):
        return math_node(nodes, links, "MULTIPLY", "Millimetres to metres",
                         (-1250, y), socket, constant=0.001)

    fw = to_metres(gi.outputs["Frame Width (mm)"], 700)
    fh = to_metres(gi.outputs["Frame Height (mm)"], 500)
    pw = to_metres(gi.outputs["Profile Width (mm)"], 300)
    pd = to_metres(gi.outputs["Profile Depth (mm)"], 100)

    half_fw = math_node(nodes, links, "MULTIPLY", "Half frame width",
                        (-1000, 700), fw, constant=0.5)
    half_fh = math_node(nodes, links, "MULTIPLY", "Half frame height",
                        (-1000, 500), fh, constant=0.5)
    half_pw = math_node(nodes, links, "MULTIPLY", "Half profile width",
                        (-1000, 300), pw, constant=0.5)

    right_x = math_node(nodes, links, "SUBTRACT", "Right upright centre X",
                        (-750, 700), half_fw, half_pw)
    left_x = math_node(nodes, links, "MULTIPLY", "Left upright centre X",
                       (-500, 700), right_x, constant=-1.0)
    top_z = math_node(nodes, links, "SUBTRACT", "Top cross-member centre Z",
                      (-750, 500), fh, half_pw)

    # The Position field is evaluated on each source cube vertex. Each
    # member gets its own deformation field and then a rigid translation.
    position = nodes.new("GeometryNodeInputPosition")
    position.location = (-1000, -250)
    separate = nodes.new("ShaderNodeSeparateXYZ")
    separate.location = (-800, -250)
    links.new(position.outputs["Position"], separate.inputs["Vector"])
    local_x = separate.outputs["X"]
    local_y = separate.outputs["Y"]
    local_z = separate.outputs["Z"]

    def make_member(label, size_x, size_y, size_z, translate_x, translate_z,
                    cut_mode, x_side, y):
        size = nodes.new("ShaderNodeCombineXYZ")
        size.label = label + " dimensions"
        size.location = (-750, y)
        links.new(size_x, size.inputs["X"])
        links.new(size_y, size.inputs["Y"])
        links.new(size_z, size.inputs["Z"])

        cube = nodes.new("GeometryNodeMeshCube")
        cube.label = label + " source"
        cube.location = (-500, y)
        links.new(size.outputs["Vector"], cube.inputs["Size"])

        if cut_mode in ("top", "bottom"):
            # Horizontal rails: end plane is diagonal in X-Z and spans Y.
            sign_x = math_node(nodes, links, "SIGN", label + " left/right",
                               (-750, y - 220), local_x)
            if cut_mode == "top":
                distance = math_node(nodes, links, "SUBTRACT",
                                     label + " half width minus local Z",
                                     (-500, y - 220), half_pw, local_z)
            else:
                distance = math_node(nodes, links, "ADD",
                                     label + " local Z plus half width",
                                     (-500, y - 220), local_z, half_pw)
            signed_distance = math_node(nodes, links, "MULTIPLY",
                                         label + " signed miter offset",
                                         (-250, y - 220), sign_x, distance)
            new_x = math_node(nodes, links, "SUBTRACT",
                              label + " mitered X", (0, y - 220),
                              local_x, signed_distance)
            new_z = local_z
        else:
            # Uprights: upper/lower end planes are the matching inverse cuts.
            sign_z = math_node(nodes, links, "SIGN", label + " top/bottom",
                               (-750, y - 220), local_z)
            if x_side > 0:
                inner_distance = math_node(nodes, links, "SUBTRACT",
                                           label + " half width minus local X",
                                           (-500, y - 220), half_pw, local_x)
            else:
                inner_distance = math_node(nodes, links, "ADD",
                                           label + " half width plus local X",
                                           (-500, y - 220), half_pw, local_x)
            signed_distance = math_node(nodes, links, "MULTIPLY",
                                         label + " signed miter offset",
                                         (-250, y - 220), sign_z, inner_distance)
            new_z = math_node(nodes, links, "SUBTRACT",
                              label + " mitered Z", (0, y - 220),
                              local_z, signed_distance)
            new_x = local_x

        new_position = nodes.new("ShaderNodeCombineXYZ")
        new_position.label = label + " corrected vertex position"
        new_position.location = (250, y - 100)
        links.new(new_x, new_position.inputs["X"])
        links.new(local_y, new_position.inputs["Y"])
        links.new(new_z, new_position.inputs["Z"])

        set_position = nodes.new("GeometryNodeSetPosition")
        set_position.label = label + " 45-degree miter"
        set_position.location = (500, y)
        links.new(cube.outputs["Mesh"], set_position.inputs["Geometry"])
        links.new(new_position.outputs["Vector"], set_position.inputs["Position"])

        translation = nodes.new("ShaderNodeCombineXYZ")
        translation.label = label + " placement"
        translation.location = (700, y - 100)
        links.new(translate_x, translation.inputs["X"])
        links.new(translate_z, translation.inputs["Z"])

        transform = nodes.new("GeometryNodeTransform")
        transform.label = label + " final placement"
        transform.location = (950, y)
        links.new(set_position.outputs["Geometry"], transform.inputs["Geometry"])
        links.new(translation.outputs["Vector"], transform.inputs["Translation"])
        return transform.outputs["Geometry"]

    zero = math_node(nodes, links, "MULTIPLY", "Zero X",
                     (-750, 1100), fw, constant=0.0)

    top_geo = make_member("Top cross-member", fw, pd, pw,
                          zero, top_z, "top", 0, 1100)
    bottom_geo = make_member("Bottom cross-member", fw, pd, pw,
                             zero, half_pw, "bottom", 0, 800)
    right_geo = make_member("Right upright", pw, pd, fh,
                            right_x, half_fh, "upright", 1, -100)
    left_geo = make_member("Left upright", pw, pd, fh,
                           left_x, half_fh, "upright", -1, -500)

    join = nodes.new("GeometryNodeJoinGeometry")
    join.label = "Assemble four matching mitered members"
    join.location = (1400, 0)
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

    print("Metalliano GN Lab 006 updated.")
    print("The four member ends now use paired 45-degree planes in the X-Z frame plane.")
    print("Inspect all four corners in Front Orthographic / Wireframe, then test the four inputs.")


main()
