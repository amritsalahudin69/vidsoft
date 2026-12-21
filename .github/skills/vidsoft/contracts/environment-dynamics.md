# VE4A — Parent temporal environment contract
Status: candidate bounded autumn coast proof. The parent owns meanings, units, parameter validation and temporal consistency; backend owns geometry, particles, simulation/rendering. User is not required to author this recipe.

Time is seconds, frame f sampled at t=f/fps, f=0..frames-1. No frame duplication or hidden FPS conversion. Duration = frames/fps. One host-owned timeline; the test uses standalone static authored camera, not a production camera lock. Preserve requested size and mode. Backend must declare target bindings and produce all requested effects; unsupported capability blocks.

Bounded implemented effects:
- water_ripples: amplitude world units, frequency Hz; travel via continuous phase, no moving entire ocean plane or UV jumps.
- vegetation_wind: amplitude world units, frequency Hz; smooth local displacement of foliage clusters only; roots fixed. No full branch deformation/collision model claimed.
- falling_leaves: count, fall_speed world units/s, drift world units/s. Stable per-leaf identity and rotation, no respawn in test interval. Native geometry provides occlusion. Approximate terrain clearance, no complete obstacle collision or surface accumulation. 
- Snowfall, rainfall, flowing rivers, weather transitions and dynamic daylight remain unbound in VE4A. Previous historical snow proof remains preserved; it is not yet in this provider route. Static season/time rules are unchanged.
- The temporary base native scene is generated from code without external raster or .blend input; final output is editable native source.
- The parent video delivery validates contiguous RGB frames with exact dimensions and frame counts, checks distinct source frame hashes, applies immutable VE2 optical adapter and continuously encodes/decodes. Distinct frames alone do not establish lack of flicker. Actual motion inspection is separate.
