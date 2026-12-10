# Metalliano Geometry Nodes Lab — Experiment 009
# Blender 3.6+. Run from Blender Text Editor.
# Two equal rectangular solid profile members with a parametric mitered corner joint.
# Standalone experiment: does not modify the production add-on.

import bpy
import math

OBJ = "METALLIANO_GN_TEST_WELDED_MITER_009"
GROUP = "Metalliano | Welded Miter Joint | GN Lab 009"


def math_node(nodes, links, operation, label, location, a, b=None, value_b=None):
    node = nodes.new("ShaderNodeMath")
    node.operation = operation
    node.label = label
    node.location = location
    links.new(a, node.inputs[0])
    if b is not None:
        links.new(b, node.inputs[1])
    elif value_b is not None:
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


def transform_geometry(nodes, links, geometry, translation, rotation, label, location):
    node = nodes.new("GeometryNodeTransform")
    node.label = label
    node.location = location
    links.new(geometry, node.inputs["Geometry"])
    if translation is not None:
        links.new(translation, node.inputs["Translation"])
    if rotation is not None:
        links.new(rotation, node.inputs["Rotation"])
    return node.outputs["Geometry"]


def boolean_intersection(nodes, links, profile, cutter, label, location):
    node = nodes.new("GeometryNodeMeshBoolean")
    node.operation = "INTERSECT"
    node.label = label
    node.location = location
    links.new(profile, node.inputs["Mesh 1"])
    links.new(cutter, node.inputs["Mesh 2"])
    return node.outputs["Mesh"]


def build_group():
    old = bpy.data.node_groups.get(GROUP)
    if old:
        bpy.data.node_groups.remove(old, do_unlink=True)

    group = bpy.data.node_groups.new(GROUP, "GeometryNodeTree")
    for name, default, minimum, maximum in (
        ("Segment Length (mm)", 700.0, 200.0, 1400.0),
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
    gi.location = (-1500, 100)
    go = nodes.new("NodeGroupOutput")
    go.location = (1900, 100)

    def metres(socket, y):
        return math_node(nodes, links, "MULTIPLY", "mm to metres",
                         (-1250, y), socket, value_b=0.001)

    length = metres(gi.outputs["Segment Length (mm)"], 500)
    width = metres(gi.outputs["Profile Width (mm)"], 300)
    depth = metres(gi.outputs["Profile Depth (mm)"], 100)
    half_length = math_node(nodes, links, "MULTIPLY", "Half member length",
                            (-1000, 500), length, value_b=0.5)
    four_length = math_node(nodes, links, "MULTIPLY", "Boolean cutter span",
                            (-1000, -900), length, value_b=4.0)

    angle = math_node(nodes, links, "MULTIPLY", "Angle in radians",
                      (-1250, -250), gi.outputs["Joint Angle (deg)"],
                      value_b=math.pi / 180.0)
    neg_angle = math_node(nodes, links, "MULTIPLY", "Moving member rotation",
                          (-1000, -250), angle, value_b=-1.0)
    cosine = math_node(nodes, links, "COSINE", "Moving centre X",
                       (-1000, -450), angle)
    sine = math_node(nodes, links, "SINE", "Moving centre Z",
                     (-1000, -650), angle)
    moving_x = math_node(nodes, links, "MULTIPLY", "Moving centre X offset",
                         (-750, -400), half_length, cosine)
    moving_z = math_node(nodes, links, "MULTIPLY", "Moving centre Z offset",
                         (-750, -600), half_length, sine)

    # The common miter plane is the internal angle bisector.
    # Its normal is u_fixed - u_moving. The fixed member is clipped
    # to the +normal half-space; the moving member to the -normal half-space.
    half_angle = math_node(nodes, links, "MULTIPLY", "Half joint angle",
                           (-1000, -1100), angle, value_b=0.5)
    phi_degrees = math_node(nodes, links, "MULTIPLY", "Miter plane orientation",
                            (-750, -1100), gi.outputs["Joint Angle (deg)"],
                            value_b=-0.5)
    phi_degrees = math_node(nodes, links, "ADD", "Fixed cutter Y rotation",
                            (-500, -1100), phi_degrees, value_b=90.0)
    phi = math_node(nodes, links, "MULTIPLY", "Fixed cutter radians",
                    (-250, -1100), phi_degrees, value_b=math.pi / 180.0)
    phi_opposite = math_node(nodes, links, "ADD", "Opposite half-space orientation",
                             (0, -1100), phi, value_b=math.pi)

    size = vector_node(nodes, links, "Rectangular profile dimensions",
                       (-750, 400), length, depth, width)
    cutter_size = vector_node(nodes, links, "Half-space cutter dimensions",
                              (-750, -850), four_length, four_length, four_length)
    cutter_half_depth = math_node(nodes, links, "MULTIPLY", "Half cutter depth",
                                  (-500, -850), four_length, value_b=0.5)
    # Use a long cube whose local X axis is the plane normal.
    cutter_size_fixed = vector_node(nodes, links, "Fixed half-space dimensions",
                                    (-250, -750), four_length,
                                    four_length, four_length)
    cutter_size_moving = vector_node(nodes, links, "Moving half-space dimensions",
                                     (-250, -950), four_length,
                                     four_length, four_length)

    fixed_cube = nodes.new("GeometryNodeMeshCube")
    fixed_cube.label = "Fixed rectangular profile"
    fixed_cube.location = (-500, 500)
    links.new(size, fixed_cube.inputs["Size"])

    moving_cube = nodes.new("GeometryNodeMeshCube")
    moving_cube.label = "Moving rectangular profile"
    moving_cube.location = (-500, 150)
    links.new(size, moving_cube.inputs["Size"])

    fixed_translation = vector_node(nodes, links, "Fixed member centre",
                                    (-250, 400), half_length)
    moving_translation = vector_node(nodes, links, "Moving member centre",
                                      (-250, 150), moving_x, None, moving_z)
    moving_rotation = vector_node(nodes, links, "Moving member rotation",
                                  (0, 150), None, neg_angle, None)

    fixed_profile = transform_geometry(
        nodes, links, fixed_cube.outputs["Mesh"], fixed_translation,
        None, "Place fixed member", (0, 500)
    )
    moving_profile = transform_geometry(
        nodes, links, moving_cube.outputs["Mesh"], moving_translation,
        moving_rotation, "Place angled member", (250, 150)
    )

    fixed_cutter_cube = nodes.new("GeometryNodeMeshCube")
    fixed_cutter_cube.label = "Positive miter half-space"
    fixed_cutter_cube.location = (-250, -300)
    links.new(cutter_size_fixed, fixed_cutter_cube.inputs["Size"])
    moving_cutter_cube = nodes.new("GeometryNodeMeshCube")
    moving_cutter_cube.label = "Negative miter half-space"
    moving_cutter_cube.location = (-250, -600)
    links.new(cutter_size_moving, moving_cutter_cube.inputs["Size"])

    # GeometryNodeTransform applies Translation in world space.
    # Offset each cutter along its rotated local X axis so the miter plane
    # remains exactly through the shared geometric origin at every angle.
    normal_x = math_node(nodes, links, "COSINE", "Miter normal X",
                         (0, -1250), phi)
    normal_z_sin = math_node(nodes, links, "SINE", "Miter normal Z sine",
                             (0, -1450), phi)
    normal_z = math_node(nodes, links, "MULTIPLY", "Miter normal Z",
                         (250, -1450), normal_z_sin, value_b=-1.0)
    fixed_offset_x = math_node(nodes, links, "MULTIPLY", "Fixed cutter centre X",
                               (250, -1250), cutter_half_depth, normal_x)
    fixed_offset_z = math_node(nodes, links, "MULTIPLY", "Fixed cutter centre Z",
                               (500, -1450), cutter_half_depth, normal_z)
    moving_offset_x = math_node(nodes, links, "MULTIPLY", "Moving cutter centre X",
                                (500, -1250), fixed_offset_x, value_b=-1.0)
    moving_offset_z = math_node(nodes, links, "MULTIPLY", "Moving cutter centre Z",
                                (750, -1450), fixed_offset_z, value_b=-1.0)
    fixed_cutter_translation = vector_node(
        nodes, links, "Fixed cutter centre", (750, -1250),
        fixed_offset_x, None, fixed_offset_z
    )
    moving_cutter_translation = vector_node(
        nodes, links, "Moving cutter centre", (1000, -1250),
        moving_offset_x, None, moving_offset_z
    )
    fixed_cutter_rotation = vector_node(
        nodes, links, "Fixed cutter orientation", (250, -300), None, phi, None
    )
    moving_cutter_rotation = vector_node(
        nodes, links, "Moving cutter orientation", (250, -600),
        None, phi_opposite, None
    )

    fixed_cutter = transform_geometry(
        nodes, links, fixed_cutter_cube.outputs["Mesh"],
        fixed_cutter_translation, fixed_cutter_rotation,
        "Fixed member half-space", (500, -300)
    )
    moving_cutter = transform_geometry(
        nodes, links, moving_cutter_cube.outputs["Mesh"],
        moving_cutter_translation, moving_cutter_rotation,
        "Moving member half-space", (500, -600)
    )

    fixed_cut = boolean_intersection(
        nodes, links, fixed_profile, fixed_cutter,
        "Miter cut — fixed member", (800, 450)
    )
    moving_cut = boolean_intersection(
        nodes, links, moving_profile, moving_cutter,
        "Miter cut — angled member", (800, 100)
    )

    join = nodes.new("GeometryNodeJoinGeometry")
    join.label = "Two mating welded members"
    join.location = (1500, 250)
    links.new(fixed_cut, join.inputs["Geometry"])
    links.new(moving_cut, join.inputs["Geometry"])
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

    print("Metalliano GN Lab 009 ready.")
    print("Adjust Joint Angle (deg) from 15 to 165 in the modifier.")
    print("The two equal rectangular members are trimmed by a shared miter plane.")
    print("This is a solid-envelope geometry test; hollow walls and weld details are deferred.")


main()
