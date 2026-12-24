# Migration to VIDSOFT 2.0.0

VIDSOFT 2.0.0 changes the active package to the self-contained native provider
and adds optional `motion.environmental_dynamics` to the existing native scene
job. Existing jobs without that key retain the prior motion path.

## Upgrade

1. Keep the existing VIDSOFT directory unchanged as a rollback copy.
2. Extract the complete v2.0.0 package into a new project-local skill location.
3. Install `requirements.txt` in the intended Python environment.
4. Verify `/vidsoft` and `/vidsoftnative` discovery from the extracted project.
5. Run the package tests and `python -m vidsoftrouting plan JOB.json` before
   migrating production jobs.

Do not copy only `SKILL.md`, and do not merge v2 files over v1.1.0 in place
until the new package has passed local verification. This release archive
contains no Blender provider; SR-05 remains deferred.

## Job compatibility

`motion.environmental_dynamics` is optional and is validated against the
existing environment layers and objects. Its parameters participate in the
existing motion identity, so changing them invalidates affected frame
receipts while preserving earlier scene revisions. Unsupported capabilities
and fixture-only rainfall/snowfall requests block rather than silently
falling back.

See the bundled lake-village scene for an illustrative configuration. It is
not a required production template.
