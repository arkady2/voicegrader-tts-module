# OmniVoice no-ASR qualification

These records supersede the earlier OmniVoice runtime configuration
that included automatic speech recognition.

Historical experiment records remain unchanged.

The E2 measurement used a warm OmniVoice model, 16 generation steps,
an NVIDIA H100 GPU, and a preconfigured reference transcript.

CUDA peak allocated memory is a PyTorch allocator metric,
not total device memory consumption.

The recorded measurements are individual observations,
not a statistically validated performance benchmark.

The R3 and R4 direct tests used 32 generation steps.
Their timings must not be directly compared with E2 as a controlled
cold-versus-warm experiment.

Clean image builds and final n8n release qualification remain pending.
