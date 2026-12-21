# VE3.4 backend contract
- Provider selection is internal to the visual engine; host owns overall scene runtime and timing.
- Registry is core/providers.json. A provider must explicitly claim each mandatory capability and recipe support; named unavailable or unsupported provider blocks, never falls back.
- Job fields: optional provider ID; unique requires list; provider-specific recipe object; output object (artifact, exact size, optical_mode, pitch). These are agent-authored structured inputs, not an NLP parser or user prompt format.
- Plan checks bundled registry, pure-Python child validator, output equality, and executable discovery. PLANNED is not runtime success or version certification.
- Candidate scope: native still only. Host interaction, timeline, characters, weather motion, video generation and audio/subtitles are unbound. Legacy VE2 frame sequence encoding remains independent.
- Backend produces RGB smooth.png, native.blend and source_evidence.json; parent validates dimensions, source evidence and calls preserved optical adapter. The static .blend camera is not a global camera lock or production interactive runtime.
- Explicit output type and dimensions are never silently changed. Failures preserve logs if a destination was created, and do not certify partially generated results.
- Root runtime/ is the preserved parent optics/VE2 declaration audit path, not a child. The previous declaration registry is historical; core/providers.json controls this candidate.
- Native skill discovery, actual external contracts and independent agent behavior remain separate validation gates.

## VE4A amendment
For video only, job adds timing {fps,frames} and effects mapping; exact effect names must also occur in requires. Registered video entrypoint is provider_motion.py, returns native source, frame folder, evidence and log. Parent applies video_delivery.finalize and immutable runtime/video.py. Still routing remains unchanged. No host timeline ownership or camera interaction claimed.
