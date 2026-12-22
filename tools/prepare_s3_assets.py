#!/usr/bin/env python3
"""Verify or explicitly fetch model assets using committed model locks."""

import argparse
import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ["piper", "xtts", "chatterbox", "omnivoice"]


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_file(path, entry):
    if not path.is_file():
        raise FileNotFoundError(path)

    if path.stat().st_size != entry["bytes"]:
        raise RuntimeError(f"Incorrect size: {path}")

    if digest(path) != entry["sha256"]:
        raise RuntimeError(f"Incorrect SHA256: {path}")


def install_verified(source, target, entry):
    verify_file(source, entry)

    if target.exists():
        verify_file(target, entry)
        return

    target.parent.mkdir(parents=True, exist_ok=True)

    fd, temporary = tempfile.mkstemp(
        prefix=".model-", dir=target.parent
    )
    os.close(fd)

    temporary = Path(temporary)

    try:
        shutil.copyfile(source, temporary)
        verify_file(temporary, entry)
        os.link(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("action", choices=["verify", "fetch"])

    parser.add_argument(
        "--models", nargs="+",
        choices=MODELS, default=list(MODELS)
    )

    parser.add_argument(
        "--assets-dir", type=Path,
        default=ROOT / "assets"
    )

    parser.add_argument(
        "--manifest-dir", type=Path,
        default=ROOT / "models"
    )

    parser.add_argument("--hf-dir", type=Path)
    parser.add_argument("--piper-dir", type=Path)
    parser.add_argument("--xtts-dir", type=Path)

    parser.add_argument(
        "--xtts-terms-reviewed", action="store_true"
    )

    args = parser.parse_args()

    assets = args.assets_dir
    hf = args.hf_dir or Path(
        os.environ.get("TTS_HF_DIR", str(assets / "hf"))
    )
    piper = args.piper_dir or Path(
        os.environ.get(
            "TTS_PIPER_DIR", str(assets / "models/piper")
        )
    )
    xtts = args.xtts_dir or Path(
        os.environ.get(
            "TTS_XTTS_DIR", str(assets / "models/xtts_v2")
        )
    )

    locks = json.loads(
        (args.manifest_dir / "models-and-runtime.json").read_text()
    )["models"]


    for model in args.models:
        lock = locks[model]
        repo = lock["repository"]
        revision = lock["revision"]

        if not re.fullmatch(r"[a-f0-9]{40}", revision):
            raise RuntimeError(f"Unpinned revision: {model}")

        entries = [
            (entry.get("name") or entry["path"], entry)
            for entry in lock["files"]
        ]

        for name, entry in entries:
            p = Path(name)
            if p.is_absolute() or ".." in p.parts:
                raise RuntimeError(f"Unsafe manifest path: {name}")

        if model == "piper":
            target = piper
        elif model == "xtts":
            target = xtts
        else:
            target = (
                hf / "hub"
                / ("models--" + repo.replace("/", "--"))
                / "snapshots" / revision
            )

        if args.action == "fetch":
            if model == "xtts" and not args.xtts_terms_reviewed:
                raise RuntimeError(
                    "Review XTTS terms before fetching. "
                    "Explicit operator approval is required."
                )

            from huggingface_hub import hf_hub_download

            for name, entry in entries:
                destination = target / name

                if destination.exists():
                    verify_file(destination, entry)
                    continue

                remote = name

                if model == "piper":
                    remote = "pl/pl_PL/gosia/medium/" + name

                downloaded = Path(hf_hub_download(
                    repo_id=repo,
                    revision=revision,
                    filename=remote,
                    cache_dir=str(hf / "hub")
                ))

                verify_file(downloaded, entry)

                if model in ("xtts", "piper"):
                    install_verified(
                        downloaded, destination, entry
                    )

        for name, entry in entries:
            verify_file(target / name, entry)

        print(
            f"PASS: {model} | {repo}@{revision} | "
            f"{len(entries)} files | SHA256 verified",
            flush=True
        )


if __name__ == "__main__":
    main()
