import ast
import json
import hashlib
from pathlib import Path

R = Path(__file__).resolve().parents[1]

for manifest, field in [
    ("tests/qualified/manifest.json", "sha256"),
    ("research/s3-v1/provenance.json", "published_candidate_sha256")
]:
    for entry in json.loads((R / manifest).read_text()):
        p = R / entry["file"]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == entry[field], p
        if p.suffix == ".py":
            ast.parse(p.read_bytes())
        elif p.suffix == ".json":
            json.loads(p.read_bytes())
        print("PASS:", entry["file"])

print("STATIC VERIFICATION PASS")


# Final qualification package integrity
def verify_final_qualification_packages():
    import hashlib
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]

    for name in ("no-asr-qualification", "final-qualification"):
        folder = root / "research" / "s3-v1" / name
        manifest = folder / "SHA256SUMS"
        assert manifest.is_file(), str(manifest)

        verified = set()

        for line in manifest.read_text().splitlines():
            if not line.strip():
                continue

            expected, filename = line.split(maxsplit=1)
            filename = filename.strip().lstrip("*")
            path = (folder / filename).resolve()

            assert path.is_relative_to(folder.resolve()), filename
            assert path.is_file(), filename
            assert path not in verified, filename

            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            assert actual == expected, filename

            if path.suffix == ".json":
                json.loads(path.read_text())
            elif path.suffix == ".py":
                compile(path.read_text(), str(path), "exec")

            verified.add(path)
            print("PASS:", path.relative_to(root))

        actual_files = {
            p.resolve() for p in folder.rglob("*")
            if p.is_file() and p != manifest
        }

        assert verified == actual_files, name + " incomplete manifest"

    print("FINAL QUALIFICATION INTEGRITY PASS")


if __name__ == "__main__":
    verify_final_qualification_packages()
