"""Optional S3-compatible storage for REST synthesis results."""

import hashlib
import json
import os
import re
from pathlib import Path


class S3StorageError(RuntimeError):
    """S3 publication failed."""


def enabled():
    return os.getenv(
        "TTS_S3_ENABLED", "false"
    ).strip().lower() in {"1", "true", "yes", "on"}


def publish_job(job_id, manifest, files, archive_path):
    if not enabled():
        return None

    try:
        return _publish_job(
            job_id, manifest, files, archive_path
        )
    except Exception as exc:
        raise S3StorageError(
            "S3 job publication failed"
        ) from exc


def _publish_job(job_id, manifest, files, archive_path):
    import boto3
    from botocore.config import Config

    endpoint = os.environ["S3_ENDPOINT"]
    bucket = os.environ["S3_BUCKET"]
    access_key = os.environ["S3_ACCESS_KEY"]
    secret_key = os.environ["S3_SECRET_KEY"]

    if not all(
        (endpoint, bucket, access_key, secret_key)
    ):
        raise ValueError("Incomplete S3 configuration")

    prefix = os.getenv(
        "TTS_S3_PREFIX", "tts/jobs"
    ).strip("/")

    if not re.fullmatch(r"[A-Za-z0-9_-]+", job_id):
        raise ValueError("Invalid job identifier")

    root = f"{prefix}/{job_id}" if prefix else job_id

    client = boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=os.getenv("S3_REGION", "us-east-1"),
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            connect_timeout=5,
            read_timeout=60,
            retries={
                "mode": "standard",
                "max_attempts": 2
            }
        )
    )

    client.head_bucket(Bucket=bucket)

    def put(key, data, content_type):
        digest = hashlib.sha256(data).hexdigest()

        client.put_object(
            Bucket=bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
            Metadata={"sha256": digest}
        )

        head = client.head_object(
            Bucket=bucket,
            Key=key
        )

        if head["ContentLength"] != len(data):
            raise IOError("S3 object size mismatch")

        if head.get("Metadata", {}).get("sha256") != digest:
            raise IOError("S3 object metadata mismatch")

        return {
            "uri": f"s3://{bucket}/{key}",
            "bytes": len(data),
            "sha256": digest
        }

    def put_json(key, payload):
        return put(
            key,
            json.dumps(
                payload,
                ensure_ascii=False,
                indent=2
            ).encode("utf-8"),
            "application/json"
        )

    published = []

    for record in manifest["items"]:
        if record["status"] != "success":
            continue

        engine = record["engine"]

        if engine not in {
            "xtts", "chatterbox", "piper", "omnivoice"
        }:
            raise ValueError("Unexpected engine")

        filename = record["file"]
        stem = Path(filename).stem

        if not re.fullmatch(r"file-[0-9]{6}", stem):
            raise ValueError("Unexpected audio filename")

        audio = files[filename]

        if hashlib.sha256(audio).hexdigest() != record["sha256"]:
            raise ValueError("Source audio checksum mismatch")

        item_root = f"{root}/{engine}/{stem}"

        audio_object = put(
            f"{item_root}/output.wav",
            audio,
            "audio/wav"
        )

        metadata = dict(record)
        metadata["job_id"] = job_id
        metadata["audio_uri"] = audio_object["uri"]

        metadata_object = put_json(
            f"{item_root}/metadata.json",
            metadata
        )

        published.append({
            "item_id": record["item_id"],
            "engine": engine,
            "audio": audio_object,
            "metadata": metadata_object
        })

    archive_object = put(
        f"{root}/archive.zip",
        Path(archive_path).read_bytes(),
        "application/zip"
    )

    storage_manifest = dict(manifest)
    storage_manifest["storage"] = {
        "backend": "s3",
        "archive": archive_object,
        "artifacts": published
    }

    return put_json(
        f"{root}/manifest.json",
        storage_manifest
    )
