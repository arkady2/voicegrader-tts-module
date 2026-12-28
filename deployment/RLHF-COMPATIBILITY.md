# VoiceGrader RLHF integration — S3-V1

Target parent commit: e69d518d689671e10cfea1289e41836fa8ff7d4c.

This is a separate integration release. The original S3-V1 release is unchanged.

## Verified scope

- The original, unchanged RLHF LocalProvider completed four real TTS jobs (Piper, XTTS, Chatterbox and OmniVoice) with authentication, voice provenance and WAV/ZIP checksum validation.
- The isolated S3 test verified four objects per job, 16 objects in total, on real MinIO.
- A03 compared all changed Python application files with the qualified derived images and validated the merged parent Compose configuration. The rlhf, training and asr service definitions are unchanged.
- The full parent deployment has not been started or tested.
- Fresh-host model acquisition and a clean full-source rebuild of these integration candidates have not been qualified.
- Historical evidence describes the original release and is retained unchanged.
- Licensing review remains deferred. Private recordings, model weights, raw runtime logs and credentials are not distributed.

## Deployment interface

In the parent deployment the local provider must remain http://tts-api:8080.

The override preserves the parent's shared bridge_auth volume and VOICEGRADER_BRIDGE_TOKEN_FILE at /run/voicegrader-bridge/token.

The API returns relative archive URLs. The provider does not implement the separate legacy /api/v1/tts/jobs API.

The qualified overlay is deployment/compose.rlhf-s3-v1.yaml.

Use it with the original VoiceGrader compose.yaml, from the pinned parent commit, not with the standalone TTSCompare compose file.

Example configuration validation (no service start):

    docker compose --project-directory "$VG_ROOT" -f "$VG_ROOT/compose.yaml" -f "$TTS_ROOT/deployment/compose.rlhf-s3-v1.yaml" --profile tts-xtts --profile tts-chatterbox --profile tts-omnivoice config --quiet

Set VG_ROOT to the checked-out VoiceGrader repository and TTS_ROOT to this integration repository.

Install model assets in the parent _data/tts layout shown in the overlay.

The parent OmniVoice transcript must be /voices/Arek.txt and must match its authorized /voices/Arek.wav recording.

The mounted HF cache must contain the pinned OmniVoice snapshot. No automatic ASR transcription is used.

The overlay uses qualified local image tags by default; they are not published registry images.

Override TTS_RLHF_PIPER_IMAGE, TTS_RLHF_XTTS_IMAGE, TTS_RLHF_CHATTERBOX_IMAGE, TTS_RLHF_OMNIVOICE_IMAGE and TTS_RLHF_API_IMAGE with the corresponding locally available integration images if their tags differ.

The TTS services have no automatic build or pull.

On another host, build source images under distinct tags and independently qualify them before production use.

Do not overwrite existing release image tags. The parent GPU policy must be reviewed by the operator.

For S3, provide TTS_RLHF_S3_ACCESS_KEY and TTS_RLHF_S3_SECRET_KEY through a secure local environment; optional TTS_RLHF_S3_BUCKET and TTS_RLHF_S3_PREFIX select the storage namespace. The MinIO service uses TTS_RLHF_MINIO_IMAGE. Do not place real credentials in Git.

Never apply this overlay to a running shared environment without operator approval.

Do not restart or modify the existing RLHF/ASR/training workloads merely to validate configuration.

The qualified scope is isolated real client E2E and static parent Compose validation, not live parent deployment.

See [installation](../docs/softwarex/INSTALLATION.md). Never log resolved secrets.
