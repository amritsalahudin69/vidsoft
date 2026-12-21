import bpy


scene = bpy.context.scene
props = set(scene.bl_rna.properties.keys())
print("SCENE_NODE_TREE:", "node_tree" in props)
print("SCENE_USE_NODES:", "use_nodes" in props)
print("SCENE_COMPOSITING_NODE_GROUP:", "compositing_node_group" in props)
print(
    "COMPOSITOR_NODE_TYPES:",
    sorted(name for name in dir(bpy.types) if name.startswith("CompositorNode")),
)
print("GROUP_OUTPUT_NODE:", hasattr(bpy.types, "NodeGroupOutput"))
tree = bpy.data.node_groups.new("VIDSOFT compositor probe", "CompositorNodeTree")
print("COMPOSITOR_NODE_TREE:", tree.bl_idname)
tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
for identifier in (
    "CompositorNodeRLayers",
    "CompositorNodeSetAlpha",
    "CompositorNodeAlphaOver",
    "CompositorNodeRGB",
    "NodeGroupOutput",
):
    try:
        node = tree.nodes.new(identifier)
    except RuntimeError as error:
        print("NODE_TYPE:", identifier, "UNAVAILABLE:", str(error))
    else:
        print("NODE_TYPE:", identifier, "AVAILABLE:", node.bl_idname)
        print("  INPUTS:", [(socket.name, socket.bl_idname) for socket in node.inputs])
        print("  OUTPUTS:", [(socket.name, socket.bl_idname) for socket in node.outputs])
        for socket in node.inputs:
            if socket.name in {"Type", "Factor", "Straight Alpha"}:
                try:
                    value = socket.default_value
                except AttributeError:
                    value = "<no default_value>"
                print("  INPUT_VALUE:", socket.name, repr(value))
