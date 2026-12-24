# Known limitations — VIDSOFT 2.0.0

- SR-07B environmental motion is functionally accepted with known aesthetic
  limitations. No additional visual enhancement or historical-parity claim is
  part of this release.
- The provider is a native raster/2.5D layered renderer. It does not provide
  arbitrary 3D geometry, unrestricted environment generation or physical
  fluid/weather simulation.
- Rainfall and snowfall were validated only in bounded effect fixtures. They
  are not normal production capabilities in the v2.0.0 registry.
- Vegetation visual response beyond the accepted leaf/particle behavior is
  **NOT_TESTED**.
- External TSAVSkill and EXVIDSkill runtime interoperability is **NOT_TESTED**.
- Blender provider SR-05 is **DEFERRED**. No Blender runtime is shipped or
  probed by the native route.
- The two lake-village photographs' Flickr source pages displayed CC BY 2.0
  when checked on 2026-12-24. Attribution, source links, license links and
  derivative changes are documented in
  `examples/lake-village/assets/ASSET_PROVENANCE.md`. Repository code license
  remains unspecified.
- Current rendering throughput is limited. The bounded two-frame SR-08 CLI
  proof at 1296x1368 took about 7.7 seconds total on the current machine
  (about 3.85 seconds/frame); this is a single local measurement, not a
  general benchmark or a 30 FPS real-time claim.
- SR-04 optimization candidates were not adopted: fast optics with up to
  1/255 deviation, static water-buffer reuse without measured benefit,
  continuous FFmpeg encoding without meaningful timing gain and with higher
  peak RSS, and multiprocessing without demonstrated efficiency.
- The release reuses accepted SR-07A/SR-07B video evidence. SR-08 did not
  repeat a full production render or certify newly rendered visual output.
