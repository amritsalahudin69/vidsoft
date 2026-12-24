# VIDSOFT 2.0.0 capability matrix

The canonical provider registry is `providers.json`. The native provider
metadata file references that registry and intentionally does not duplicate
the capability list.

| Capability | v2.0.0 status | Scope / evidence |
|---|---|---|
| Native layered scene and high-resolution raster layers | Implemented | Independent SR-07A package; reusable environment/object layers. |
| External RGBA objects, masks and layered compositing | Implemented | Bundled native scene lifecycle and bounded example. |
| Layer lighting and atmospheric depth | Implemented | Raster/2.5D composition; not a general volumetric renderer. |
| Mask-driven water and historical water motion | Implemented | Mathematical visual motion, not hydrodynamics. |
| Shared wind field and falling-leaf response | Implemented | Absolute-time deterministic evaluation. |
| Travelling water waves and fog advection | Implemented | Integrated through normal `OPEN`, evaluate and render lifecycle. |
| Camera parallax and independent object motion | Implemented | Caller-authored constraints remain authoritative. |
| Frame receipts, cache, resume and continuous MP4 export | Implemented | Existing Shared Core and canonical optical delivery path. |
| Canonical luminous-dot optics | Protected / unchanged | `vidsoft/runtime/optics_reference.py`; byte identity preserved. |
| Rainfall and snowfall | Fixture-only | Not registered for normal production routing. |
| Vegetation response beyond tested leaf motion | NOT_TESTED | No broader visual capability claim. |
| Blender provider | DEFERRED | SR-05 candidate retained separately; not present in this route. |
| TSAVSkill / EXVIDSkill runtime interoperability | NOT_TESTED | Contracts/runtime ownership remain external. |

`organic_deformation`, rainfall and snowfall are not v2.0.0 registered
production capabilities. Unsupported requests return `BLOCKED`; there is no
provider fallback.
