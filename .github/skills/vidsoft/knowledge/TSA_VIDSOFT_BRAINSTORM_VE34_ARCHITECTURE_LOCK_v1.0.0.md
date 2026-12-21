# TSA Brainstorm — VIDSOFT parent–child visual engine architecture

- Decision ID: VIDSOFT-VE34-ARCH-LOCK-001
- Version: 1.0.0
- Date: 2026-12-18 (WIB)
- Architecture decision: APPROVED / LOCKED by user
- Implementation status: NOT_STARTED (VE3.4)
- Supersedes: Blender-centric interpretation of VE3.3 and prior direct jump to VE4.
- Scope: VIDSOFT only. TSAVSkill Modular v2.0.0 Stable remains separate and preserved.

## 1. Objective

Develop VIDSOFT into a reusable visual engine and visual authority for production agents, independent of any single rendering technology. Retain the approved optical identity and contextual environment intelligence without requiring a user-authored technical master prompt, pre-existing environment set, or forced HTML/Three.js output.

## 2. Explicit user decision — LOCKED

- VIDSOFT is the main visual skill; Blender is a subordinate implementation skill, not the main skill.
- The parent interprets the visual intent supplied by user/Story Bible or the production orchestrator and maps that intent to visual contracts and appropriate providers.
- TSAVSkill and /scene-production already provide production orchestration; VIDSOFT must not duplicate this responsibility.
- Using Blender, including generating native .blend files, is acceptable when selected as a backend.
- Preserve the visual aesthetics and established dot/optical identity. Do not force the engine to HTML or Three.js.
- Preserve user-specified layout, aspect ratio, duration, camera requirements and other explicit scene constraints. No global locked canvas or camera.
- Existing environment sets may be reused if appropriate, but are not mandatory user inputs; generate missing visual environment capabilities where supported.
- Context-aware environment behavior (e.g. snowfall, flowing water, seasonal and time-of-day lighting) belongs to reusable visual knowledge/contracts. Implementation per backend must be demonstrated, not assumed.

## 3. Authority boundary

| Component | Responsibility | Does not own |
|---|---|---|
| Pre-production / Story Bible | Story, shot intent, timeline requirements, cast, creative brief | Rendering implementation |
| /execution (EXVID) | Production execution according to its actual contracts | Canonical visual identity |
| /scene-production (TSAVSkill) | Scene orchestration, runtime selection and production integration | VIDSOFT-specific optical implementation |
| /buildcharacter | Character creation, rig, articulation and motion contracts | Entire environment aesthetics |
| /vidsoft | Visual intent mapping, visual knowledge/contracts, capability-aware backend selection within VIDSOFT, optical identity and visual validation | End-to-end film orchestration, arbitrary backend capabilities |
| Blender subskill of VIDSOFT | Native Blender construction/rendering, provider-specific implementation | Parent visual authority |

Interaction: scene-production selects or binds VIDSOFT as the visual engine; VIDSOFT selects an eligible internal visual provider only for its assigned visual scope. No silent fallback to another engine if a mandatory capability cannot be met. Explicit output contract governs the renderer; missing or unsupported capability must be reported.

## 4. Facts and existing evidence

- TSAVSkill Modular v2.0.0 Stable was accepted by the user following independent AGY/Copilot execution; the stable checkout is not independently reverified in this brainstorm.
- VE2 technical candidate: dimension-preserving optical adapter, 15 regression tests passed in VE3.3.
- VE3 and VE3.2: native winter proof assets preserved; visual parity and broader integration not certified.
- VE3.3: coastal autumn and alpine summer stills generated in Blender 4.3.2 from an empty scene, using common modules. Resolution preserved for 1152x648 and 768x960; no external raster image sources. Both native files reopened. Recipe tests: 8/8; archive manifest: 35/35.
- VE3.3 native.blend is generated output, not a prerequisite input. Its implementation imports bpy and is therefore Blender-specific.
- VE3.3 aesthetic acceptance pending; still images are not evidence of environment animation, arbitrary scene generalization or character integration.
- Immutable proof: VIDSOFT_VE33_Reusable_Environment_Proof.zip SHA256 c0f5020fee5127c80cab764948fd974d18ca1d4537d564fe0406bc173567b9cd.
- Preserve VE3.2 archive SHA256 fe045db1fe6482858c9e6dedf0ed1b896913512f0d66aaf08b28e5a8f4f0478c.
- Preserve VE2 optical reference SHA256 78278d01bfe229be7ba3c3452dc47b32f1a52d01247ce3349a668cd93e4f14de.

## 5. Target architecture (design; exact paths and IDs remain implementation decisions)

```text
VIDSOFT/
  SKILL.md                    # parent visual authority/routing
  knowledge/                  # backend-independent visual knowledge
    visual/ optical/ environment/ spatial/ motion/ lessons-learned/
  contracts/                  # visual, assets, spatial, motion, optical,
                              # environment, rendering, backend, validation
  core/
    optical/
    routing/
    validation/
  subskills/
    vidsoft-blender/          # candidate migration from VE3–VE3.3
    vidsoft-compositor/       # proposed reusable layer provider; historical proofs
    vidsoft-procedural/       # provisional; avoid overlap, justify before creation
  schemas/
  presets/
  evidence/
  TSA_STATE.md
  TSA_KNOWLEDGE.md
```

The three child names are proposed, not claims of installed/native-discoverable skills. In particular, procedural construction is not necessarily a distinct provider: it can be used by Blender or another backend. Only create that separate child if its renderer, capabilities and ownership warrant it. Nested storage alone does not prove native skill discovery in AGY/Copilot; packaging/discovery must be validated separately.

## 6. Brainstorm options and resolution

A. Blender-only VIDSOFT — rejected as parent architecture; retain its capabilities as a provider.
B. One new monolithic universal renderer — rejected at this stage; unnecessary risk and duplication of validated source.
C. Parent visual authority + capability-based backend routing + subordinate implementation skills — APPROVED.
D. Move visual ownership to scene-production — rejected; violates the separate visual-engine purpose.

## 7. VE3.4 execution plan — NEXT, not executed

### KEEP
- Existing VE0–VE3.3 archives/evidence, VE2 reference optics, prior accepted artistic baseline and TSAVSkill stable.
- Historical knowledge, origin and applicability of all reusable capabilities.

### MODIFY / CREATE
- Define parent SKILL.md, provider boundary and backend capability contract.
- Separate Blender-specific source/imports into a candidate child; migrate existing code rather than rebuilding.
- Define internal visual intent / scene recipe / provider selection interface. The internal schema is not mandatory user prompt syntax.
- Preserve optical stage as parent-owned, applicable backend-independently; preserve smooth and optical outputs.
- Establish explicit supported/unsupported capability reporting, output constraints, provenance and evidence status.
- Update TSA state/knowledge and migration map in new candidate; keep previous archives untouched.

### FORBIDDEN
- Modify TSAVSkill Stable or EXVID upstream.
- Replace native/optical rendering with a forced HTML implementation.
- Require .blend or raster clean plate by default; do not ban appropriate reuse.
- Hardcode all future prompts into fixed scene recipes.
- Duplicate story parsing, production timeline orchestration or character motion ownership.
- Claim generality, aesthetic approval, discovery or integration without evidence.
- Add new providers, dynamics or production features before parent-child boundary is established.

### VALIDATION GATE
1. Confirm parent source can import/plan without bpy or Blender being installed; selected Blender provider may require it.
2. Verify explicit provider selection, missing dependency and unsupported capability behavior; no silent fallback.
3. Regression-test preserved optical source hash and 15 VE2 adapter tests; maintain previous evidence archives.
4. Run existing recipe tests and a real Blender candidate smoke test from empty scene; verify output dimensions and no required .blend input.
5. Inspect parent/child authority documentation, declared capability coverage, exact discovery paths and limitations. Test native discovery on actual agents later if unavailable now.
6. Report changed files, tests, evidence, known limits, rollback and candidate status.

### STOP
Stop at VE3.4 candidate. Do not start VE4, integrate external skills, publish stable release or claim aesthetic lock without acceptance.

## 8. Revised roadmap

| Stage | Scope | Status |
|---|---|---|
| VE0 | Historical knowledge collection | Preserved |
| VE1 | Optical adapter proof | Technical proof |
| VE2 | Modular visual contract | Candidate preserved |
| VE3 / VE3.2 | Native environment and aesthetics | Technical proof preserved |
| VE3.3 | Reusable native construction | Technical PASS; aesthetic pending |
| VE3.4 | Parent-child authority and routing | Approved direction / NEXT |
| VE4 | Dynamic environment contract and implementation proof | Pending |
| VE5 | Character and motion binding | Pending |
| VE6 | Story Bible integration | Pending |
| VE7 | TSAVSkill and EXVID interoperability | Pending |
| VE8 | Independent agent validation | Pending |
| VE9 | Canonical stable release | Pending |

## 9. Governance

This is the user-approved architecture baseline, not an implementation or skill installation. New work must read this lock and current state first. Amend locked decisions only with user approval; record the reason, scope and evidence. Use REUSE → EXTEND → BUILD, targeted validation and explicit stop conditions. Keep previous proof artifacts immutable and distinguish design decisions from proven capabilities.
