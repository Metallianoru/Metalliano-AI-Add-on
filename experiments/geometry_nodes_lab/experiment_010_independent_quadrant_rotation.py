# Metalliano Geometry Nodes Lab — Experiment 010G
# Stage F: dynamically extend horizontal cross-members as their Z tilt increases.
# Blender 3.6+. Run from Blender Text Editor.
# Stage F: individually calculated lower cross-member reach to a shared intersection.
# Standalone experiment: does not modify the production add-on.

import bpy
import math

OBJ = "METALLIANO_GN_TEST_WELDED_MITER_009D"
GROUP = "Metalliano | Welded Miter Joint | GN Lab 010G Base"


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
        ("Sidewall Width (mm)", 1200.0, 200.0, 3000.0),
        ("Sidewall Height (mm)", 800.0, 200.0, 2400.0),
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
    extra_socket = group.inputs.new("NodeSocketFloat", "Crossmember extra extension (mm)")
    extra_socket.default_value = 0.0
    extra_socket.min_value = 0.0
    extra_socket.max_value = 3000.0
    group.outputs.new("NodeSocketGeometry", "Geometry")
    group.outputs.new("NodeSocketGeometry", "Fixed member")
    group.outputs.new("NodeSocketGeometry", "Moving member")

    nodes, links = group.nodes, group.links
    gi = nodes.new("NodeGroupInput")
    gi.location = (-1500, 100)
    go = nodes.new("NodeGroupOutput")
    go.location = (1800, 100)

    side_width = math_node(nodes, links, "MULTIPLY", "Sidewall width mm to metres",
                           (-1250, 650), gi.outputs["Sidewall Width (mm)"], 0.001)
    side_height = math_node(nodes, links, "MULTIPLY", "Sidewall height mm to metres",
                            (-1250, 500), gi.outputs["Sidewall Height (mm)"], 0.001)
    fixed_length = math_node(nodes, links, "MULTIPLY", "Half horizontal side length",
                             (-1000, 650), side_width, 0.5)
    moving_length = math_node(nodes, links, "MULTIPLY", "Half vertical side length",
                              (-1000, 500), side_height, 0.5)
    depth = math_node(nodes, links, "MULTIPLY", "Depth mm to metres",
                      (-1250, 450), gi.outputs["Profile Depth (mm)"], 0.001)
    width = math_node(nodes, links, "MULTIPLY", "Width mm to metres",
                      (-1250, 250), gi.outputs["Profile Width (mm)"], 0.001)
    wall = math_node(nodes, links, "MULTIPLY", "Wall thickness mm to metres",
                     (-1250, 50), gi.outputs["Wall Thickness (mm)"], 0.001)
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
    fixed_extra_m = math_node(nodes, links, "MULTIPLY", "Dynamic crossmember reach mm to metres",
                              (-250, -1050), gi.outputs["Crossmember extra extension (mm)"], 0.001)
    # Dynamic compensation changes the joint-facing endpoint, not the
    # outer stock allowance. Keep the outside end fixed while moving the
    # inside end toward or away from the calculated meeting point.
    effective_fixed_reach = math_node(nodes, links, "ADD", "Horizontal reach plus dynamic compensation",
                                      (0, -1050), fixed_length, fixed_extra_m)
    fixed_extension = extension
    extended_fixed_length = math_node(nodes, links, "ADD", "Horizontal stock length",
                                      (0, -850), effective_fixed_reach, fixed_extension)
    extended_moving_length = math_node(nodes, links, "ADD", "Extended vertical stock length",
                                       (0, -1050), moving_length, extension)
    fixed_center_distance = math_node(nodes, links, "SUBTRACT", "Horizontal centre from effective reach",
                                      (250, -850), effective_fixed_reach, fixed_extension)
    fixed_center_distance = math_node(nodes, links, "MULTIPLY", "Horizontal stock centre distance",
                                      (500, -850), fixed_center_distance, 0.5)
    moving_center_distance = math_node(nodes, links, "SUBTRACT", "Vertical centre minus extension",
                                       (250, -1050), moving_length, extension)
    moving_center_distance = math_node(nodes, links, "MULTIPLY", "Vertical stock centre distance",
                                       (500, -1050), moving_center_distance, 0.5)
    negative_angle = math_node(nodes, links, "MULTIPLY", "Moving member Y rotation",
                               (-1000, -100), angle, -1.0)
    cosine = math_node(nodes, links, "COSINE", "Moving centre X factor",
                       (-1000, -300), angle, 1.0)
    sine = math_node(nodes, links, "SINE", "Moving centre Z factor",
                     (-1000, -500), angle, 1.0)
    moving_x = math_node(nodes, links, "MULTIPLY", "Moving centre X",
                         (-750, -300), moving_center_distance, cosine)
    moving_z = math_node(nodes, links, "MULTIPLY", "Moving centre Z",
                         (-750, -500), moving_center_distance, sine)

    fixed_profile_size = vector_node(nodes, links, "Horizontal stock dimensions",
                                     (-500, 500), extended_fixed_length, depth, width)
    moving_profile_size = vector_node(nodes, links, "Vertical stock dimensions",
                                      (-500, 250), extended_moving_length, depth, width)

    # Hollow section: one continuous shell created by subtracting an
    # oversized inner prism from the outer prism. Both ends remain open.
    # This avoids four separate wall meshes with coincident boundary faces.
    def make_hollow(label, member_length, x, y):
        two_t = math_node(nodes, links, "MULTIPLY", label + " 2t",
                          (x, y-700), wall, 2.0)
        inner_width = math_node(nodes, links, "SUBTRACT", label + " inner width",
                                (x+220, y-700), width, two_t)
        inner_depth = math_node(nodes, links, "SUBTRACT", label + " inner depth",
                                (x+220, y-900), depth, two_t)
        inner_length = math_node(nodes, links, "ADD", label + " open-end cutter length",
                                 (x+220, y-1100), member_length, 0.004)

        outer_size = vector_node(nodes, links, label + " outer dimensions",
                                 (x+440, y+100), member_length, depth, width)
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
    links.new(fixed_profile_size, fixed_cube.inputs["Size"])
    fixed_translation = vector_node(nodes, links, "Fixed stock centre; far end unchanged",
                                     (-450, 450), fixed_center_distance)
    fixed_transform = nodes.new("GeometryNodeTransform")
    fixed_transform.label = "Fixed member — translation only"
    fixed_transform.location = (-200, 650)
    fixed_hollow = make_hollow("FIXED hollow stock", extended_fixed_length, -300, 1800)
    fixed_source = choose_profile("FIXED", fixed_cube.outputs["Mesh"], fixed_hollow, -100, 900)
    links.new(fixed_source, fixed_transform.inputs["Geometry"])
    links.new(fixed_translation, fixed_transform.inputs["Translation"])

    moving_cube = nodes.new("GeometryNodeMeshCube")
    moving_cube.label = "MOVING — source profile"
    moving_cube.location = (-450, -100)
    links.new(moving_profile_size, moving_cube.inputs["Size"])
    moving_translation = vector_node(nodes, links, "Moving centre from common origin",
                                     (-450, -300), moving_x, None, moving_z)
    moving_rotation = vector_node(nodes, links, "Rotation only around Y",
                                   (-450, -500), None, negative_angle, None)
    moving_transform = nodes.new("GeometryNodeTransform")
    moving_transform.label = "Moving member — rotate then place at pivot"
    moving_transform.location = (-200, -100)
    moving_hollow = make_hollow("MOVING hollow stock", extended_moving_length, -300, -2200)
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

    cutter_basis = math_node(nodes, links, "ADD", "Combined cutter span basis",
                             (-1000, -1100), extended_fixed_length, extended_moving_length)
    cutter_depth = math_node(nodes, links, "MULTIPLY", "Cutter depth",
                             (-750, -1100), cutter_basis, 2.0)
    cutter_span = math_node(nodes, links, "MULTIPLY", "Cutter span",
                            (-750, -1300), cutter_basis, 4.0)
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
    links.new(fixed_trimmed, go.inputs["Fixed member"])
    links.new(moving_trimmed, go.inputs["Moving member"])
    return group


 
OBJ_010 = "METALLIANO_GN_TEST_QUADRANT_ROTATION_010G"
GROUP_010 = "Metalliano | Independent Quadrant Rotation | GN Lab 010G"

def build_group_010(base_group):
    old=bpy.data.node_groups.get(GROUP_010)
    if old: bpy.data.node_groups.remove(old,do_unlink=True)
    group=bpy.data.node_groups.new(GROUP_010,"GeometryNodeTree")
    for name,default,minimum,maximum in (
        ("Sidewall Width (mm)",1200.0,200.0,3000.0),
        ("Sidewall Height (mm)",800.0,200.0,2400.0),
        ("Profile Width (mm)",80.0,20.0,200.0),
        ("Profile Depth (mm)",60.0,20.0,200.0),
        ("Joint Angle (deg)",90.0,15.0,165.0),
        ("Wall Thickness (mm)",4.0,1.0,8.0)):
        q=group.inputs.new("NodeSocketFloat",name); q.default_value=default; q.min_value=minimum; q.max_value=maximum
    q=group.inputs.new("NodeSocketBool","Полая модель"); q.default_value=False
    quads=(("Q1 bottom-left",1,1,-1,-1),("Q2 bottom-right",-1,1,1,-1),("Q3 top-right",-1,-1,1,1),("Q4 top-left",1,-1,-1,1))
    for label,*_ in quads:
        for axis in ("X","Z"):
            q=group.inputs.new("NodeSocketFloat",label+" — наклон "+axis+" (deg)"); q.default_value=0.0; q.min_value=-90.0; q.max_value=90.0
    group.outputs.new("NodeSocketGeometry","Geometry")
    nodes,links=group.nodes,group.links
    gi=nodes.new("NodeGroupInput"); gi.location=(-1200,0)
    go=nodes.new("NodeGroupOutput"); go.location=(1900,0)
    join=nodes.new("GeometryNodeJoinGeometry"); join.label="Four corners — rectangular sidewall"; join.location=(1900,0)
    common=("Sidewall Width (mm)","Sidewall Height (mm)","Profile Width (mm)","Profile Depth (mm)","Joint Angle (deg)","Wall Thickness (mm)","Полая модель")
    for i,(label,sx,sz,txs,tzs) in enumerate(quads):
        y=1050-i*700
        inst=nodes.new("GeometryNodeGroup"); inst.node_tree=base_group; inst.label=label+" — 009D corner"; inst.location=(-900,y)
        for name in common: links.new(gi.outputs[name],inst.inputs[name])
        xr=nodes.new("ShaderNodeMath"); xr.operation="MULTIPLY"; xr.label=label+" X radians"; xr.location=(-650,y-100)
        links.new(gi.outputs[label+" — наклон X (deg)"],xr.inputs[0]); xr.inputs[1].default_value=math.pi/180.0
        zr=nodes.new("ShaderNodeMath"); zr.operation="MULTIPLY"; zr.label=label+" Z radians"; zr.location=(-650,y-300)
        links.new(gi.outputs[label+" — наклон Z (deg)"],zr.inputs[0]); zr.inputs[1].default_value=math.pi/180.0

        # Shared pivot-to-centre distance, in millimetres. Define it
        # before the intersection calculation because that calculation uses it.
        early_span = nodes.new("ShaderNodeMath"); early_span.operation="SUBTRACT"
        early_span.label=label+" outside width minus profile width"; early_span.location=(-400,y-1150)
        links.new(gi.outputs["Sidewall Width (mm)"],early_span.inputs[0])
        links.new(gi.outputs["Profile Width (mm)"],early_span.inputs[1])
        half_span = nodes.new("ShaderNodeMath"); half_span.operation="MULTIPLY"
        half_span.label=label+" pivot-to-centre distance mm"; half_span.location=(-200,y-1150)
        links.new(early_span.outputs[0],half_span.inputs[0]); half_span.inputs[1].default_value=0.5

        # Calculate the two individual reaches to one common intersection.
        # The lower pair uses same-sign input angles; Q2 is mirrored on X.
        # For included angle alpha+beta:
        # L_left  = 2*a*sin(beta)/sin(alpha+beta)
        # L_right = 2*a*sin(alpha)/sin(alpha+beta)
        # At zero tilt, use the original reach a. The profile half-width
        # remains in the stock allowance, so compensation is target-a.
        left_angle = nodes.new("ShaderNodeMath"); left_angle.operation="ABSOLUTE"
        left_angle.label="Q1 absolute Z angle"; left_angle.location=(-400,y-350)
        links.new(gi.outputs["Q1 bottom-left — наклон Z (deg)"],left_angle.inputs[0])
        right_angle = nodes.new("ShaderNodeMath"); right_angle.operation="ABSOLUTE"
        right_angle.label="Q2 absolute Z angle"; right_angle.location=(-400,y-500)
        links.new(gi.outputs["Q2 bottom-right — наклон Z (deg)"],right_angle.inputs[0])
        left_rad = nodes.new("ShaderNodeMath"); left_rad.operation="MULTIPLY"
        left_rad.label="Q1 angle radians"; left_rad.location=(-200,y-350)
        links.new(left_angle.outputs[0],left_rad.inputs[0]); left_rad.inputs[1].default_value=math.pi/180.0
        right_rad = nodes.new("ShaderNodeMath"); right_rad.operation="MULTIPLY"
        right_rad.label="Q2 angle radians"; right_rad.location=(-200,y-500)
        links.new(right_angle.outputs[0],right_rad.inputs[0]); right_rad.inputs[1].default_value=math.pi/180.0
        angle_sum = nodes.new("ShaderNodeMath"); angle_sum.operation="ADD"
        angle_sum.label="Included angle alpha plus beta"; angle_sum.location=(0,y-400)
        links.new(left_rad.outputs[0],angle_sum.inputs[0]); links.new(right_rad.outputs[0],angle_sum.inputs[1])
        sin_sum = nodes.new("ShaderNodeMath"); sin_sum.operation="SINE"
        sin_sum.label="Sine of included angle"; sin_sum.location=(200,y-400)
        links.new(angle_sum.outputs[0],sin_sum.inputs[0])
        sin_other = nodes.new("ShaderNodeMath"); sin_other.operation="SINE"
        sin_other.label="Sine of opposite side angle"; sin_other.location=(0,y-600)
        links.new((right_rad if i==0 else left_rad).outputs[0],sin_other.inputs[0])
        twice_a = nodes.new("ShaderNodeMath"); twice_a.operation="MULTIPLY"
        twice_a.label="Twice pivot-to-centre distance"; twice_a.location=(200,y-650)
        links.new(half_span.outputs[0],twice_a.inputs[0]); twice_a.inputs[1].default_value=2.0
        numerator = nodes.new("ShaderNodeMath"); numerator.operation="MULTIPLY"
        numerator.label="Intersection reach numerator"; numerator.location=(400,y-600)
        links.new(twice_a.outputs[0],numerator.inputs[0]); links.new(sin_other.outputs[0],numerator.inputs[1])
        safe_denominator = nodes.new("ShaderNodeMath"); safe_denominator.operation="MAXIMUM"
        safe_denominator.label="Avoid zero-angle division"; safe_denominator.location=(400,y-400)
        links.new(sin_sum.outputs[0],safe_denominator.inputs[0]); safe_denominator.inputs[1].default_value=0.000001
        calculated_reach = nodes.new("ShaderNodeMath"); calculated_reach.operation="DIVIDE"
        calculated_reach.label="Individual reach to common intersection"; calculated_reach.location=(600,y-550)
        links.new(numerator.outputs[0],calculated_reach.inputs[0]); links.new(safe_denominator.outputs[0],calculated_reach.inputs[1])
        nonzero = nodes.new("ShaderNodeMath"); nonzero.operation="GREATER_THAN"
        nonzero.label="Any lower tilt?"; nonzero.location=(400,y-800)
        links.new(sin_sum.outputs[0],nonzero.inputs[0]); nonzero.inputs[1].default_value=0.000001
        reach_switch = nodes.new("GeometryNodeSwitch"); reach_switch.input_type="FLOAT"
        reach_switch.label=label+" use original reach at zero tilt"; reach_switch.location=(800,y-550)
        links.new(nonzero.outputs[0],reach_switch.inputs["Switch"])
        links.new(half_span.outputs[0],reach_switch.inputs["False"])
        links.new(calculated_reach.outputs[0],reach_switch.inputs["True"])
        dynamic_extension = nodes.new("ShaderNodeMath"); dynamic_extension.operation="SUBTRACT"
        dynamic_extension.label=label+" individual reach compensation"; dynamic_extension.location=(1000,y-550)
        links.new(reach_switch.outputs["Output"],dynamic_extension.inputs[0])
        links.new(half_span.outputs[0],dynamic_extension.inputs[1])
        # Preserve the half-profile overlap used by the original 009D joint:
        # the calculated axis reach is measured from the corner pivot.
        links.new(dynamic_extension.outputs[0],inst.inputs["Crossmember extra extension (mm)"])

        e=nodes.new("ShaderNodeCombineXYZ"); e.label=label+" local tilt"; e.location=(-400,y-100)
        links.new(xr.outputs[0],e.inputs["X"]); links.new(zr.outputs[0],e.inputs["Z"])
        # Keep the horizontal and vertical members as separate geometry streams.
        # The lower-centre Boolean must trim only the horizontal cross-member.
        tilt_fixed=nodes.new("GeometryNodeTransform"); tilt_fixed.label=label+" horizontal member tilt"; tilt_fixed.location=(-150,y+100)
        links.new(inst.outputs["Fixed member"],tilt_fixed.inputs["Geometry"]); links.new(e.outputs["Vector"],tilt_fixed.inputs["Rotation"])
        tilt_moving=nodes.new("GeometryNodeTransform"); tilt_moving.label=label+" vertical member tilt"; tilt_moving.location=(-150,y-150)
        links.new(inst.outputs["Moving member"],tilt_moving.inputs["Geometry"]); links.new(e.outputs["Vector"],tilt_moving.inputs["Rotation"])
        # The 009D corner geometry extends outward by half the profile width.
        # Move each pivot inward by that amount so Width/Height describe the
        # finished outside dimensions of the complete sidewall.
        profile_allowance=nodes.new("ShaderNodeMath"); profile_allowance.operation="MULTIPLY"
        profile_allowance.label="Full profile width — outside dimension correction"; profile_allowance.location=(-400,y-900)
        links.new(gi.outputs["Profile Width (mm)"],profile_allowance.inputs[0]); profile_allowance.inputs[1].default_value=1.0
        hw_sub=nodes.new("ShaderNodeMath"); hw_sub.operation="SUBTRACT"; hw_sub.label="Width minus full profile allowance"; hw_sub.location=(-150,y-500)
        links.new(gi.outputs["Sidewall Width (mm)"],hw_sub.inputs[0]); links.new(profile_allowance.outputs[0],hw_sub.inputs[1])
        hw=nodes.new("ShaderNodeMath"); hw.operation="MULTIPLY"; hw.label="Half outside width to pivot"; hw.location=(50,y-500)
        links.new(hw_sub.outputs[0],hw.inputs[0]); hw.inputs[1].default_value=0.0005
        hh_sub=nodes.new("ShaderNodeMath"); hh_sub.operation="SUBTRACT"; hh_sub.label="Height minus full profile allowance"; hh_sub.location=(-150,y-700)
        links.new(gi.outputs["Sidewall Height (mm)"],hh_sub.inputs[0]); links.new(profile_allowance.outputs[0],hh_sub.inputs[1])
        hh=nodes.new("ShaderNodeMath"); hh.operation="MULTIPLY"; hh.label="Half outside height to pivot"; hh.location=(50,y-700)
        links.new(hh_sub.outputs[0],hh.inputs[0]); hh.inputs[1].default_value=0.0005
        tx=nodes.new("ShaderNodeMath"); tx.operation="MULTIPLY"; tx.location=(-150,y-500)
        links.new(hw.outputs[0],tx.inputs[0]); tx.inputs[1].default_value=txs
        tz=nodes.new("ShaderNodeMath"); tz.operation="MULTIPLY"; tz.location=(-150,y-700)
        links.new(hh.outputs[0],tz.inputs[0]); tz.inputs[1].default_value=tzs
        pos=nodes.new("ShaderNodeCombineXYZ"); pos.label=label+" corner pivot position"; pos.location=(100,y-550)
        links.new(tx.outputs[0],pos.inputs["X"]); links.new(tz.outputs[0],pos.inputs["Z"])

        # The asymmetric axis intersection is offset in the XY sidewall plane.
        # Calculate it from the Q1 pivot and Q1's individual axis reach.
        if i == 0:
            q1_signed_rad = nodes.new("ShaderNodeMath"); q1_signed_rad.operation="MULTIPLY"
            q1_signed_rad.label="Q1 signed Z angle radians"; q1_signed_rad.location=(100,y-1250)
            links.new(gi.outputs["Q1 bottom-left — наклон Z (deg)"],q1_signed_rad.inputs[0])
            q1_signed_rad.inputs[1].default_value=math.pi/180.0
            q1_reach_m = nodes.new("ShaderNodeMath"); q1_reach_m.operation="MULTIPLY"
            q1_reach_m.label="Q1 intersection reach metres"; q1_reach_m.location=(1100,y-700)
            links.new(reach_switch.outputs["Output"],q1_reach_m.inputs[0])
            q1_reach_m.inputs[1].default_value=0.001
            q1_cos = nodes.new("ShaderNodeMath"); q1_cos.operation="COSINE"
            q1_cos.label="Q1 axis X direction"; q1_cos.location=(300,y-1250)
            links.new(q1_signed_rad.outputs[0],q1_cos.inputs[0])
            q1_sin = nodes.new("ShaderNodeMath"); q1_sin.operation="SINE"
            q1_sin.label="Q1 axis Y direction"; q1_sin.location=(300,y-1400)
            links.new(q1_signed_rad.outputs[0],q1_sin.inputs[0])
            q1_dx = nodes.new("ShaderNodeMath"); q1_dx.operation="MULTIPLY"
            q1_dx.label="Q1 pivot-to-intersection X"; q1_dx.location=(1300,y-700)
            links.new(q1_reach_m.outputs[0],q1_dx.inputs[0]); links.new(q1_cos.outputs[0],q1_dx.inputs[1])
            q1_dy = nodes.new("ShaderNodeMath"); q1_dy.operation="MULTIPLY"
            q1_dy.label="Q1 pivot-to-intersection Y"; q1_dy.location=(1300,y-850)
            links.new(q1_reach_m.outputs[0],q1_dy.inputs[0]); links.new(q1_sin.outputs[0],q1_dy.inputs[1])
            intersection_x = nodes.new("ShaderNodeMath"); intersection_x.operation="ADD"
            intersection_x.label="Shared axis intersection X"; intersection_x.location=(1500,y-700)
            links.new(tx.outputs[0],intersection_x.inputs[0]); links.new(q1_dx.outputs[0],intersection_x.inputs[1])
            intersection_y = q1_dy

        place_fixed=nodes.new("GeometryNodeTransform"); place_fixed.label=label+" horizontal member mirror and place"; place_fixed.location=(350,y+100)
        links.new(tilt_fixed.outputs["Geometry"],place_fixed.inputs["Geometry"]); place_fixed.inputs["Scale"].default_value=(sx,1.0,sz)
        links.new(pos.outputs["Vector"],place_fixed.inputs["Translation"])
        place_moving=nodes.new("GeometryNodeTransform"); place_moving.label=label+" vertical member mirror and place"; place_moving.location=(350,y-150)
        links.new(tilt_moving.outputs["Geometry"],place_moving.inputs["Geometry"]); place_moving.inputs["Scale"].default_value=(sx,1.0,sz)
        links.new(pos.outputs["Vector"],place_moving.inputs["Translation"])

        # 010G: adapt the lower central miter plane to the average Z tilt
        # of Q1 and Q2. The plane passes through the calculated intersection of the two lower member axes.
        # X tilt rolls the profile around its longitudinal axis and does
        # not change the centre-cut normal.
        if i in (0, 1):
            cutter=nodes.new("GeometryNodeMeshCube")
            cutter.label=label+" adaptive lower-centre end cutter"
            cutter.location=(650,y-350)
            cutter.inputs["Size"].default_value=(10.0,10.0,10.0)
            cutter_transform=nodes.new("GeometryNodeTransform")
            cutter_transform.label=label+" adaptive centre half-space"
            cutter_transform.location=(850,y-350)
            links.new(cutter.outputs["Mesh"],cutter_transform.inputs["Geometry"])
            # The right member is mirrored on X, so its world-space tilt has the
            # opposite sign. The shared bisector uses (Q1 - Q2) / 2, and its plane is translated to the calculated axis intersection.
            z_sum=nodes.new("ShaderNodeMath"); z_sum.operation="SUBTRACT"
            z_sum.label="Lower pair — Q1 Z minus Q2 Z"; z_sum.location=(650,y-650)
            links.new(gi.outputs["Q1 bottom-left — наклон Z (deg)"],z_sum.inputs[0])
            links.new(gi.outputs["Q2 bottom-right — наклон Z (deg)"],z_sum.inputs[1])
            z_half=nodes.new("ShaderNodeMath"); z_half.operation="MULTIPLY"
            z_half.label="Lower joint bisector angle — half difference"; z_half.location=(850,y-650)
            links.new(z_sum.outputs[0],z_half.inputs[0]); z_half.inputs[1].default_value=0.5
            z_rad=nodes.new("ShaderNodeMath"); z_rad.operation="MULTIPLY"
            z_rad.label="Bisector angle radians"; z_rad.location=(1050,y-650)
            links.new(z_half.outputs[0],z_rad.inputs[0]); z_rad.inputs[1].default_value=math.pi/180.0
            cutter_rot=nodes.new("ShaderNodeCombineXYZ"); cutter_rot.label="Adaptive cutter rotation"
            cutter_rot.location=(1250,y-650)
            links.new(z_rad.outputs[0],cutter_rot.inputs["Z"])
            links.new(cutter_rot.outputs["Vector"],cutter_transform.inputs["Rotation"])
            c=nodes.new("ShaderNodeMath"); c.operation="COSINE"; c.label="Bisector normal X"
            c.location=(850,y-850); links.new(z_rad.outputs[0],c.inputs[0])
            sn=nodes.new("ShaderNodeMath"); sn.operation="SINE"; sn.label="Bisector normal Y"
            sn.location=(850,y-1050); links.new(z_rad.outputs[0],sn.inputs[0])
            sign=1.0 if i==0 else -1.0
            ox=nodes.new("ShaderNodeMath"); ox.operation="MULTIPLY"; ox.label="Cutter offset X"
            ox.location=(1050,y-850); links.new(c.outputs[0],ox.inputs[0]); ox.inputs[1].default_value=5.0*sign
            oy=nodes.new("ShaderNodeMath"); oy.operation="MULTIPLY"; oy.label="Cutter offset Y"
            oy.location=(1050,y-1050); links.new(sn.outputs[0],oy.inputs[0]); oy.inputs[1].default_value=5.0*sign
            offset=nodes.new("ShaderNodeCombineXYZ"); offset.label="Offset along adaptive normal"
            offset.location=(1250,y-900)
            links.new(ox.outputs[0],offset.inputs["X"]); links.new(oy.outputs[0],offset.inputs["Y"])
            plane_x = nodes.new("ShaderNodeMath"); plane_x.operation="ADD"
            plane_x.label="Central plane X — intersection plus normal offset"; plane_x.location=(1450,y-850)
            links.new(intersection_x.outputs[0],plane_x.inputs[0]); links.new(ox.outputs[0],plane_x.inputs[1])
            plane_y = nodes.new("ShaderNodeMath"); plane_y.operation="ADD"
            plane_y.label="Central plane Y — intersection plus normal offset"; plane_y.location=(1450,y-1050)
            links.new(intersection_y.outputs[0],plane_y.inputs[0]); links.new(oy.outputs[0],plane_y.inputs[1])
            plane_translation = nodes.new("ShaderNodeCombineXYZ")
            plane_translation.label="Adaptive half-space positioned at shared intersection"
            plane_translation.location=(1650,y-900)
            links.new(plane_x.outputs[0],plane_translation.inputs["X"])
            links.new(plane_y.outputs[0],plane_translation.inputs["Y"])
            links.new(plane_translation.outputs["Vector"],cutter_transform.inputs["Translation"])
            trim=nodes.new("GeometryNodeMeshBoolean")
            trim.operation="DIFFERENCE"
            trim.label=label+" adaptive miter cut at lower centre"
            trim.location=(1150,y)
            try: trim.solver="EXACT"
            except Exception: pass
            links.new(place_fixed.outputs["Geometry"],trim.inputs["Mesh 1"])
            links.new(cutter_transform.outputs["Geometry"],trim.inputs["Mesh 2"])
            links.new(trim.outputs["Mesh"],join.inputs["Geometry"])
            links.new(place_moving.outputs["Geometry"],join.inputs["Geometry"])
        else:
            links.new(place_fixed.outputs["Geometry"],join.inputs["Geometry"])
            links.new(place_moving.outputs["Geometry"],join.inputs["Geometry"])
    links.new(join.outputs["Geometry"],go.inputs["Geometry"])
    return group

def main():
    old=bpy.data.objects.get(OBJ_010)
    if old: bpy.data.objects.remove(old,do_unlink=True)
    base_group=build_group()
    node_group=build_group_010(base_group)
    mesh=bpy.data.meshes.new(OBJ_010+"_Mesh")
    obj=bpy.data.objects.new(OBJ_010,mesh); bpy.context.collection.objects.link(obj)
    mod=obj.modifiers.new("Metalliano Quadrant Rotation 010G","NODES"); mod.node_group=node_group
    for selected in list(bpy.context.selected_objects): selected.select_set(False)
    obj.select_set(True); bpy.context.view_layer.objects.active=obj
    print("GN Lab 010G ready: lower cross-members are individually extended or shortened to a shared intersection computed from both same-sign Z tilt angles; vertical members retain the 010D behaviour.")
    print("Test the lower central joint first at zero tilt. The lower cross-member reaches are calculated independently from both same-sign angles. Test Q1=Q2=0, then 18/18, 30/30, 45/45, 60/60 and finally asymmetric 45/15. This remains an isolated lower-pair test.")

main()
