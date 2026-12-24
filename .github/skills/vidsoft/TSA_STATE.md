# TSA state — VIDSOFT 2.0.0 Stable

## Release status

- Release: `2.0.0`, `STABLE` after SR-08 gates.
- Architecture: `/vidsoft` owns visual intent mapping and provider routing;
  `/vidsoftnative` is the native visual provider.
- Shared Core, capability registry and canonical optical implementation are
  singular.
- Recovery baseline: VIDSOFT v1.1.0 retained in a separately verified,
  reversible development backup.
- SR-05 Blender provider remains `DEFERRED`.

## Reconciliation

- SR-07A native package and accepted SR-07B environmental dynamics are
  integrated in the normal job, route, lifecycle and provider paths.
- `motion.environmental_dynamics` is optional and participates in the existing
  motion identity and cache key.
- Rain/snow remain fixture-only; vegetation visual remains `NOT_TESTED`.
- SR-04 rejected optimizations were not adopted.
- Production authority boundaries are unchanged. External TSAVSkill and
  EXVIDSkill runtime interoperability remains `NOT_TESTED`.
- The v2.0.0 lake-village scene is a demonstration fixture, not a mandatory
  production template.

## Validation evidence

- Normal `/vidsoft` routing, native creation/open, deterministic evaluation
  and bounded two-frame rendering were exercised from the release source.
- The bounded proof reported zero Blender probes/invocations, zero compiled
  scene rebuilds on `OPEN`, and 11 compiled asset loads.
- Targeted package tests include motion identity/cache invalidation,
  exact-repeat cache hits, unsupported-feature blocking, registry
  singularity and canonical-optics-source checks.
- The accepted SR-07A and SR-07B videos are reused as prior evidence. No
  full SR-08 production render was performed.
- Current machine's two-frame render measured about 7.7 seconds total; it is
  not a generalized throughput benchmark.
- Historical SR-07B aesthetic limitations are accepted for this milestone;
  no additional visual improvement is claimed.

## Governance and residual risk

- Third-party assets retain source attribution; license verification beyond
  Openverse indexing is unresolved.
- No general repository code license is asserted.
- Release package evidence and hashes are in the SR-08 report and release
  manifest. Do not treat package presence as proof of external host runtime
  compatibility.
- Stop before repository cleanup, Git commit, tag or push.
