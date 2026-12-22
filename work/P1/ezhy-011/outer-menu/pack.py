"""Replace exactly the v4 Attached Shim slot and verify the result from disk."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "source" / "packer"))
import bootimg
import manifest


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, default=ROOT / "runtime.bin")
    parser.add_argument("--image", type=Path, default=ROOT / "ezhy-011-v4-huanmeng-menu.img")
    args = parser.parse_args()
    baseline_dir = ROOT.parent.parent / "ezhy-010"
    baseline = (baseline_dir / "ezhy-010-boot_a-v4.img").read_bytes()
    reference = json.loads((baseline_dir / "verified.json").read_text(encoding="utf-8"))
    assert digest(baseline) == reference["sha256"]
    boot = bootimg.parse(baseline)
    assert boot["version"] == 4 and boot["signature_size"] == 0
    layout = manifest.parse(boot["kernel"])
    assert [entry["name"] for entry in layout["entries"]] == [
        "Android", "macOS", "sheng-dtb", "initrd", "Attached Shim"
    ]
    shim = layout["entries"][-1]
    assert shim["offset"] == layout["shim_offset"] and shim["type_name"] == "Shim"
    start = boot["kernel_offset"] + shim["offset"]
    stop = start + shim["size"]
    assert stop <= boot["kernel_offset"] + boot["kernel_size"]
    assert digest(baseline[start:stop]) == reference["parts"]["Attached Shim"]
    runtime = args.runtime.read_bytes()
    assert len(runtime) == shim["size"] == 4 * 1024 * 1024
    assert runtime != baseline[start:stop]
    image = args.image
    with image.open("xb") as output:
        output.write(baseline[:start])
        output.write(runtime)
        output.write(baseline[stop:])

    candidate = image.read_bytes()
    assert candidate[:start] == baseline[:start]
    assert candidate[start:stop] == runtime
    assert candidate[stop:] == baseline[stop:]
    check = bootimg.parse(candidate)
    assert manifest.parse(check["kernel"]) == layout
    assert check["ramdisk"] == boot["ramdisk"]
    hashes = {}
    for entry in layout["entries"]:
        offset = entry["offset"]
        name = entry["name"]
        hashes[name] = digest(check["kernel"][offset:offset + entry["size"]])
        if name != "Attached Shim":
            assert hashes[name] == reference["parts"][name]
    report = {
        "image": image.name,
        "size": len(candidate),
        "sha256": digest(candidate),
        "baseline_sha256": reference["sha256"],
        "replaced_byte_range": [start, stop],
        "outside_range_identical": True,
        "manifest_identical": True,
        "default_entry": layout["default_entry"],
        "timeout_ms": layout["timeout_ms"],
        "parts": hashes,
    }
    image.with_suffix(".verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
