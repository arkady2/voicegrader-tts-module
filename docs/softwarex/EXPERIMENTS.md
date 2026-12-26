# Experimental methodology

## Scope

Four real engines were evaluated through REST on the laboratory host. Piper used CPU; XTTS, Chatterbox and OmniVoice used an NVIDIA H100.

## Observed synthesis results

| Engine | Generation (s) | Audio (s) | RTF | Peak CUDA allocated (MiB) |
|---|---:|---:|---:|---:|
| piper | 0.143058 | 3.471383 | 0.041211 | CPU |
| xtts | 2.085307 | 5.888000 | 0.354162 | 2007.93 |
| chatterbox | 14.753398 | 3.200000 | 4.610437 | 3258.22 |
| omnivoice | 1.228822 | 3.300000 | 0.372370 | 2362.578613 |

RTF is generation duration divided by audio duration. Peak CUDA allocation is not total device memory usage.

The four-engine job completed successfully. WAV structure, ZIP integrity and SHA256 were verified.

## Regression and integration

REST regression covered invalid requests, idempotency, conflicts, job isolation, archive integrity and engine failure. Central REST and direct four-engine n8n integrations passed. The reusable REST regression was executed against actual REST and Piper services.

## Limitations

These are individual observations, not statistical benchmarks. Minimum hardware requirements, concurrent capacity, independent deployment and cross-platform performance remain unverified. Private recordings and model weights are excluded.

Structured source measurements: [manifest.json](../../research/rest-v1/manifest.json).
