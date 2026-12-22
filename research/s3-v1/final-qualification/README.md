# TTSCompare S3-V1 Final Qualification

## Qualification status

- Six application and infrastructure images built from source.
- Four real TTS engines successfully executed through n8n and REST.
- Ten MinIO objects verified.
- REST, n8n and S3 archive binary equality verified.
- SHA256 integrity verified.
- OmniVoice custom reference transcript regression passed.
- Six qualified local release image tags promoted.
- Existing containers remained unchanged during qualification.

## Experimental environment

- GPU: NVIDIA H100, 96 GB.
- Piper: CPU execution.
- XTTS, Chatterbox and OmniVoice: GPU execution.
- Language: Polish.
- Object storage: locally built MinIO.
- S3 qualification prefix: a07.

## Observed performance

| Engine | Audio duration (s) | Generation (s) | RTF | Peak CUDA allocated (MiB) |
|---|---:|---:|---:|---:|
| piper | 6.373878 | 0.274334 | 0.043040 | N/A |
| xtts | 8.821333 | 2.723681 | 0.308761 | 2041.05 |
| chatterbox | 6.920000 | 15.510264 | 2.241368 | 3322.23 |
| omnivoice | 7.070000 | 1.036466 | 0.146601 | 2362.58 |

## OmniVoice reference conditioning

ASR initialization is explicitly disabled.
ASR loading and transcription methods are blocked.
The default reference transcript is associated with the default reference audio.
Custom reference audio requires an explicit nonblank transcript.
The CPU regression uses a substitute model to detect unexpected generation or ASR calls.
The real GPU execution contained no ASR-related runtime log entries.

## Scope and limitations

- Performance values describe a single observed qualification run.
- Generation time is not equivalent to total request latency.
- Peak CUDA allocated memory is not total device VRAM consumption.
- Clean source builds do not establish bitwise reproducibility.
- Historical ASR-enabled experiments remain separate from final qualification.
- Model downloads on a fresh external host were not qualified by this run.
- Application and model redistribution terms require separate review.
- Local image IDs are not registry distribution digests.
- No production deployment or registry publication is claimed.

## Evidence

See provenance.json and SHA256SUMS for artifact integrity.
Original raw evidence is preserved outside the source repository.
