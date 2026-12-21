# Known limitations

- **Release status:** VIDSOFT 1.0.0 is Stable. This promotion did not expand the bounded runtime capability or establish general production readiness.
- **Blender versions:** only Blender 5.2.2 LTS is verified. All other versions are unverified.
- **AGY:** native skill discovery, its configured project-local path and reload/list commands were not tested. See `INSTALL.md`; no AGY pass is claimed.
- **Host integrity:** the tested TSAVSkill 2.0.0 Stable host had matching pinned routing contracts but a full manifest result of `FAIL_LINE_ENDINGS`: five known CRLF-only mismatches among 39 files. This is not a full host-package integrity pass.
- **Visual scope:** only the registered Blender provider and bounded environment profiles/effect combinations are available. No arbitrary environment synthesis, physically based fluid simulation, unlimited weather duration, or cross-profile guarantees.
- **Production authority:** camera, timeline, shot lifecycle and assembly remain production/host owned. VIDSOFT is not a film orchestrator or a native `/scene-production` executor.
- **Unbound capabilities:** character integration, interactive camera, shared spatial runtime, audio, subtitles, and full execution lifecycle are not implemented by this route.
- **Temporal quality:** `stable_preview` is not temporal denoising or proof of zero flicker. The VE8.3 video was checked for decoded frame uniqueness and source-frame parity, not certified for every aesthetic property.
- **Acceptance:** the user accepted the VE8.3 visual result and Copilot independent production. This is bounded acceptance, not a claim of photographic parity or universal capability.
- **NISHITA:** Blender 5.2.2 does not expose the `NISHITA` sky enum. The supported `MULTIPLE_SCATTERING` fallback is used; the NISHITA-preferred branch was not exercised on this runtime.
- **Historical archive:** the incoming VE8.2 ZIP's embedded 0.7.0-candidate manifest did not match the ZIP inventory and had two changed runtime hashes. This RC regenerates a complete manifest for the actual release package; see `RELEASE_VALIDATION.md`.
