# Metalliano Geometry Nodes Lab — Experiment 009D
# Blender 3.6+. Run from Blender Text Editor.
# Stage D: optional hollow four-wall profiles, extended inward and Boolean-trimmed.
# Standalone experiment: does not modify the production add-on.

import bpy
import math

OBJ = "METALLIANO_GN_TEST_WELDED_MITER_009D"
GROUP = "Metalliano | Welded Miter Joint | GN Lab 010 Base"


def math_node(nodes, links, operation, label, location, input_a, value_b):
    node = nodes.new("ShaderNodeMath")
    node.operation = operation
    node.label = label
    node.location = location
    links.new(input_a, node.inputs[0])
    if isinstance(value_b, (int, float)):
        node.inputs[1].default_value = float(value_b)
    else:
        links.new(value_b, node.inputs[1])
    return node.outputs[0]


def vector_node(nodes, links, label, location, x=None, y=None, z=None):
    node = nodes.new("ShaderNodeCombineXYZ")
    node.label = label
    node.location = location
    for socket, source in (("X", x), ("Y", y), ("Z", z)):
        if source is not None:
            links.new(source, node.inputs[socket])
    return node.outputs["Vector"]


def transformed_cube(nodes, links, label, location, size, rotation, translation):
    cube = nodes.new("GeometryNodeMeshCube")
    cube.label = label + " — cutter source"
    cube.location = location
    links.new(size, cube.inputs["Size"])
    transform = nodes.new("GeometryNodeTransform")
    transform.label = label + " — orient and place"
    transform.location = (location[0] + 220, location[1])
    links.new(cube.outputs["Mesh"], transform.inputs["Geometry"])
    links.new(rotation, transform.inputs["Rotation"])
    links.new(translation, transform.inputs["Translation"])
    return transform.outputs["Geometry"]


def boolean_difference(nodes, links, label, location, source, cutter):
    node = nodes.new("GeometryNodeMeshBoolean")
    node.label = label
    node.location = location
    node.operation = "DIFFERENCE"
    try:
        node.solver = "EXACT"
    except Exception:
        pass
    links.new(source, node.inputs["Mesh 1"])
    links.new(cutter, node.inputs["Mesh 2"])
    return node.outputs["Mesh"]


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
        ("Wall Thickness (mm)", 4.0, 1.0, 8.0),
    ):
        socket = group.inputs.new("NodeSocketFloat", name)
        socket.default_value = default
        socket.min_value = minimum
        socket.max_value = maximum
    hollow_socket = group.inputs.new("NodeSocketBool", "Полая модель")
    hollow_socket.default_value = False
    group.outputs.new("NodeSocketGeometry", "Geometry")

    nodes, links = group.nodes, group.links
    gi = nodes.new("NodeGroupInput")
    gi.location = (-1500, 100)
    go = nodes.new("NodeGroupOutput")
    go.location = (1800, 100)

    length = math_node(nodes, links, "MULTIPLY", "Length mm to metres",
                       (-1250, 650), gi.outputs["Segment Length (mm)"], 0.001)
    depth = math_node(nodes, links, "MULTIPLY", "Depth mm to metres",
                      (-1250, 450), gi.outputs["Profile Depth (mm)"], 0.001)
    width = math_node(nodes, links, "MULTIPLY", "Width mm to metres",
                      (-1250, 250), gi.outputs["Profile Width (mm)"], 0.001)
    wall = math_node(nodes, links, "MULTIPLY", "Wall thickness mm to metres",
                     (-1250, 50), gi.outputs["Wall Thickness (mm)"], 0.001)
    half_length = math_node(nodes, links, "MULTIPLY", "Half finished length",
                            (-1000, 650), length, 0.5)

    angle = math_node(nodes, links, "MULTIPLY", "Degrees to radians",
                      (-1250, -100), gi.outputs["Joint Angle (deg)"], math.pi / 180.0)

    # Extend stock backward along each member axis. The miter plane's
    # cross-section reach is (profile_width / 2) / tan(angle / 2).
    # Add 2 mm so the Boolean cutter crosses the complete source envelope.
    half_angle_rad = math_node(nodes, links, "MULTIPLY", "Half angle radians",
                               (-1000, -850), angle, 0.5)
    tan_half_angle = math_node(nodes, links, "TANGENT", "Tan half angle",
                               (-750, -850), half_angle_rad, 1.0)
    half_profile_width = math_node(nodes, links, "MULTIPLY", "Half profile width",
                                   (-1000, -1050), width, 0.5)
    extension_base = math_node(nodes, links, "DIVIDE", "Required inward extension",
                                (-500, -850), half_profile_width, tan_half_angle)
    extension = math_node(nodes, links, "ADD", "Extension plus Boolean margin",
                          (-250, -850), extension_base, 0.002)
    extended_length = math_node(nodes, links, "ADD", "Extended stock length",
                                (0, -850), length, extension)
    center_distance = math_node(nodes, links, "SUBTRACT", "Finished centre minus half extension",
                                (250, -850), length, extension)
    center_distance = math_node(nodes, links, "MULTIPLY", "Extended stock centre distance",
                                 (500, -850), center_distance, 0.5)
    negative_angle = math_node(nodes, links, "MULTIPLY", "Moving member Y rotation",
                               (-1000, -100), angle, -1.0)
    cosine = math_node(nodes, links, "COSINE", "Moving centre X factor",
                       (-1000, -300), angle, 1.0)
    sine = math_node(nodes, links, "SINE", "Moving centre Z factor",
                     (-1000, -500), angle, 1.0)
    moving_x = math_node(nodes, links, "MULTIPLY", "Moving centre X",
                         (-750, -300), center_distance, cosine)
    moving_z = math_node(nodes, links, "MULTIPLY", "Moving centre Z",
                         (-750, -500), center_distance, sine)

    profile_size = vector_node(nodes, links, "Extended stock dimensions (X=length, Y=depth, Z=width)",
                               (-500, 500), extended_length, depth, width)

    # Hollow section: one continuous shell created by subtracting an
    # oversized inner prism from the outer prism. Both ends remain open.
    # This avoids four separate wall meshes with coincident boundary faces.
    def make_hollow(label, x, y):
        two_t = math_node(nodes, links, "MULTIPLY", label + " 2t",
                          (x, y-700), wall, 2.0)
        inner_width = math_node(nodes, links, "SUBTRACT", label + " inner width",
                                (x+220, y-700), width, two_t)
        inner_depth = math_node(nodes, links, "SUBTRACT", label + " inner depth",
                                (x+220, y-900), depth, two_t)
        inner_length = math_node(nodes, links, "ADD", label + " open-end cutter length",
                                 (x+220, y-1100), extended_length, 0.004)

        outer_size = vector_node(nodes, links, label + " outer dimensions",
                                 (x+440, y+100), extended_length, depth, width)
        inner_size = vector_node(nodes, links, label + " inner dimensions",
                                 (x+440, y-300), inner_length, inner_depth, inner_width)

        outer_cube = nodes.new("GeometryNodeMeshCube")
        outer_cube.label = label + " outer solid"
        outer_cube.location = (x+660, y+100)
        links.new(outer_size, outer_cube.inputs["Size"])

        inner_cube = nodes.new("GeometryNodeMeshCube")
        inner_cube.label = label + " inner void — open ends"
        inner_cube.location = (x+660, y-300)
        links.new(inner_size, inner_cube.inputs["Size"])

        hollow = nodes.new("GeometryNodeMeshBoolean")
        hollow.label = label + " continuous hollow shell"
        hollow.location = (x+950, y-100)
        hollow.operation = "DIFFERENCE"
        try:
            hollow.solver = "EXACT"
        except Exception:
            pass
        links.new(outer_cube.outputs["Mesh"], hollow.inputs["Mesh 1"])
        links.new(inner_cube.outputs["Mesh"], hollow.inputs["Mesh 2"])
        return hollow.outputs["Mesh"]

    def choose_profile(label, solid, hollow_geo, x, y):
        sw = nodes.new("GeometryNodeSwitch")
        sw.input_type = "GEOMETRY"
        sw.label = label + " solid / hollow"
        sw.location = (x,y)
        def active(sockets, name):
            found = [q for q in sockets if q.name == name and q.enabled]
            if len(found) != 1: raise RuntimeError("Missing enabled switch socket: " + name)
            return found[0]
        a,b,c,o = active(sw.inputs,"Switch"),active(sw.inputs,"False"),active(sw.inputs,"True"),active(sw.outputs,"Output")
        links.new(gi.outputs["Полая модель"],a)
        links.new(solid,b)
        links.new(hollow_geo,c)
        return o

    fixed_cube = nodes.new("GeometryNodeMeshCube")
    fixed_cube.label = "FIXED — source profile"
    fixed_cube.location = (-450, 650)
    links.new(profile_size, fixed_cube.inputs["Size"])
    fixed_translation = vector_node(nodes, links, "Fixed stock centre; far end unchanged",
                                     (-450, 450), center_distance)
    fixed_transform = nodes.new("GeometryNodeTransform")
    fixed_transform.label = "Fixed member — translation only"
    fixed_transform.location = (-200, 650)
    fixed_hollow = make_hollow("FIXED hollow stock", -300, 1800)
    fixed_source = choose_profile("FIXED", fixed_cube.outputs["Mesh"], fixed_hollow, -100, 900)
    links.new(fixed_source, fixed_transform.inputs["Geometry"])
    links.new(fixed_translation, fixed_transform.inputs["Translation"])

    moving_cube = nodes.new("GeometryNodeMeshCube")
    moving_cube.label = "MOVING — source profile"
    moving_cube.location = (-450, -100)
    links.new(profile_size, moving_cube.inputs["Size"])
    moving_translation = vector_node(nodes, links, "Moving centre from common origin",
                                     (-450, -300), moving_x, None, moving_z)
    moving_rotation = vector_node(nodes, links, "Rotation only around Y",
                                   (-450, -500), None, negative_angle, None)
    moving_transform = nodes.new("GeometryNodeTransform")
    moving_transform.label = "Moving member — rotate then place at pivot"
    moving_transform.location = (-200, -100)
    moving_hollow = make_hollow("MOVING hollow stock", -300, -2200)
    moving_source = choose_profile("MOVING", moving_cube.outputs["Mesh"], moving_hollow, -100, -100)
    links.new(moving_source, moving_transform.inputs["Geometry"])
    links.new(moving_rotation, moving_transform.inputs["Rotation"])
    links.new(moving_translation, moving_transform.inputs["Translation"])

    # The miter plane normal in X-Z is proportional to:
    # n = (1 - cos(angle), 0, -sin(angle)).
    # Its unit direction is (cos(phi), 0, -sin(phi)), phi = 90° - angle/2.
    half_angle = math_node(nodes, links, "MULTIPLY", "Half joint angle",
                           (-1000, -750), gi.outputs["Joint Angle (deg)"], 0.5)
    phi_deg_node = nodes.new("ShaderNodeMath")
    phi_deg_node.operation = "SUBTRACT"
    phi_deg_node.label = "Miter normal angle (90° - angle/2)"
    phi_deg_node.location = (-750, -750)
    phi_deg_node.inputs[0].default_value = 90.0
    links.new(half_angle, phi_deg_node.inputs[1])
    phi_deg = phi_deg_node.outputs[0]
    phi_rad = math_node(nodes, links, "MULTIPLY", "Miter normal radians",
                        (-500, -750), phi_deg, math.pi / 180.0)
    nx = math_node(nodes, links, "COSINE", "Miter normal X",
                   (-250, -750), phi_rad, 1.0)
    nz_sine = math_node(nodes, links, "SINE", "Miter normal Z magnitude",
                        (-250, -950), phi_rad, 1.0)
    nz = math_node(nodes, links, "MULTIPLY", "Miter normal Z",
                   (0, -950), nz_sine, -1.0)

    cutter_depth = math_node(nodes, links, "MULTIPLY", "Cutter depth",
                             (-1000, -1100), extended_length, 2.0)
    cutter_span = math_node(nodes, links, "MULTIPLY", "Cutter span",
                            (-1000, -1300), extended_length, 4.0)
    cutter_size = vector_node(nodes, links, "Half-space prism dimensions",
                              (-500, -1150), cutter_depth, cutter_span, cutter_span)
    half_cutter_depth = math_node(nodes, links, "MULTIPLY", "Half cutter depth",
                                  (-750, -1500), cutter_depth, 0.5)
    offset_x = math_node(nodes, links, "MULTIPLY", "Cutter offset X",
                         (-250, -1250), half_cutter_depth, nx)
    offset_z = math_node(nodes, links, "MULTIPLY", "Cutter offset Z",
                         (-250, -1450), half_cutter_depth, nz)
    fixed_offset_x = math_node(nodes, links, "MULTIPLY", "Fixed cutter X offset",
                               (0, -1200), offset_x, -1.0)
    fixed_offset_z = math_node(nodes, links, "MULTIPLY", "Fixed cutter Z offset",
                               (0, -1400), offset_z, -1.0)

    cutter_rotation = vector_node(nodes, links, "Cutter orientation around Y",
                                  (250, -1050), None, phi_rad, None)
    fixed_cutter_translation = vector_node(nodes, links, "Fixed cutter: negative normal half-space",
                                            (250, -1250), fixed_offset_x, None, fixed_offset_z)
    moving_cutter_translation = vector_node(nodes, links, "Moving cutter: positive normal half-space",
                                             (250, -1450), offset_x, None, offset_z)

    fixed_cutter = transformed_cube(nodes, links, "FIXED half-space cutter",
                                    (500, -900), cutter_size,
                                    cutter_rotation, fixed_cutter_translation)
    moving_cutter = transformed_cube(nodes, links, "MOVING half-space cutter",
                                     (500, -1350), cutter_size,
                                     cutter_rotation, moving_cutter_translation)

    fixed_trimmed = boolean_difference(nodes, links, "Trim fixed profile",
                                       (1050, 550), fixed_transform.outputs["Geometry"],
                                       fixed_cutter)
    moving_trimmed = boolean_difference(nodes, links, "Trim moving profile",
                                        (1050, -100), moving_transform.outputs["Geometry"],
                                        moving_cutter)

    join = nodes.new("GeometryNodeJoinGeometry")
    join.label = "Only trimmed profiles — no cutters in output"
    join.location = (1500, 200)
    links.new(fixed_trimmed, join.inputs["Geometry"])
    links.new(moving_trimmed, join.inputs["Geometry"])
    links.new(join.outputs["Geometry"], go.inputs["Geometry"])
    return group



# ---------------------------------------------------------------------------
# Experiment 010 — four independent quadrants
# The proven 009D quarter geometry is instantiated four times. Each instance
# is first placed in its quadrant around the common Y axis, then receives
# independent X/Z tilt controls.
# ---------------------------------------------------------------------------

OBJ_010 = "METALLIANO_GN_TEST_QUADRANT_ROTATION_010"
GROUP_010 = "Metalliano | Independent Quadrant Rotation | GN Lab 010"


def build_group_010(base_group):
    old = bpy.data.node_groups.get(GROUP_010)
    if old:
        bpy.data.node_groups.remove(old, do_unlink=True)

    group = bpy.data.node_groups.new(GROUP_010, "GeometryNodeTree")
    common = (
        ("Segment Length (mm)", 700.0, 100.0, 1400.0),
        ("Profile Width (mm)", 80.0, 20.0, 200.0),
        ("Profile Depth (mm)", 60.0, 20.0, 200.0),
        ("Joint Angle (deg)", 90.0, 15.0, 165.0),
        ("Wall Thickness (mm)", 4.0, 1.0, 8.0),
    )
    for name, default, minimum, maximum in common:
        s = group.inputs.new("NodeSocketFloat", name)
        s.default_value, s.min_value, s.max_value = default, minimum, maximum
    hollow = group.inputs.new("NodeSocketBool", "Полая модель")
    hollow.default_value = False

    quadrant_names = (
        ("Q1 +X / +Z", 0.0),
        ("Q2 +X / -Z", 90.0),
        ("Q3 -X / -Z", 180.0),
        ("Q4 -X / +Z", 270.0),
    )
    for label, _ in quadrant_names:
        for axis in ("X", "Z"):
            s = group.inputs.new("NodeSocketFloat", label + " — наклон " + axis + " (deg)")
            s.default_value = 0.0
            s.min_value = -90.0
            s.max_value = 90.0
    group.outputs.new("NodeSocketGeometry", "Geometry")

    nodes, links = group.nodes, group.links
    gi = nodes.new("NodeGroupInput")
    gi.location = (-1200, 0)
    go = nodes.new("NodeGroupOutput")
    go.location = (1900, 0)
    join = nodes.new("GeometryNodeJoinGeometry")
    join.label = "Four independently controlled quadrants"
    join.location = (1650, 0)

    common_names = [x[0] for x in common] + ["Полая модель"]

    for index, (label, quadrant_degrees) in enumerate(quadrant_names):
        y = 1050 - index * 700

        # A separate 009D group instance preserves the validated hollow
        # profile and miter construction without changing its node logic.
        instance = nodes.new("GeometryNodeGroup")
        instance.node_tree = base_group
        instance.label = label + " — proven 009D quarter"
        instance.location = (-850, y)
        for name in common_names:
            source_socket = gi.outputs.get(name)
            target_socket = instance.inputs.get(name)
            if source_socket is None or target_socket is None:
                raise RuntimeError("009D interface socket missing: " + name)
            links.new(source_socket, target_socket)

        quadrant = nodes.new("GeometryNodeTransform")
        quadrant.label = label + " — quadrant placement around Y"
        quadrant.location = (-500, y)
        links.new(instance.outputs["Geometry"], quadrant.inputs["Geometry"])
        quadrant.inputs["Rotation"].default_value = (
            0.0, math.radians(quadrant_degrees), 0.0
        )

        x_input_name = label + " — наклон X (deg)"
        z_input_name = label + " — наклон Z (deg)"
        x_rad = nodes.new("ShaderNodeMath")
        x_rad.operation = "MULTIPLY"
        x_rad.label = label + " — X degrees to radians"
        x_rad.location = (-250, y - 100)
        links.new(gi.outputs[x_input_name], x_rad.inputs[0])
        x_rad.inputs[1].default_value = math.pi / 180.0

        z_rad = nodes.new("ShaderNodeMath")
        z_rad.operation = "MULTIPLY"
        z_rad.label = label + " — Z degrees to radians"
        z_rad.location = (-250, y - 300)
        links.new(gi.outputs[z_input_name], z_rad.inputs[0])
        z_rad.inputs[1].default_value = math.pi / 180.0

        euler = nodes.new("ShaderNodeCombineXYZ")
        euler.label = label + " — independent X/Z tilt"
        euler.location = (0, y - 100)
        links.new(x_rad.outputs[0], euler.inputs["X"])
        links.new(z_rad.outputs[0], euler.inputs["Z"])

        tilt = nodes.new("GeometryNodeTransform")
        tilt.label = label + " — tilt around common origin"
        tilt.location = (300, y)
        links.new(quadrant.outputs["Geometry"], tilt.inputs["Geometry"])
        links.new(euler.outputs["Vector"], tilt.inputs["Rotation"])
        links.new(tilt.outputs["Geometry"], join.inputs["Geometry"])

    links.new(join.outputs["Geometry"], go.inputs["Geometry"])
    return group


def main():
    old = bpy.data.objects.get(OBJ_010)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)

    # Rebuild the validated 009D node group as the reusable quarter source.
    base_group = build_group()
    node_group = build_group_010(base_group)

    mesh = bpy.data.meshes.new(OBJ_010 + "_Mesh")
    obj = bpy.data.objects.new(OBJ_010, mesh)
    bpy.context.collection.objects.link(obj)
    modifier = obj.modifiers.new("Metalliano Quadrant Rotation 010", "NODES")
    modifier.node_group = node_group

    for selected in list(bpy.context.selected_objects):
        selected.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    print("Metalliano GN Lab 010 ready.")
    print("Four independent 009D quarter instances created.")
    print("Each quadrant has independent X and Z tilt controls.")
    print("Quadrant placement is around the shared Y axis.")
    print("All tilt rotations are applied around the common origin.")
    print("Start with all eight tilt values at 0 degrees.")
    print("Then change one control at a time and inspect the other quadrants.")


main()
