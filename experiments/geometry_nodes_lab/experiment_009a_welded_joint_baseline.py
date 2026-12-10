# Metalliano Geometry Nodes Lab — Experiment 009A
# Blender 3.6+. Run from Blender Text Editor.
# Stage A: verify two-member placement only. No Boolean cutters or trimming.
# The fixed member must remain on +X; only the second member rotates in X-Z.
# Standalone experiment: does not modify the production add-on.

import bpy
import math

OBJ = "METALLIANO_GN_TEST_WELDED_MITER_009A"
GROUP = "Metalliano | Welded Joint Baseline | GN Lab 009A"


def math_node(nodes, links, operation, label, location, input_a, value_b):
    node = nodes.new("ShaderNodeMath")
    node.operation = operation
    node.label = label
    node.location = location
    links.new(input_a, node.inputs[0])
    node.inputs[1].default_value = value_b
    return node.outputs[0]


def vector_node(nodes, links, label, location, x=None, y=None, z=None):
    node = nodes.new("ShaderNodeCombineXYZ")
    node.label = label
    node.location = location
    for socket, source in (("X", x), ("Y", y), ("Z", z)):
        if source is not None:
            links.new(source, node.inputs[socket])
    return node.outputs["Vector"]


def build_group():
    old = bpy.data.node_groups.get(GROUP)
    if old:
        bpy.data.node_groups.remove(old, do_unlink=True)

    group = bpy.data.node_groups.new(GROUP, "GeometryNodeTree")
    for name, default, minimum, maximum in (
        ("Segment Length (mm)", 700.0, 100.0, 1400.0),
        ("Profile Width (mm)", 80.0, 20.0, 200.0),
        ("Profile Depth (mm)", 60.0, 20.0, 200.0),
        ("Joint Angle (deg)", 90.0, 15.0, 165.0),
    ):
        socket = group.inputs.new("NodeSocketFloat", name)
        socket.default_value = default
        socket.min_value = minimum
        socket.max_value = maximum
    group.outputs.new("NodeSocketGeometry", "Geometry")

    nodes, links = group.nodes, group.links
    gi = nodes.new("NodeGroupInput")
    gi.location = (-1000, 100)
    go = nodes.new("NodeGroupOutput")
    go.location = (1100, 100)

    length = math_node(nodes, links, "MULTIPLY", "Length mm to metres",
                       (-750, 450), gi.outputs["Segment Length (mm)"], 0.001)
    depth = math_node(nodes, links, "MULTIPLY", "Depth mm to metres",
                      (-750, 250), gi.outputs["Profile Depth (mm)"], 0.001)
    width = math_node(nodes, links, "MULTIPLY", "Width mm to metres",
                      (-750, 50), gi.outputs["Profile Width (mm)"], 0.001)
    half_length = math_node(nodes, links, "MULTIPLY", "Half length",
                            (-500, 450), length, 0.5)

    angle = math_node(nodes, links, "MULTIPLY", "Degrees to radians",
                      (-750, -250), gi.outputs["Joint Angle (deg)"], math.pi / 180.0)
    negative_angle = math_node(nodes, links, "MULTIPLY", "Moving member Y rotation",
                               (-500, -250), angle, -1.0)
    cosine = math_node(nodes, links, "COSINE", "Pivot offset X factor",
                       (-500, -450), angle, 1.0)
    sine = math_node(nodes, links, "SINE", "Pivot offset Z factor",
                     (-500, -650), angle, 1.0)
    moving_x_node = nodes.new("ShaderNodeMath")
    moving_x_node.operation = "MULTIPLY"
    moving_x_node.label = "Moving centre X"
    moving_x_node.location = (-250, -400)
    links.new(half_length, moving_x_node.inputs[0])
    links.new(cosine, moving_x_node.inputs[1])
    moving_x = moving_x_node.outputs[0]
    moving_z_node = nodes.new("ShaderNodeMath")
    moving_z_node.operation = "MULTIPLY"
    moving_z_node.label = "Moving centre Z"
    moving_z_node.location = (-250, -600)
    links.new(half_length, moving_z_node.inputs[0])
    links.new(sine, moving_z_node.inputs[1])
    moving_z = moving_z_node.outputs[0]

    size = vector_node(nodes, links, "Profile dimensions (X=length, Y=depth, Z=width)",
                       (-250, 350), length, depth, width)

    fixed_cube = nodes.new("GeometryNodeMeshCube")
    fixed_cube.label = "FIXED — must never rotate or translate"
    fixed_cube.location = (0, 550)
    links.new(size, fixed_cube.inputs["Size"])

    fixed_translation = vector_node(nodes, links, "Fixed centre at half length",
                                     (0, 350), half_length)
    fixed_transform = nodes.new("GeometryNodeTransform")
    fixed_transform.label = "Fixed member — translation only"
    fixed_transform.location = (300, 500)
    links.new(fixed_cube.outputs["Mesh"], fixed_transform.inputs["Geometry"])
    links.new(fixed_translation, fixed_transform.inputs["Translation"])

    moving_cube = nodes.new("GeometryNodeMeshCube")
    moving_cube.label = "MOVING — source profile"
    moving_cube.location = (0, -250)
    links.new(size, moving_cube.inputs["Size"])

    moving_translation = vector_node(nodes, links, "Moving centre from common origin",
                                     (0, -450), moving_x, None, moving_z)
    moving_rotation = vector_node(nodes, links, "Rotation only around Y",
                                   (0, -650), None, negative_angle, None)
    moving_transform = nodes.new("GeometryNodeTransform")
    moving_transform.label = "Moving member — rotate then place at pivot"
    moving_transform.location = (300, -250)
    links.new(moving_cube.outputs["Mesh"], moving_transform.inputs["Geometry"])
    links.new(moving_rotation, moving_transform.inputs["Rotation"])
    links.new(moving_translation, moving_transform.inputs["Translation"])

    join = nodes.new("GeometryNodeJoinGeometry")
    join.label = "Two untrimmed profiles — placement test"
    join.location = (800, 150)
    links.new(fixed_transform.outputs["Geometry"], join.inputs["Geometry"])
    links.new(moving_transform.outputs["Geometry"], join.inputs["Geometry"])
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

    print("Metalliano GN Lab 009A ready.")
    print("No Boolean operations or oversized cutter meshes are present.")
    print("At 90 degrees, expected overall dimensions: 700 x 60 x 700 mm.")
    print("At 30 degrees, the fixed member must retain the same world-space bounds.")
    print("The moving member shares the origin and rotates around world Y.")


main()
