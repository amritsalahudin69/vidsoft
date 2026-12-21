import json
import math
import sys
from pathlib import Path

import bpy


root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "subskills" / "vidsoft-blender"))
from native.lighting import apply

camera = {
    "position": [25, -31, 13],
    "target": [-6, 9, 7],
    "lens": 35,
}
apply(camera, [384, 288], "afternoon")

nodes = bpy.context.scene.world.node_tree.nodes
sky = next(node for node in nodes if node.bl_idname == "ShaderNodeTexSky")
enum_ids = [item.identifier for item in sky.bl_rna.properties["sky_type"].enum_items]
expected_model = "NISHITA" if "NISHITA" in enum_ids else "MULTIPLE_SCATTERING"
assert sky.sky_type == expected_model

sky.sun_elevation = math.radians(35)
sky.sun_disc = False
keyframe_inserted = sky.keyframe_insert(data_path="sun_elevation", frame=1)
assert keyframe_inserted

properties = {}
for name in (
    "sky_type",
    "sun_elevation",
    "sun_disc",
    "sun_rotation",
    "sun_intensity",
    "sun_size",
    "air_density",
    "aerosol_density",
    "dust_density",
    "ground_albedo",
    "ozone_density",
    "turbidity",
):
    prop = sky.bl_rna.properties.get(name)
    if prop is not None:
        properties[name] = {
            "type": prop.type,
            "read_only": sky.is_property_readonly(name),
        }

assert properties["sun_elevation"]["read_only"] is False
assert properties["sun_disc"]["read_only"] is False
assert abs(sky.sun_elevation - math.radians(35)) < 1e-6
scene = bpy.context.scene
compositor = scene.compositing_node_group
assert compositor is not None
compositor_nodes = sorted(node.bl_idname for node in compositor.nodes)
assert "CompositorNodeRLayers" in compositor_nodes
assert "CompositorNodeSetAlpha" in compositor_nodes
assert "CompositorNodeAlphaOver" in compositor_nodes
assert "NodeGroupOutput" in compositor_nodes

print(
    json.dumps(
        {
            "blender_version": bpy.app.version_string,
            "sky_type_enums": enum_ids,
            "selected_sky_type": sky.sky_type,
            "sun_elevation": sky.sun_elevation,
            "sun_disc": sky.sun_disc,
            "sun_elevation_keyframe_inserted": keyframe_inserted,
            "related_sky_properties": properties,
            "compositor": {
                "enabled": scene.use_nodes,
                "node_group": compositor.bl_idname,
                "nodes": compositor_nodes,
                "links": len(compositor.links),
            },
            "render_engine": scene.render.engine,
            "resolution": [
                scene.render.resolution_x,
                scene.render.resolution_y,
            ],
            "status": "PASS",
        },
        indent=2,
    )
)
