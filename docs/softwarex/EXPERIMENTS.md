# Current experiments

S3-V1-RLHF: four real jobs through the unchanged RLHF LocalProvider; 16 S3 objects verified. Parent Compose merge verified. Full live parent deployment, fresh-host asset acquisition and clean full-source integration rebuild NOT verified. License review deferred.

| Engine | Generation s | WAV s | RTF | Peak CUDA MiB |
|---|---:|---:|---:|---:|
| piper | 0.144500 | 4.063492 | 0.035561 | not reported |
| xtts | 1.635315 | 4.266667 | 0.383277 | 2001.36 |
| chatterbox | 14.587517 | 4.440000 | 3.285477 | 3277.99 |
| omnivoice | 1.025398 | 4.140000 | 0.247681 | 2362.578613 |

Piper CPU; other engines H100. RTF is generation/audio duration, not job latency. Both variants: 121 GPU samples, peak VRAM 10266 MiB, utilization 76%, no foreign processes sampled. Single observations, not a statistical benchmark. [Evidence](../../research/rlhf-compat/qualification.json).

## Historical standalone documentation

# Experimental methodology

## Scope and environment

TTSCompare integrates Piper, XTTS, Chatterbox and OmniVoice through an asynchronous REST interface with optional S3 publication.

A04 used an NVIDIA H100. Piper performed CPU synthesis; the remaining three engines performed GPU synthesis.

## A04: actual synthesis

Four engines successfully generated audio. Verification covered WAV structure, archive integrity, SHA256, REST and S3 binary equality, generation duration, audio duration and GPU attribution.

Real-time factor is generation duration divided by generated audio duration.

The original structured measurements are preserved in research/s3-v1/a04.

These are individual experimental observations, not statistical performance guarantees.

## A05: regression

Eleven scenarios covered disabled and enabled S3, unavailable storage, invalid credentials, missing buckets, false completion prevention, idempotency, job isolation, engine failure, binary integrity and REST compatibility.

Actual REST and MinIO services were used with stored audio fixtures. No new GPU synthesis was performed.

## A06: workflow integration

R4 verified five n8n integration scenarios.

R6 verified the unchanged laboratory workflow against controlled HTTP endpoints using previously generated WAV files.

R8 verified two independent executions of the portable workflow, distinct request and job identifiers, eight S3 objects and preservation of previous results.

These experiments used stored audio fixtures.

## A07: portable release

A02 verified eight Compose configurations and 38 model files across five model groups.

A03 preserves original test programs and selected structured evidence.

Clean source builds of six images and actual portable end-to-end synthesis passed on the qualification host. The final run verified four real TTS engines, ten MinIO objects and REST, n8n and S3 archive equality. See [final qualification](../../research/s3-v1/final-qualification/README.md). Historical experiments remain separate from this final run.

## Limitations

Minimum GPU memory, statistical variability, concurrent capacity and cross-platform performance have not been established.

The observed dependency inventory is not a complete transitive or wheel-hash lock.

Raw experimental evidence remains in external evidence storage. Selected repository evidence has SHA256 provenance and may contain sanitized metadata.

Private recordings and model weights are excluded.
