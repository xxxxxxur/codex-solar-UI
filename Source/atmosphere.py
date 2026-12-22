"""Cloud banks formed in a spherical atmosphere (object-space distances)."""

from mathutils import Matrix


def cloud_banks(shell, radius, base, depth, top, coverage):
    material = shell.active_material
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    original = max(vertex.co.length for vertex in shell.data.vertices)
    shell.data.transform(Matrix.Scale((radius + base + depth) / original, 4))
    shell.modifiers["Shell depth"].thickness = depth
    material.cycles.volume_step_rate = 0.21
    coord = nodes["Texture Coordinate"]
    coord.location = (-1660, 255)
    vector = coord.outputs["Object"]

    # Envelope and erosion are independent of height. Raising the cutoff
    # outward shrinks each footprint to its densest cores at the cloud tops.
    broad = nodes.new("ShaderNodeTexNoise")
    broad.label = "Weather systems"
    broad.location = (-1370, 620)
    links.new(vector, broad.inputs["Vector"])
    broad.inputs["Scale"].default_value = 0.037 if radius > 300 else 0.072
    broad.inputs["Roughness"].default_value = 0.564
    broad.inputs["Detail"].default_value = 4.5
    broad.inputs["Distortion"].default_value = 0.29
    detail = nodes["Noise Texture"]
    detail.location = (-1370, 265)
    detail.label = "Turbulent edge"
    detail.inputs["Scale"].default_value = 0.33
    detail.inputs["Detail"].default_value = 5.6
    field = nodes.new("ShaderNodeMixRGB")
    field.label = "Cloud banks + erosion"
    field.location = (-1070, 480)
    field.inputs[0].default_value = 0.275
    links.new(broad.outputs["Fac"], field.inputs[1])
    links.new(detail.outputs["Fac"], field.inputs[2])
    radial = nodes.new("ShaderNodeVectorMath")
    radial.location = (-1360, -185)
    radial.label = "Radius"
    radial.operation = "LENGTH"
    links.new(vector, radial.inputs[0])
    cutoff = nodes.new("ShaderNodeMapRange")
    cutoff.location = (-1080, -143)
    cutoff.label = "Cloud base → cloud tops"
    cutoff.clamp = True
    cutoff.interpolation_type = "SMOOTHSTEP"
    links.new(radial.outputs["Value"], cutoff.inputs["Value"])
    for key, value in [
        ("From Min", radius + base),
        ("From Max", radius + base + depth),
        ("To Min", coverage),
        ("To Max", top),
    ]:
        cutoff.inputs[key].default_value = value
    shape = nodes.new("ShaderNodeMath")
    shape.operation = "SUBTRACT"
    shape.label = "Carve with height"
    shape.location = (-839, 212)
    links.new(field.outputs[0], shape.inputs[0])
    links.new(cutoff.outputs["Result"], shape.inputs[1])
    edge = nodes["Color Ramp"]
    edge.location = (-629, 205)
    edge.color_ramp.elements[0].position = 0
    edge.color_ramp.elements[1].position = 0.068
    edge.color_ramp.interpolation = "EASE"
    links.new(shape.outputs[0], edge.inputs[0])
    nodes["Math"].inputs[1].default_value = 2.6
    nodes["Math.001"].inputs[1].default_value = 0.055
