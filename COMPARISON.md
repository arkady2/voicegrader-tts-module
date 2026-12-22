# Three-way source comparison

## Compared versions

| Version | Repository | Commit |
|---|---|---|
| V0 | arkady2/voicegrader-tts-module | 9ec5a96c98cc6ef41e1f5d302e339a92c6ed5f87 |
| VG | MultimediaSystemsDepartment/VoiceGrader, tts/ | e69d518d689671e10cfea1289e41836fa8ff7d4c |
| V1 | Standalone S3-V1 release | Local qualified source tree |

## File-level comparison

| Metric | V0 | VG | V1 |
|---|---:|---:|---:|
| Total module files | 40 | 40 | 120 |
| Unchanged original files | 40 | 28 | 36 |
| Modified original files | 0 | 12 | 4 |
| Added files | 0 | 0 | 80 |
| Removed original files | 0 | 0 | 0 |

VG and V1 share 27 identical files. Nine original files
were changed only in VG, one only in V1, and three
were modified independently in both versions.

The 80 V1 additions include deployment definitions,
dependency constraints, object storage integration,
workflow definitions, verification tools, tests,
documentation and qualification evidence.

These counts describe the source inventory before
release comparison documents were added.

## Scope of coordinator changes

- Bearer-token authentication for REST.
- Explicit SQLite connection lifecycle management.
- Engine asset readiness and cached capabilities.
- Actual voice confirmation and reference checksums.
- Explicit XTTS model-terms acceptance checks.
- Parent-specific model asset paths.
- Integration-specific documentation.

## Scope of S3-V1 changes

- Optional centralized S3 publication through REST.
- Local MinIO deployment and initialization.
- Portable n8n REST workflow.
- Source-built container images.
- Explicit OmniVoice reference transcript handling.
- Runtime ASR prevention in OmniVoice.
- Additional generation and CUDA allocation metrics.
- Qualification tests and research evidence.

## Integration decision

The qualified standalone implementation is preserved.
Coordinator changes have not been merged automatically.
The parent application frontend remains outside the
standalone TTS module scope.
