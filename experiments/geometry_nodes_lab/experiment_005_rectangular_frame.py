# Metalliano Geometry Nodes Lab — Experiment 005
# Blender 3.6+. Run from Blender Text Editor.
# Builds a four-member rectangular frame from separate profile elements.
# Standalone experiment: does not modify the production add-on.

import bpy

OBJ = "METALLIANO_GN_TEST_RECTANGULAR_FRAME_005"
GROUP = "Metalliano | Rectangular Frame | GN Lab 005"


def math_node(nodes, op, label, xy, b=None):
    node = nodes.new("ShaderNodeMath")
    node.operation = op
    node.label = label
    node.location = xy
    if b is not None:
        node.inputs[1].default_value = b
    return node


def combine(nodes, label, xy):
    node = nodes.new("ShaderNodeCombineXYZ")
    node.label = label
    node.location = xy
    return node


def cube(nodes, label, xy):
    node = nodes.new("GeometryNodeMeshCube")
    node.label = label
    node.location = xy
    return node


def transform(nodes, label, xy):
    node = nodes.new("GeometryNodeTransform")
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
    group_input = nodes.new("NodeGroupInput")
    group_input.location = (-1000, 0)
    group_output = nodes.new("NodeGroupOutput")
    group_output.location = (1100, 0)

    def mm_to_m(socket, y):
        node = math_node(nodes, "MULTIPLY", "mm to metres", (-800, y), 0.001)
        links.new(socket, node.inputs[0])
        return node.outputs[0]

    frame_width = mm_to_m(group_input.outputs["Frame Width (mm)"], 550)
    frame_height = mm_to_m(group_input.outputs["Frame Height (mm)"], 300)
    profile_width = mm_to_m(group_input.outputs["Profile Width (mm)"], 50)
    profile_depth = mm_to_m(group_input.outputs["Profile Depth (mm)"], -200)

    half_width = math_node(nodes, "MULTIPLY", "Half frame width", (-580, 650), 0.5)
    links.new(frame_width, half_width.inputs[0])
    half_height = math_node(nodes, "MULTIPLY", "Half frame height", (-580, 450), 0.5)
    links.new(frame_height, half_height.inputs[0])
    half_profile = math_node(nodes, "MULTIPLY", "Half profile width", (-580, 250), 0.5)
    links.new(profile_width, half_profile.inputs[0])

    # Uprights: full frame height, placed symmetrically at the outside edges.
    upright_size = combine(nodes, "Upright dimensions", (-350, -100))
    links.new(profile_width, upright_size.inputs["X"])
    links.new(profile_depth, upright_size.inputs["Y"])
    links.new(frame_height, upright_size.inputs["Z"])
    upright_cube = cube(nodes, "Vertical profile source", (-100, -100))
    links.new(upright_size.outputs["Vector"], upright_cube.inputs["Size"])

    x_left = math_node(nodes, "SUBTRACT", "Left upright X", (-350, 600))
    links.new(half_width.outputs[0], x_left.inputs[0])
    links.new(half_profile.outputs[0], x_left.inputs[1])
    x_right = math_node(nodes, "MULTIPLY", "Right upright X", (-100, 600), -1.0)
    links.new(x_left.outputs[0], x_right.inputs[0])

    left_position = combine(nodes, "Left upright position", (120, 500))
    right_position = combine(nodes, "Right upright position", (120, 300))
    links.new(x_left.outputs[0], left_position.inputs["X"])
    links.new(x_right.outputs[0], right_position.inputs["X"])
    links.new(half_height.outputs[0], left_position.inputs["Z"])
    links.new(half_height.outputs[0], right_position.inputs["Z"])

    left_upright = transform(nodes, "Left upright", (360, 100))
    right_upright = transform(nodes, "Right upright", (360, -100))
    for node, position in ((left_upright, left_position), (right_upright, right_position)):
        links.new(upright_cube.outputs["Mesh"], node.inputs["Geometry"])
        links.new(position.outputs["Vector"], node.inputs["Translation"])

    # Cross-members fit exactly between the inner faces of the uprights.
    two_profiles = math_node(nodes, "MULTIPLY", "Two profile widths", (-350, -450), 2.0)
    links.new(profile_width, two_profiles.inputs[0])
    clear_span = math_node(nodes, "SUBTRACT", "Clear span between uprights", (-100, -450))
    links.new(frame_width, clear_span.inputs[0])
    links.new(two_profiles.outputs[0], clear_span.inputs[1])

    cross_size = combine(nodes, "Cross-member dimensions", (120, -450))
    links.new(clear_span.outputs[0], cross_size.inputs["X"])
    links.new(profile_depth, cross_size.inputs["Y"])
    links.new(profile_width, cross_size.inputs["Z"])
    cross_cube = cube(nodes, "Horizontal profile source", (360, -450))
    links.new(cross_size.outputs["Vector"], cross_cube.inputs["Size"])

    half_profile_z = math_node(nodes, "MULTIPLY", "Half profile height", (-350, -700), 0.5)
    links.new(profile_width, half_profile_z.inputs[0])
    top_z = math_node(nodes, "SUBTRACT", "Top cross-member centre", (-100, -700))
    links.new(frame_height, top_z.inputs[0])
    links.new(half_profile_z.outputs[0], top_z.inputs[1])

    bottom_position = combine(nodes, "Bottom cross-member position", (360, -700))
    top_position = combine(nodes, "Top cross-member position", (360, -900))
    links.new(half_profile_z.outputs[0], bottom_position.inputs["Z"])
    links.new(top_z.outputs[0], top_position.inputs["Z"])

    bottom = transform(nodes, "Bottom cross-member", (600, -500))
    top = transform(nodes, "Top cross-member", (600, -720))
    for node, position in ((bottom, bottom_position), (top, top_position)):
        links.new(cross_cube.outputs["Mesh"], node.inputs["Geometry"])
        links.new(position.outputs["Vector"], node.inputs["Translation"])

    join = nodes.new("GeometryNodeJoinGeometry")
    join.label = "Assemble four frame members"
    join.location = (850, 0)
    for node in (left_upright, right_upright, bottom, top):
        links.new(node.outputs["Geometry"], join.inputs["Geometry"])
    links.new(join.outputs["Geometry"], group_output.inputs["Geometry"])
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
    print("Metalliano GN Lab 005 ready. Four separate frame members are generated.")
    print("Test the four inputs in the Geometry Nodes modifier.")


main()
