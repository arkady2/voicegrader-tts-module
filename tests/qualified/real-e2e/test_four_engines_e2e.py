import hashlib
import io
import json
import os
import struct
import time
import wave
import zipfile

from pathlib import Path
from uuid import uuid4

import boto3
import httpx

from botocore.config import Config

OUT = Path("/evidence")
API = "http://rest:8080"

ENGINES = (
    "piper",
    "xtts",
    "chatterbox",
    "omnivoice",
)

BUCKET = os.environ["S3_BUCKET"]
PREFIX = os.environ["TTS_S3_PREFIX"]

CLIENT = httpx.Client(timeout=60)

S3 = boto3.client(
    "s3",
    endpoint_url=os.environ["S3_ENDPOINT"],
    aws_access_key_id=os.environ["S3_ACCESS_KEY"],
    aws_secret_access_key=os.environ["S3_SECRET_KEY"],
    region_name=os.environ["S3_REGION"],
    config=Config(
        signature_version="s3v4",
        s3={"addressing_style": "path"},
        connect_timeout=5,
        read_timeout=60,
        retries={"max_attempts": 2},
    ),
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save_json(name, data):
    (OUT / name).write_text(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False,
            default=str,
        ) + "\n",
        encoding="utf-8",
    )


def wait_for(url, seconds=600):
    deadline = time.monotonic() + seconds

    while time.monotonic() < deadline:
        try:
            r = CLIENT.get(url)

            if r.status_code == 200:
                print("PASS: ready", url, flush=True)
                return r

        except httpx.HTTPError:
            pass

        time.sleep(3)

    raise RuntimeError("Readiness timeout: " + url)


print("=== E01-E03: SERVICE READINESS ===", flush=True)

wait_for("http://minio:9000/minio/health/ready")

S3.create_bucket(Bucket=BUCKET)
S3.head_bucket(Bucket=BUCKET)

print("PASS: real MinIO bucket")

ports = {
    "piper": 8100,
    "xtts": 8100,
    "chatterbox": 8100,
    "omnivoice": 8000,
}

for engine in ENGINES:
    r = wait_for(
        f"http://{engine}:{ports[engine]}/health"
    )

    save_json(
        f"health-{engine}.json",
        r.json(),
    )

health = wait_for(API + "/health").json()

save_json("health-rest.json", health)

assert health["status"] == "ok", health
assert health["mode"] == "REAL_ONLY", health

assert set(health["configured_engines"]) == set(ENGINES)

cap = CLIENT.get(API + "/v1/capabilities")
cap.raise_for_status()
cap = cap.json()

save_json("capabilities.json", cap)

assert {
    e["id"] for e in cap["engines"]
} == set(ENGINES), cap

print("PASS: four configured real engines")

print("=== E04: SUBMIT REAL REST JOB ===", flush=True)

text = (
    "To jest rzeczywisty test syntezy mowy. "
    "System zapisuje nagranie oraz metadane "
    "w magazynie obiektowym."
)

request_id = "four-engine-e2e-" + uuid4().hex

payload = {
    "request_id": request_id,
    "language": "pl",
    "audio_format": "wav",
    "archive_format": "zip",
    "items": [
        {
            "item_id": f"real-{engine}-001",
            "engine": engine,
            "voice_id": (
                "pl_PL-gosia-medium"
                if engine == "piper"
                else "Arek"
            ),
            "text": text,
        }
        for engine in ENGINES
    ],
}

save_json("request.json", payload)

r = CLIENT.post(
    API + "/v1/jobs",
    json=payload,
)

assert r.status_code == 202, (
    r.status_code,
    r.text,
)

submitted = r.json()
save_json("submitted.json", submitted)

jid = submitted["job_id"]

print("JOB:", jid, flush=True)

deadline = time.monotonic() + 1800
history = []

while time.monotonic() < deadline:
    r = CLIENT.get(API + "/v1/jobs/" + jid)
    r.raise_for_status()

    status = r.json()
    history.append(status)

    save_json("job-history.json", history)
    save_json("job-status.json", status)

    print(
        "STATUS:",
        status["status"],
        "processed:",
        status.get("processed_items"),
        "successful:",
        status.get("successful_items"),
        "failed:",
        status.get("failed_items"),
        flush=True,
    )

    if status["status"] in {
        "completed",
        "completed_with_failures",
        "failed",
    }:
        break

    time.sleep(5)

else:
    raise RuntimeError("Job execution timeout")

if status["status"] != "completed":
    print("FAIL: incomplete real synthesis", status)

    diagnostic = CLIENT.get(
        API + "/v1/results/" + jid + "/archive"
    )

    (OUT / "partial-archive-response.bin").write_bytes(
        diagnostic.content
    )

    if diagnostic.status_code == 200:
        (OUT / "partial-archive.zip").write_bytes(
            diagnostic.content
        )

        with zipfile.ZipFile(
            io.BytesIO(diagnostic.content)
        ) as partial:
            save_json(
                "partial-manifest.json",
                json.loads(partial.read("manifest.json")),
            )

    partial_inventory = []

    for page in S3.get_paginator(
        "list_objects_v2"
    ).paginate(
        Bucket=BUCKET,
        Prefix=f"{PREFIX}/{jid}/",
    ):
        partial_inventory.extend(page.get("Contents", []))

    save_json("partial-s3-inventory.json", partial_inventory)

    for entry in partial_inventory:
        key = entry["Key"]
        obj = S3.get_object(Bucket=BUCKET, Key=key)
        data = obj["Body"].read()
        obj["Body"].close()

        relative = key.removeprefix(f"{PREFIX}/{jid}/")
        destination = OUT / "partial-s3" / relative

        destination.parent.mkdir(
            parents=True, exist_ok=True
        )
        destination.write_bytes(data)

    raise AssertionError(
        "Incomplete synthesis; diagnostic evidence preserved"
    )

assert status["status"] == "completed", status
assert status["total_items"] == 4, status
assert status["processed_items"] == 4, status
assert status["successful_items"] == 4, status
assert status["failed_items"] == 0, status

print("PASS: real job completed 4/4")

print("=== E05-E08: REST ARCHIVE AND AUDIO ===")

r = CLIENT.get(
    API + "/v1/results/" + jid + "/archive"
)

r.raise_for_status()

archive = r.content

assert len(archive) == status["byte_size"]
assert sha(archive) == status["sha256"]

(OUT / "archive.zip").write_bytes(archive)

audio_files = {}
metrics = {}
records = {}

with zipfile.ZipFile(io.BytesIO(archive)) as z:
    assert z.testzip() is None

    manifest = json.loads(
        z.read("manifest.json")
    )

    save_json("manifest.json", manifest)

    assert manifest["job_id"] == jid
    assert manifest["producer_mode"] == "REAL_ONLY"
    assert manifest["status"] == "completed"
    assert manifest["real_tts_succeeded"] == 4

    assert len(manifest["items"]) == 4

    expected_names = {"manifest.json"}

    for record in manifest["items"]:
        engine = record["engine"]

        assert engine in ENGINES
        assert engine not in records
        assert record["status"] == "success", record
        assert record["real_tts"] is True, record

        path = record["file"]
        expected_names.add(path)

        data = z.read(path)

        assert len(data) == record["bytes"]
        assert sha(data) == record["sha256"]

        with wave.open(io.BytesIO(data), "rb") as wav:
            assert wav.getnchannels() == 1
            assert wav.getsampwidth() == 2
            assert wav.getcomptype() == "NONE"
            assert wav.getnframes() > 0

            sample_rate = wav.getframerate()
            frames = wav.getnframes()
            duration = frames / sample_rate

            samples = wav.readframes(frames)

            peak = max(
                abs(value[0])
                for value in struct.iter_unpack(
                    "<h",
                    samples,
                )
            )

            assert peak > 0
            assert duration > 0.1

        m = record["generation_metrics"]

        if engine == "piper":
            assert m["gpu_used"] is False, m

        elif engine in {"xtts", "chatterbox"}:
            assert float(
                m["peak_cuda_allocated_mib"]
            ) > 0, m

        elif engine == "omnivoice":
            assert float(
                m["generation_time_sec"]
            ) > 0, m

        if engine == "piper":
            assert sample_rate == 22050

        assert int(m["sample_rate"]) == sample_rate

        metrics[engine] = {
            "generation_metrics": m,
            "duration_sec": duration,
            "sample_rate": sample_rate,
            "frames": frames,
            "peak_pcm16": peak,
            "bytes": len(data),
            "sha256": sha(data),
        }

        records[engine] = record
        audio_files[engine] = data

        (OUT / f"{engine}.wav").write_bytes(data)

        print(
            "PASS:",
            engine,
            f"duration={duration:.3f}s",
            f"sample_rate={sample_rate}",
            f"device_expected={'cpu' if engine == 'piper' else 'cuda'}",
            f"bytes={len(data)}",
            flush=True,
        )

    assert set(z.namelist()) == expected_names
    assert len(z.namelist()) == 5

assert set(records) == set(ENGINES)

save_json("generation-metrics.json", metrics)

print("PASS: archive CRC and SHA256")
print("PASS: four non-silent PCM16 WAV files")
print("PASS: XTTS and Chatterbox CUDA metrics; OmniVoice independent GPU verification pending")
print("PASS: CPU engine 1/1")

print("=== E09-E10: REAL MINIO VERIFICATION ===")

root = f"{PREFIX}/{jid}"

expected_keys = {
    f"{root}/archive.zip",
    f"{root}/manifest.json",
}

for engine, record in records.items():
    stem = Path(record["file"]).stem

    item_root = f"{root}/{engine}/{stem}"

    expected_keys.add(item_root + "/output.wav")
    expected_keys.add(item_root + "/metadata.json")

inventory = []

for page in S3.get_paginator(
    "list_objects_v2"
).paginate(
    Bucket=BUCKET,
    Prefix=root + "/",
):
    inventory.extend(page.get("Contents", []))

save_json("s3-inventory.json", inventory)

actual_keys = {
    obj["Key"] for obj in inventory
}

assert actual_keys == expected_keys, {
    "missing": sorted(expected_keys - actual_keys),
    "unexpected": sorted(actual_keys - expected_keys),
}

assert len(actual_keys) == 10

print("PASS: exactly 10 S3 objects")

objects = {}

for key in sorted(actual_keys):
    obj = S3.get_object(
        Bucket=BUCKET,
        Key=key,
    )

    data = obj["Body"].read()
    obj["Body"].close()

    assert len(data) == obj["ContentLength"]
    assert sha(data) == obj["Metadata"]["sha256"]

    objects[key] = data

    print("PASS: S3 GET SHA256", key)

assert objects[f"{root}/archive.zip"] == archive

(OUT / "s3-archive.zip").write_bytes(
    objects[f"{root}/archive.zip"]
)

s3_manifest = json.loads(
    objects[f"{root}/manifest.json"]
)

save_json("s3-manifest.json", s3_manifest)

storage = s3_manifest["storage"]

assert storage["backend"] == "s3"

original = {
    k: v
    for k, v in s3_manifest.items()
    if k != "storage"
}

assert original == manifest

archive_ref = storage["archive"]

assert archive_ref["sha256"] == sha(archive)
assert archive_ref["bytes"] == len(archive)

assert archive_ref["uri"] == (
    f"s3://{BUCKET}/{root}/archive.zip"
)

artifacts = {
    item["engine"]: item
    for item in storage["artifacts"]
}

assert len(storage["artifacts"]) == 4
assert set(artifacts) == set(ENGINES)

for engine, record in records.items():
    stem = Path(record["file"]).stem

    item_root = f"{root}/{engine}/{stem}"

    audio_key = item_root + "/output.wav"
    metadata_key = item_root + "/metadata.json"

    audio = objects[audio_key]
    metadata_bytes = objects[metadata_key]

    assert audio == audio_files[engine]

    metadata = json.loads(metadata_bytes)

    assert metadata["job_id"] == jid
    assert metadata["engine"] == engine
    assert metadata["item_id"] == record["item_id"]
    assert metadata["sha256"] == sha(audio)

    assert metadata["generation_metrics"] == (
        record["generation_metrics"]
    )

    assert metadata["audio_uri"] == (
        f"s3://{BUCKET}/{audio_key}"
    )

    artifact = artifacts[engine]

    assert artifact["item_id"] == record["item_id"]

    for field, key in (
        ("audio", audio_key),
        ("metadata", metadata_key),
    ):
        ref = artifact[field]
        data = objects[key]

        assert ref["uri"] == (
            f"s3://{BUCKET}/{key}"
        )

        assert ref["bytes"] == len(data)
        assert ref["sha256"] == sha(data)

    (OUT / f"s3-{engine}.wav").write_bytes(audio)

    (OUT / f"s3-{engine}-metadata.json").write_bytes(
        metadata_bytes
    )

    print("PASS: REST-S3 identity", engine)

print("PASS: REST-S3 ZIP identity")
print("PASS: manifest identity")
print("PASS: all storage references")

save_json(
    "RESULT.json",
    {
        "status": "PASS",
        "job_id": jid,
        "real_engines": 4,
        "gpu_engines_expected": 3,
        "gpu_engines_verified_by_rest_metrics": 2,
        "omnivoice_gpu_verification": "external_evidence_required",
        "cpu_engines": 1,
        "wav_files": 4,
        "s3_objects": 10,
        "archive_sha256": sha(archive),
        "metrics": metrics,
    },
)

print("=== FOUR-ENGINE FUNCTIONAL E2E: PASS ===")
