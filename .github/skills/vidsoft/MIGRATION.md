# Migration to VIDSOFT 1.1.0 Stable

This is a project-local migration from the earlier VIDSOFT VE7 / VE8.2 candidate layout. It does not migrate or modify TSAVSkill, Blender, production projects or user-authored Story Bibles.

## Safe replacement

1. Preserve the existing skill directory and any local changes. Do not overwrite an unknown or dirty skill copy.
2. Extract `VIDSOFT_v1.1.0.zip` into a temporary directory and run `scripts/check_release_integrity.py`.
3. Review the release notes and compare any local customizations against this package. The release keeps the VE8.2 Blender compatibility runtime and changes release documentation/metadata plus integrity tooling.
4. Install the complete `vidsoft` directory at the host's documented project-local skill path. For Copilot, this is `.github/skills/vidsoft`; see `INSTALL.md`.
5. Reload or reopen the host, verify native discovery, then run existing planner/tests against fresh output paths.
6. Keep the old copy until the new package is accepted. Roll back by restoring the preserved directory; no migration command deletes the prior installation.

## Behavior and data

- Existing internal job/spec formats are not migrated or rewritten. Continue using the applicable contract version and explicitly authored camera, timing, frame interval and delivery.
- The Blender runtime delta is the VE8.2 RNA-based sky selection and Blender 5.2 Action/compositor compatibility. The 40 runtime files and seven contracts are byte-identical to the authenticated RC1 baseline.
- No production camera/timeline ownership, provider registry, host skill, character binding, audio contract or visual provider changed during Stable promotion.
- A Stable TSAVSkill host still has the known separate line-ending integrity discrepancy described in `TSAVSKILL_INTEGRATION.md`.

Do not treat this guide as evidence of AGY discovery; its technical status remains not tested and deferred.
