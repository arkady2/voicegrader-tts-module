# REST-V1-RLHF

Corrected documentation, storage, authentication and reproducibility scope.

## Historical standalone documentation

# Changelog

## S3-V1

### Added

- Optional S3-compatible object storage publication.
- Local MinIO source build and deployment overlay.
- Portable REST and n8n deployment definitions.
- Pinned model revisions and asset integrity checks.
- Dependency constraints and runtime inventories.
- REST regression and integration test artifacts.
- Clean-build and real-synthesis qualification evidence.

### Changed

- REST publishes completed job artifacts to S3 when enabled.
- OmniVoice requires a matching reference transcript.
- Automatic ASR initialization and transcription are blocked.
- OmniVoice REST metadata includes request timing and
  peak CUDA allocation when reported by the engine.

### Preserved

- Original asynchronous REST endpoints.
- WAV and ZIP result formats.
- Four synthesis engines.
- Original standalone source history.
- Historical qualification evidence.

### Qualification

Six source-built release images were qualified.
Four real synthesis engines completed the final
n8n to REST to MinIO integration test.
Ten S3 objects were verified.
The custom-reference regression passed.

### Limitations

Independent external deployment and fresh-host model
acquisition have not been verified. Bitwise build
reproducibility has not been demonstrated.
Final licensing and public redistribution review
remain outstanding.

Parent VoiceGrader integration changes are documented
separately and have not been merged into this release.
