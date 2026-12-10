# Metalliano Geometry Nodes Lab — Experiment 008
# Blender 3.6+. Run from Blender Text Editor.
# Two rigid rectangular-profile segments with an adjustable hinge angle.
# The moving segment rotates in the X-Z plane around the Y axis.
# Standalone experiment: does not modify the production add-on.

import bpy
import math

OBJ = "METALLIANO_GN_TEST_ADJUSTABLE_HINGE_008"
GROUP = "Metalliano | Adjustable Hinge | GN Lab 008"


def math_node(nodes, links, operation, label, location, input_a, input_b=None, value_b=None):
    node = nodes.new("ShaderNodeMath")
    node.operation = operation
    node.label = label
    node.location = location
    links.new(input_a, node.inputs[0])
    if input_b is not None:
        links.new(input_b, node.inputs[1])
    elif value_b is not None:
        node.inputs[1].default_value = value_b
    return node.outputs[0]


def build_group():
    old = bpy.data.node_groups.get(GROUP)
    if old:
        bpy.data.node_groups.remove(old, do_unlink=True)

    group = bpy.data.node_groups.new(GROUP, "GeometryNodeTree")
    for name, default, minimum, maximum in (
        ("Segment Length (mm)", 700.0, 100.0, 1400.0),
        ("Profile Width (mm)", 80.0, 20.0, 200.0),
        ("Profile Depth (mm)", 60.0, 20.0, 200.0),
        ("Hinge Angle (deg)", 90.0, 0.0, 90.0),
    ):
        socket = group.inputs.new("NodeSocketFloat", name)
        socket.default_value = default
        socket.min_value = minimum
        socket.max_value = maximum
    group.outputs.new("NodeSocketGeometry", "Geometry")

    nodes, links = group.nodes, group.links
    group_input = nodes.new("NodeGroupInput")
    group_input.location = (-1200, 200)
    group_output = nodes.new("NodeGroupOutput")
    group_output.location = (1250, 0)

    def to_metres(socket, y):
        return math_node(nodes, links, "MULTIPLY", "Millimetres to metres",
                         (-950, y), socket, value_b=0.001)

    length = to_metres(group_input.outputs["Segment Length (mm)"], 500)
    width = to_metres(group_input.outputs["Profile Width (mm)"], 300)
    depth = to_metres(group_input.outputs["Profile Depth (mm)"], 100)
    half_length = math_node(nodes, links, "MULTIPLY", "Half segment length",
                            (-700, 500), length, value_b=0.5)

    # Convert the user-facing angle to radians. Positive UI angles move
    # the second segment from +X toward +Z (rotation around world Y is negative).
    angle_radians = math_node(
        nodes, links, "MULTIPLY", "Degrees to radians",
        (-950, -250), group_input.outputs["Hinge Angle (deg)"],
        value_b=math.pi / 180.0
    )
    negative_angle = math_node(
        nodes, links, "MULTIPLY", "Rotation around Y",
        (-700, -250), angle_radians, value_b=-1.0
    )
    angle_cos = math_node(
        nodes, links, "COSINE", "Cosine for pivot offset",
        (-450, -150), angle_radians
    )
    angle_sin = math_node(
        nodes, links, "SINE", "Sine for pivot offset",
        (-450, -350), angle_radians
    )
    offset_x = math_node(
        nodes, links, "MULTIPLY", "Moving centre X",
        (-200, -100), half_length, angle_cos
    )
    offset_z = math_node(
        nodes, links, "MULTIPLY", "Moving centre Z",
        (-200, -300), half_length, angle_sin
    )

    size = nodes.new("ShaderNodeCombineXYZ")
    size.label = "Rectangular profile segment dimensions"
    size.location = (-450, 350)
    links.new(length, size.inputs["X"])
    links.new(depth, size.inputs["Y"])
    links.new(width, size.inputs["Z"])

    fixed_cube = nodes.new("GeometryNodeMeshCube")
    fixed_cube.label = "Fixed horizontal segment"
    fixed_cube.location = (-150, 550)
    links.new(size.outputs["Vector"], fixed_cube.inputs["Size"])

    moving_cube = nodes.new("GeometryNodeMeshCube")
    moving_cube.label = "Moving segment source"
    moving_cube.location = (-150, -550)
    links.new(size.outputs["Vector"], moving_cube.inputs["Size"])

    fixed_translation = nodes.new("ShaderNodeCombineXYZ")
    fixed_translation.label = "Fixed segment centre"
    fixed_translation.location = (100, 650)
    links.new(half_length, fixed_translation.inputs["X"])

    fixed_transform = nodes.new("GeometryNodeTransform")
    fixed_transform.label = "Fixed segment placement"
    fixed_transform.location = (350, 500)
    links.new(fixed_cube.outputs["Mesh"], fixed_transform.inputs["Geometry"])
    links.new(fixed_translation.outputs["Vector"], fixed_transform.inputs["Translation"])

    rotation = nodes.new("ShaderNodeCombineXYZ")
    rotation.label = "Adjustable hinge rotation around Y"
    rotation.location = (100, -450)
    links.new(negative_angle, rotation.inputs["Y"])

    moving_translation = nodes.new("ShaderNodeCombineXYZ")
    moving_translation.label = "Moving segment centre from hinge pivot"
    moving_translation.location = (100, -150)
    links.new(offset_x, moving_translation.inputs["X"])
    links.new(offset_z, moving_translation.inputs["Z"])

    moving_transform = nodes.new("GeometryNodeTransform")
    moving_transform.label = "Moving segment rotated around fixed hinge"
    moving_transform.location = (600, -350)
    links.new(moving_cube.outputs["Mesh"], moving_transform.inputs["Geometry"])
    links.new(rotation.outputs["Vector"], moving_transform.inputs["Rotation"])
    links.new(moving_translation.outputs["Vector"], moving_transform.inputs["Translation"])

    join = nodes.new("GeometryNodeJoinGeometry")
    join.label = "Join two rigid sections"
    join.location = (950, 100)
    links.new(fixed_transform.outputs["Geometry"], join.inputs["Geometry"])
    links.new(moving_transform.outputs["Geometry"], join.inputs["Geometry"])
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

    print("Metalliano GN Lab 008 ready.")
    print("Adjust Hinge Angle (deg) from 0 to 90 in the modifier.")
    print("The moving segment rotates around the shared origin in the X-Z plane.")
    print("At 0 degrees the two sections are collinear; this is expected.")


main()
