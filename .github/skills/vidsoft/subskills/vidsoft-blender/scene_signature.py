"""Stable semantic signatures for Blender scene reuse checks."""
import hashlib
import json
from array import array


def _digest(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _matrix_values(matrix):
    return [[round(float(value), 8) for value in row] for row in matrix]


def _socket_value(socket):
    if not hasattr(socket, "default_value"):
        return None
    value = socket.default_value
    if isinstance(value, (bool, int, float, str)):
        return round(float(value), 8) if isinstance(value, float) else value
    try:
        return [round(float(item), 8) for item in value]
    except (TypeError, ValueError):
        return str(value)


def snapshot_scene(scene, data):
    objects = sorted(
        (obj.name, obj.type)
        for obj in scene.objects
    )
    meshes = []
    mesh_hashes = {}
    for obj in sorted((item for item in scene.objects if item.type == "MESH"), key=lambda item: item.name):
        mesh_data = obj.data
        if mesh_data.name not in mesh_hashes:
            digest = hashlib.sha256()
            coordinates = array("f", [0.0]) * (len(mesh_data.vertices) * 3)
            if coordinates:
                mesh_data.vertices.foreach_get("co", coordinates)
                digest.update(coordinates.tobytes())
            edge_indices = array("i", [0]) * (len(mesh_data.edges) * 2)
            if edge_indices:
                mesh_data.edges.foreach_get("vertices", edge_indices)
                digest.update(edge_indices.tobytes())
            loop_indices = array("i", [0]) * len(mesh_data.loops)
            if loop_indices:
                mesh_data.loops.foreach_get("vertex_index", loop_indices)
                digest.update(loop_indices.tobytes())
            loop_starts = array("i", [0]) * len(mesh_data.polygons)
            loop_totals = array("i", [0]) * len(mesh_data.polygons)
            if loop_starts:
                mesh_data.polygons.foreach_get("loop_start", loop_starts)
                mesh_data.polygons.foreach_get("loop_total", loop_totals)
                digest.update(loop_starts.tobytes())
                digest.update(loop_totals.tobytes())
            mesh_hashes[mesh_data.name] = digest.hexdigest()
        meshes.append({
            "object": obj.name,
            "data": mesh_data.name,
            "data_sha256": mesh_hashes[mesh_data.name],
            "vertices": len(mesh_data.vertices),
            "edges": len(mesh_data.edges),
            "polygons": len(mesh_data.polygons),
            "matrix_world": _matrix_values(obj.matrix_world),
        })
    used_materials = {
        slot.material.name: slot.material
        for obj in scene.objects
        for slot in obj.material_slots
        if slot.material is not None
    }
    materials = []
    for material in sorted(used_materials.values(), key=lambda item: item.name):
        nodes = []
        if material.node_tree:
            nodes = []
            for node in material.node_tree.nodes:
                nodes.append({
                    "name": node.name,
                    "type": node.bl_idname,
                    "inputs": [
                        (socket.name, _socket_value(socket))
                        for socket in node.inputs
                    ],
                    "image": (
                        node.image.filepath
                        if getattr(node, "image", None) is not None
                        else None
                    ),
                })
            nodes.sort(key=lambda item: (item["name"], item["type"]))
            links = sorted(
                (
                    link.from_node.name,
                    link.from_socket.name,
                    link.to_node.name,
                    link.to_socket.name,
                )
                for link in material.node_tree.links
            )
        else:
            links = []
        materials.append({
            "name": material.name,
            "use_nodes": material.use_nodes,
            "nodes": nodes,
            "links": links,
            "diffuse_color": [round(float(value), 8) for value in material.diffuse_color],
        })
    scene_collections = [scene.collection, *scene.collection.children_recursive]
    collections = []
    for collection in sorted(scene_collections, key=lambda item: item.name):
        collections.append({
            "name": collection.name,
            "objects": sorted(obj.name for obj in collection.objects),
            "children": sorted(child.name for child in collection.children),
        })
    return {
        "object_count": len(objects),
        "mesh_object_count": len(meshes),
        "material_count": len(materials),
        "collection_count": len(collections),
        "object_sha256": _digest(objects),
        "geometry_sha256": _digest(meshes),
        "material_sha256": _digest(materials),
        "collection_sha256": _digest(collections),
    }


def snapshot_reuse_state(scene, data):
    """Cheap in-process check that camera edits retain existing scene datablocks."""
    objects = sorted(
        (obj.name, obj.type, obj.as_pointer())
        for obj in scene.objects
    )
    meshes = sorted(
        (
            obj.name,
            obj.data.name,
            obj.data.as_pointer(),
            len(obj.data.vertices),
            len(obj.data.edges),
            len(obj.data.polygons),
        )
        for obj in scene.objects
        if obj.type == "MESH"
    )
    materials = sorted(
        (material.name, material.as_pointer())
        for material in {
            slot.material.name: slot.material
            for obj in scene.objects
            for slot in obj.material_slots
            if slot.material is not None
        }.values()
    )
    collections = sorted(
        (
            collection.name,
            collection.as_pointer(),
            tuple(sorted(obj.name for obj in collection.objects)),
        )
        for collection in [scene.collection, *scene.collection.children_recursive]
    )
    return {
        "object_sha256": _digest(objects),
        "geometry_sha256": _digest(meshes),
        "material_sha256": _digest(materials),
        "collection_sha256": _digest(collections),
    }


def assert_scene_signature(actual, expected):
    keys = (
        "object_count",
        "mesh_object_count",
        "material_count",
        "collection_count",
        "object_sha256",
        "geometry_sha256",
        "material_sha256",
        "collection_sha256",
    )
    mismatches = [key for key in keys if actual.get(key) != expected.get(key)]
    if mismatches:
        raise RuntimeError("scene identity signature mismatch: " + ", ".join(mismatches))
