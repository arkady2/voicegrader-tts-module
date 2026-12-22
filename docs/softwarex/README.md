# SoftwareX release documentation

- [Portable deployment](../../deployment/S3-V1-PORTABLE.md)
- [Experimental methodology](EXPERIMENTS.md)
- [REST and S3](REST-S3.md)
- [n8n integration](N8N.md)
- [Qualified tests](../../tests/qualified/README.md)
- [Model provenance](../../models/models-and-runtime.json)
- [Runtime dependencies](../../models/s3-v1-runtime-observed.json)
- [Research provenance](../../research/s3-v1/provenance.json)

The S3-V1 implementation has passed technical qualification on the qualification host. Six locally built and qualified release images are available.

Clean source builds, real portable synthesis, n8n integration and reference transcript regression have passed. Fresh-host model acquisition, independent external deployment, bitwise build reproducibility and final licensing review remain unverified. See [final qualification](../../research/s3-v1/final-qualification/README.md).

No public release is implied.

### OmniVoice reference conditioning

OmniVoice uses a reference recording and its matching transcript supplied at startup. The default transcript is mounted at `/voices/Arek.ref.txt`. The host path can be configured using `TTS_REFERENCE_TEXT`. Automatic transcription and ASR model loading are disabled. No Whisper weights are required or downloaded. Custom reference recordings require their own matching transcript.
