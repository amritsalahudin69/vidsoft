# TSA VIDSOFT SR-09 Reconciliation Report

**Status:** COMPLETE — local release commit only
**Release:** VIDSOFT v2.0.0
**Branch:** `release/v2.0.0`

## Reconciliation

The active repository tree was reconciled to the accepted v2.0.0 package rather than layering v2 source over the v1.1.0 tree. The release contains the project-local `/vidsoft` and `/vidsoftnative` skills, shared `vidsoft/` core, `vidsoftrouting/`, tests, examples, and release documentation. The v1.1.0 baseline remains recoverable from branch `recovery/v1.1.0-pre-sr09`, which points to `ba6098a45739ed39869dc097634e58a9abee7a97`, and from the verified external recovery archive.

Root `.gitattributes` uses `* -text whitespace=cr-at-eol` so manifest-protected payload bytes are not normalized by Git while CRLF line endings do not cause false `diff --check` failures. The canonical optical source remains byte-identical with SHA-256 `78278d01bfe229be7ba3c3452dc47b32f1a52d01247ce3349a668cd93e4f14de`.

## Recovery and cleanup

- Recovery archive: `C:\Users\HWI-ADMIN\Downloads\VIDSOFT_SR09_recovery_20261224.zip`
- Recovery archive SHA-256: `6979a2288d09362f095608e633f5897492730c08e2f7fbcc9e2b138053a0256a`
- Archive inventory: 2,396 payload files, 2,938,426,740 bytes; every archived payload was checked against its recorded SHA-256.
- Removed the candidate tree after backup verification: 2,216 files, approximately 2.91 GB. Removed the empty remaining `candidates` directory as well.
- Removed the old SR-08 validation directory, SR-09 staging directory, Windows fresh-clone directory, and test-generated `__pycache__` directories. No WSL temporary clone remained at cleanup.
- The prior `.tsa/project.json` worktree modification was not staged or included.

## Release artifact

- ZIP: `C:\Users\HWI-ADMIN\Downloads\VIDSOFT_v2.0.0.zip`
- SHA-256: `fd1a10b989d061222509984dfd5073f59306de35e187fafa51fb97dff85b0640`
- The ZIP sidecar matched; archive CRC/inventory check passed with 52 entries, including 51 manifest-protected payload entries.

## Validation evidence

- All 51 manifest-protected payload hashes matched in the release tree and in fresh clones.
- Fresh Windows clone with `core.autocrlf=true`: byte/hash checks, canonical optics hash, 13 tests, native routing, and discovery of both project-local skills passed.
- Fresh WSL clone with `core.autocrlf=input`: byte/hash checks, canonical optics hash, 13 tests, native routing, and `git diff --check` passed.
- Normal native routing and supported execution/evaluation passed; native-path checks recorded zero Blender probing and invocation.
- Staged `git diff --check` passed. Release ZIP checksum and CRC/inventory checks passed.
- No Blender execution or full production render was performed.

## Publication and stop boundary

The two bundled Flickr photo sources were checked on 2026-12-24; their pages displayed CC BY 2.0. Attribution and derivative changes are documented in `examples/lake-village/assets/ASSET_PROVENANCE.md`. The repository's code license remains unspecified; assigning one requires the owner's decision and is a blocker for public source publication. No GitHub publication is authorized by this task.

No TSAVSkill or EXVIDSkill files were modified. Do not merge, tag, or push this release branch as part of SR-09. The final local commit is the tip of `release/v2.0.0`; its commit hash is reported separately after creation.
