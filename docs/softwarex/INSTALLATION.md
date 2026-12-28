# Installation — S3-V1-RLHF

Authorized isolated Linux host; Git, Python 3, Docker Compose with gpus, !reset and !override; NVIDIA runtime for GPU engines.

    git clone https://github.com/MultimediaSystemsDepartment/VoiceGrader.git VoiceGrader
    git -C VoiceGrader checkout --detach e69d518d689671e10cfea1289e41836fa8ff7d4c
    git clone --branch release/s3-v1-rlhf https://github.com/arkady2/voicegrader-tts-module.git TTSCompare-s3
    export VG_ROOT="$(realpath VoiceGrader)"
    export TTS_ROOT="$(realpath TTSCompare-s3)"
    (cd "$TTS_ROOT" && sha256sum -c SHA256SUMS.s3-v1)
    python3 "$TTS_ROOT/tools/prepare_s3_assets.py" verify --assets-dir "$VG_ROOT/_data/tts"

Review model terms, supply authorized voice/transcript; see [assets](../../ASSETS-REQUIRED.md). Local qualified tags are not registry downloads. On another host the following recipe is not a qualified clean rebuild. Use new tags:

    RUN_ID="$(date +%s)-$$"
    export TTS_RLHF_PIPER_IMAGE="vg-piper:s3-local-$RUN_ID"
    docker build -f "$TTS_ROOT/engines/piper/Dockerfile.s3-v1" -t "$TTS_RLHF_PIPER_IMAGE" "$TTS_ROOT/engines/piper"
    export TTS_RLHF_XTTS_IMAGE="vg-xtts:s3-local-$RUN_ID"
    docker build -f "$TTS_ROOT/engines/xtts/Dockerfile.s3-v1" -t "$TTS_RLHF_XTTS_IMAGE" "$TTS_ROOT/engines/xtts"
    export TTS_RLHF_CHATTERBOX_IMAGE="vg-chatterbox:s3-local-$RUN_ID"
    docker build -f "$TTS_ROOT/engines/chatterbox/Dockerfile.s3-v1" -t "$TTS_RLHF_CHATTERBOX_IMAGE" "$TTS_ROOT/engines/chatterbox"
    export TTS_RLHF_OMNIVOICE_IMAGE="vg-omnivoice:s3-local-$RUN_ID"
    docker build -f "$TTS_ROOT/engines/omnivoice/Dockerfile.s3-v1" -t "$TTS_RLHF_OMNIVOICE_IMAGE" "$TTS_ROOT/engines/omnivoice"
    export TTS_RLHF_API_IMAGE="vg-api:s3-local-$RUN_ID"
    docker build -f "$TTS_ROOT/orchestration/rest/Dockerfile.s3-v1" -t "$TTS_RLHF_API_IMAGE" "$TTS_ROOT/orchestration/rest"
    export TTS_RLHF_MINIO_IMAGE="vg-minio:local-$RUN_ID"
    docker build -f "$TTS_ROOT/infrastructure/minio/Dockerfile" -t "$TTS_RLHF_MINIO_IMAGE" "$TTS_ROOT/infrastructure/minio"

Supply TTS_RLHF_S3_ACCESS_KEY and TTS_RLHF_S3_SECRET_KEY securely. Parent bridge token required. Validate without startup:

    docker compose --project-directory "$VG_ROOT" -f "$VG_ROOT/compose.yaml" -f "$TTS_ROOT/deployment/compose.rlhf-s3-v1.yaml" --profile tts-xtts --profile tts-chatterbox --profile tts-omnivoice config --quiet

Do not start or modify shared RLHF, training or ASR. Full parent deployment not verified.
