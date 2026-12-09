# Metalliano Geometry Nodes Lab — Experiment 004
# Blender 3.6+. Run from Blender Text Editor.
# Builds one hollow rectangular steel profile as four joined wall plates.
# Does not modify the Metalliano add-on or previous lab objects.

import bpy

OBJ = "METALLIANO_GN_TEST_HOLLOW_PROFILE_004"
GROUP = "Metalliano | Hollow Profile | GN Lab 004"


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
        ("Profile Length (mm)", 700.0, 100.0, 2000.0),
        ("Outer Width (mm)", 80.0, 30.0, 200.0),
        ("Outer Height (mm)", 60.0, 30.0, 200.0),
        ("Wall Thickness (mm)", 4.0, 1.0, 10.0),
    ):
        socket = g.inputs.new("NodeSocketFloat", name)
        socket.default_value = default
        socket.min_value = lo
        socket.max_value = hi
    hollow_socket = g.inputs.new("NodeSocketBool", "Полая модель")
    hollow_socket.default_value = False
    # Rebuild the output interface explicitly; Blender may retain duplicate sockets.
    for socket in list(g.outputs):
        g.outputs.remove(socket)
    g.outputs.new("NodeSocketGeometry", "Geometry")

    n, links = g.nodes, g.links
    gi = n.new("NodeGroupInput")
    gi.location = (-1100, 0)
    go = n.new("NodeGroupOutput")
    go.location = (1000, 0)

    def mm(socket, y):
        node = math_node(n, "MULTIPLY", "mm to metres", (-900, y), 0.001)
        links.new(socket, node.inputs[0])
        return node.outputs[0]

    length = mm(gi.outputs["Profile Length (mm)"], 500)
    outer_w = mm(gi.outputs["Outer Width (mm)"], 250)
    outer_h = mm(gi.outputs["Outer Height (mm)"], 0)
    wall = mm(gi.outputs["Wall Thickness (mm)"], -250)

    two_wall = math_node(n, "MULTIPLY", "Two wall thicknesses", (-650, -100), 2.0)
    links.new(wall, two_wall.inputs[0])
    inner_h = math_node(n, "SUBTRACT", "Clear inner height", (-400, -150))
    links.new(outer_h, inner_h.inputs[0])
    links.new(two_wall.outputs[0], inner_h.inputs[1])

    # Top and bottom walls: full outer width, one wall thickness high.
    horizontal_size = combine(n, "Top/bottom wall size", (-400, 450))
    links.new(length, horizontal_size.inputs["X"])
    links.new(outer_w, horizontal_size.inputs["Y"])
    links.new(wall, horizontal_size.inputs["Z"])
    horizontal_cube = cube(n, "Top and bottom walls", (-150, 450))
    links.new(horizontal_size.outputs["Vector"], horizontal_cube.inputs["Size"])

    half_h = math_node(n, "MULTIPLY", "Half outer height", (-400, 150), 0.5)
    links.new(outer_h, half_h.inputs[0])
    half_wall = math_node(n, "MULTIPLY", "Half wall thickness", (-400, -50), 0.5)
    links.new(wall, half_wall.inputs[0])
    z_top = math_node(n, "SUBTRACT", "Top wall center", (-150, 100))
    links.new(half_h.outputs[0], z_top.inputs[0])
    links.new(half_wall.outputs[0], z_top.inputs[1])
    z_bottom = math_node(n, "MULTIPLY", "Bottom wall center", (-150, -100), -1.0)
    links.new(z_top.outputs[0], z_bottom.inputs[0])

    top_pos = combine(n, "Top wall position", (100, 300))
    bottom_pos = combine(n, "Bottom wall position", (100, 100))
    links.new(z_top.outputs[0], top_pos.inputs["Z"])
    links.new(z_bottom.outputs[0], bottom_pos.inputs["Z"])

    top = transform(n, "Top wall", (350, 350))
    bottom = transform(n, "Bottom wall", (350, 150))
    for node, position in ((top, top_pos), (bottom, bottom_pos)):
        links.new(horizontal_cube.outputs["Mesh"], node.inputs["Geometry"])
        links.new(position.outputs["Vector"], node.inputs["Translation"])

    # Side walls: one wall thickness wide, stopping between the top/bottom walls.
    vertical_size = combine(n, "Side wall size", (-400, -400))
    links.new(length, vertical_size.inputs["X"])
    links.new(wall, vertical_size.inputs["Y"])
    links.new(inner_h.outputs[0], vertical_size.inputs["Z"])
    vertical_cube = cube(n, "Left and right walls", (-150, -400))
    links.new(vertical_size.outputs["Vector"], vertical_cube.inputs["Size"])

    half_w = math_node(n, "MULTIPLY", "Half outer width", (-400, -650), 0.5)
    links.new(outer_w, half_w.inputs[0])
    y_side = math_node(n, "SUBTRACT", "Side wall center offset", (-150, -650))
    links.new(half_w.outputs[0], y_side.inputs[0])
    links.new(half_wall.outputs[0], y_side.inputs[1])
    y_other = math_node(n, "MULTIPLY", "Opposite side wall offset", (100, -650), -1.0)
    links.new(y_side.outputs[0], y_other.inputs[0])

    left_pos = combine(n, "Left wall position", (350, -250))
    right_pos = combine(n, "Right wall position", (350, -450))
    links.new(y_side.outputs[0], left_pos.inputs["Y"])
    links.new(y_other.outputs[0], right_pos.inputs["Y"])

    left = transform(n, "Left wall", (600, -200))
    right = transform(n, "Right wall", (600, -400))
    for node, position in ((left, left_pos), (right, right_pos)):
        links.new(vertical_cube.outputs["Mesh"], node.inputs["Geometry"])
        links.new(position.outputs["Vector"], node.inputs["Translation"])

    join = n.new("GeometryNodeJoinGeometry")
    join.label = "Assemble hollow rectangular profile"
    join.location = (800, 0)
    for node in (top, bottom, left, right):
        links.new(node.outputs["Geometry"], join.inputs["Geometry"])
    # Lightweight default: one solid outer envelope with the same dimensions.
    solid_size = combine(n, "Solid profile size", (350, 650))
    links.new(length, solid_size.inputs["X"])
    links.new(outer_w, solid_size.inputs["Y"])
    links.new(outer_h, solid_size.inputs["Z"])
    solid_cube = cube(n, "Lightweight solid profile", (600, 650))
    links.new(solid_size.outputs["Vector"], solid_cube.inputs["Size"])

    # Optional detailed mode: four separate walls forming a hollow section.
    switch = n.new("GeometryNodeSwitch")
    switch.input_type = "GEOMETRY"
    switch.label = "Solid / hollow profile"
    switch.location = (800, 350)
    # GeometryNodeSwitch in Blender 3.6 exposes sockets for every data type.
    # Name-based lookup (inputs["False"], outputs["Output"], etc.) can select
    # a disabled socket belonging to another data type. Select only enabled
    # sockets for the currently configured GEOMETRY switch.
    def active_socket(sockets, name):
        matches = [socket for socket in sockets
                   if socket.name == name and socket.enabled]
        if len(matches) != 1:
            raise RuntimeError(
                "Expected exactly one enabled {!r} socket; found {}: {}".format(
                    name, len(matches),
                    [(s.name, s.identifier, s.enabled) for s in sockets]
                )
            )
        return matches[0]

    switch_control = active_socket(switch.inputs, "Switch")
    switch_false = active_socket(switch.inputs, "False")
    switch_true = active_socket(switch.inputs, "True")
    switch_output = active_socket(switch.outputs, "Output")

    links.new(gi.outputs["Полая модель"], switch_control)
    links.new(solid_cube.outputs["Mesh"], switch_false)
    links.new(join.outputs["Geometry"], switch_true)
    links.new(switch_output, go.inputs["Geometry"])

    # Fail immediately if Blender did not create the intended live graph.
    required_sockets = (
        switch_control, switch_false, switch_true,
        switch_output, go.inputs["Geometry"],
    )
    unlinked = [
        (socket.name, socket.identifier)
        for socket in required_sockets if not socket.is_linked
    ]
    if unlinked:
        raise RuntimeError("Experiment 004 graph has unlinked required sockets: {}".format(unlinked))

    print("GN Lab 004 switch connections:",
          [(link.from_node.name, link.from_socket.identifier,
            link.to_node.name, link.to_socket.identifier)
           for link in links if link.to_node == switch or link.from_node == switch])
    return g


def main():
    old = bpy.data.objects.get(OBJ)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    group = build_group()
    mesh = bpy.data.meshes.new(OBJ + "_Mesh")
    obj = bpy.data.objects.new(OBJ, mesh)
    bpy.context.collection.objects.link(obj)
    modifier = obj.modifiers.new("Metalliano Geometry Nodes", "NODES")
    modifier.node_group = group

    for selected in list(bpy.context.selected_objects):
        selected.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    print("Metalliano GN Lab 004 ready. Edit the four inputs in the Geometry Nodes modifier.")


main()
