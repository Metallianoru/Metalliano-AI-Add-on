# Metalliano Geometry Nodes Lab — Experiment 007
# Blender 3.6+. Run from Blender Text Editor.
# Two rigid rectangular-profile segments meeting at one fixed 90-degree hinge.
# The second segment rotates in the X-Z plane around the Y axis.
# Standalone experiment: does not modify the production add-on.

import bpy
import math

OBJ = "METALLIANO_GN_TEST_SINGLE_HINGE_007"
GROUP = "Metalliano | Single Hinge 90 Degrees | GN Lab 007"


def math_node(nodes, links, operation, label, location, source, constant):
    node = nodes.new("ShaderNodeMath")
    node.operation = operation
    node.label = label
    node.location = location
    links.new(source, node.inputs[0])
    node.inputs[1].default_value = constant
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
    ):
        socket = group.inputs.new("NodeSocketFloat", name)
        socket.default_value = default
        socket.min_value = minimum
        socket.max_value = maximum
    group.outputs.new("NodeSocketGeometry", "Geometry")

    nodes = group.nodes
    links = group.links
    group_input = nodes.new("NodeGroupInput")
    group_input.location = (-900, 200)
    group_output = nodes.new("NodeGroupOutput")
    group_output.location = (900, 0)

    def to_metres(socket, y):
        return math_node(nodes, links, "MULTIPLY", "Millimetres to metres",
                         (-650, y), socket, 0.001)

    length = to_metres(group_input.outputs["Segment Length (mm)"], 400)
    width = to_metres(group_input.outputs["Profile Width (mm)"], 200)
    depth = to_metres(group_input.outputs["Profile Depth (mm)"], 0)

    half_length = math_node(nodes, links, "MULTIPLY", "Half segment length",
                             (-400, 400), length, 0.5)

    size = nodes.new("ShaderNodeCombineXYZ")
    size.label = "Rectangular profile segment dimensions"
    size.location = (-150, 100)
    links.new(length, size.inputs["X"])
    links.new(depth, size.inputs["Y"])
    links.new(width, size.inputs["Z"])

    fixed_cube = nodes.new("GeometryNodeMeshCube")
    fixed_cube.label = "Fixed horizontal segment"
    fixed_cube.location = (50, 450)
    links.new(size.outputs["Vector"], fixed_cube.inputs["Size"])

    moving_cube = nodes.new("GeometryNodeMeshCube")
    moving_cube.label = "Moving segment source"
    moving_cube.location = (50, -100)
    links.new(size.outputs["Vector"], moving_cube.inputs["Size"])

    fixed_translation = nodes.new("ShaderNodeCombineXYZ")
    fixed_translation.label = "Fixed segment centre"
    fixed_translation.location = (50, 650)
    links.new(half_length, fixed_translation.inputs["X"])
    # The first segment runs from X=0 to X=Length.
    # Its centre is therefore at +Length/2.
    fixed_translation.inputs["X"].default_value = 0.0
    links.new(half_length, fixed_translation.inputs["X"])

    fixed_transform = nodes.new("GeometryNodeTransform")
    fixed_transform.label = "Fixed segment placement"
    fixed_transform.location = (300, 450)
    links.new(fixed_cube.outputs["Mesh"], fixed_transform.inputs["Geometry"])
    links.new(fixed_translation.outputs["Vector"], fixed_transform.inputs["Translation"])

    # Rotate the second segment by -90 degrees around Y. Its local +X axis
    # becomes world +Z. Translate its centre to (0, 0, Length/2), so its
    # lower end lands exactly on the fixed segment's end at the origin.
    rotation = nodes.new("ShaderNodeCombineXYZ")
    rotation.label = "Fixed hinge rotation: -90 degrees around Y"
    rotation.location = (50, -350)
    rotation.inputs["Y"].default_value = -math.pi / 2.0

    moving_translation = nodes.new("ShaderNodeCombineXYZ")
    moving_translation.label = "Moving segment centre after rotation"
    moving_translation.location = (300, -250)
    links.new(half_length, moving_translation.inputs["Z"])

    moving_transform = nodes.new("GeometryNodeTransform")
    moving_transform.label = "Moving segment rotated around hinge"
    moving_transform.location = (550, -100)
    links.new(moving_cube.outputs["Mesh"], moving_transform.inputs["Geometry"])
    links.new(rotation.outputs["Vector"], moving_transform.inputs["Rotation"])
    links.new(moving_translation.outputs["Vector"], moving_transform.inputs["Translation"])

    join = nodes.new("GeometryNodeJoinGeometry")
    join.label = "Join two rigid sections"
    join.location = (700, 150)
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

    print("Metalliano GN Lab 007 ready.")
    print("Two rigid rectangular-profile segments meet at one fixed 90-degree hinge.")
    print("The moving segment rotates in the X-Z plane around the Y axis.")
    print("Test Segment Length, Profile Width and Profile Depth in the modifier.")


main()
