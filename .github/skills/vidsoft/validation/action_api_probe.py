import bpy
import json

bpy.ops.mesh.primitive_cube_add()
obj = bpy.context.object
obj.location.x = 1
obj.keyframe_insert(data_path="location", frame=1)
obj.location.x = 2
obj.keyframe_insert(data_path="location", frame=2)
action = obj.animation_data.action

result = {
    "blender_version": bpy.app.version_string,
    "action_type": type(action).__name__,
    "action_fcurves": hasattr(action, "fcurves"),
    "action_slots": hasattr(action, "slots"),
    "action_layers": hasattr(action, "layers"),
    "layers": [],
}
for layer in action.layers:
    layer_data = {"name": layer.name, "strips": []}
    for strip in layer.strips:
        strip_data = {
            "type": type(strip).__name__,
            "channelbags": hasattr(strip, "channelbags"),
            "fcurves": hasattr(strip, "fcurves"),
            "bags": [],
        }
        for bag in getattr(strip, "channelbags", []):
            strip_data["bags"].append({
                "slot_handle": bag.slot_handle,
                "fcurves": hasattr(bag, "fcurves"),
                "curve_count": len(bag.fcurves),
            })
        layer_data["strips"].append(strip_data)
    result["layers"].append(layer_data)

print(json.dumps(result, indent=2))
