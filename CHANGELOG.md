# Changelog

## 2.0.0 — SR-08

- Consolidated the accepted SR-07A native provider and SR-07B environmental
  dynamics in one self-contained release package.
- Added a typed scene-extension contract and attached validated dynamics
  during the existing native `OPEN` lifecycle.
- Made dynamics parameters part of the existing motion identity, preserving
  revision history, receipt-backed rendering, cache invalidation and resume.
- Consolidated capability declarations in `providers.json`; provider metadata
  points to that registry instead of duplicating capability lists.
- Kept canonical optical rendering unchanged and native-only routing fail-closed.
- Documented accepted aesthetic limitations, fixture-only weather tests,
  licensing uncertainty and untested external runtime interoperability.

## 1.1.0

- Preserved as a recoverable historical baseline. See the TSA release state
  and migration notes; it is not overwritten by this package.
