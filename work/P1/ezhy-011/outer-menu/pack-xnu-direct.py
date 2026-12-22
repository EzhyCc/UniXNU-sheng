"""Build the zero-countdown candidate from the verified focus image in WSL."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parent
BUILD = Path("/root/sheng/ezhy-010")
sys.path[:0] = [str(ROOT / "source/packer"), str(BUILD / "UniXNU/scripts")]
import bootimg
import manifest
from unixnu import ramdisk

TOOLS = (BUILD / "uefi-sheng",
         BUILD / "UniXNU/out/sheng/macos-27.3-26C5035r/sheng_macos/tree")
CONFIG = "::/EFI/UniXNU/unixnu.toml"
BASE = "d1d7e9b0cb790978351051fae104a0718e321aa0c96d1826cb65cfa32ec0578b"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    image = ROOT / "ezhy-011-v4-huanmeng-menu-xnu-direct.img"
    source = (ROOT / "ezhy-011-v4-huanmeng-menu-focus.img").read_bytes()
    assert sha(source) == BASE
    boot = bootimg.parse(source)
    assert boot["version"] == 4 and boot["signature_size"] == 0
    raw = boot["kernel"]
    layout = manifest.parse(raw)
    assert list(e["name"] for e in layout["entries"]) == [
        "Android", "macOS", "sheng-dtb", "initrd", "Attached Shim"
    ]
    assert layout["default_entry"] == 0 and layout["timeout_ms"] == 5000
    rd = layout["entries"][3]
    start = boot["kernel_offset"] + rd["offset"]
    stop = start + rd["size"]
    assert rd["type_name"] == "Blob" and rd["offset"] % (1 << 16) == 0
    old = source[start:stop]
    assert old.startswith(b"UNXNFAT1")
    with tempfile.TemporaryDirectory(prefix="ezhy011-direct-") as location:
        temp = Path(location)
        old_rd, old_fat = temp / "old.rd", temp / "old.fat"
        new_rd, new_fat = temp / "new.rd", temp / "new.fat"
        old_rd.write_bytes(old)
        ramdisk.decode(old_rd, old_fat, *TOOLS)
        config = subprocess.check_output(["mtype", "-i", str(old_fat), CONFIG])
        assert config.count(b"\ntimeout = 1\n") == 1
        changed = config.replace(b"\ntimeout = 1\n", b"\ntimeout = 0\n", 1)
        settings = tomllib.loads(changed.decode("utf-8"))
        assert settings["boot"] == {"timeout": 0, "default": "xnu"}
        xnu = next(entry for entry in settings["entry"] if entry["id"] == "xnu")
        assert xnu["type"] == "xnu" and "confirm" not in xnu and "data-reset" not in xnu["args"]
        fat = old_fat.read_bytes()
        # Anchor the same-size edit in the entire file, preserving the FAT metadata.
        assert fat.count(config) == 1
        new_fat.write_bytes(fat.replace(config, changed, 1))
        assert subprocess.check_output(["mtype", "-i", str(new_fat), CONFIG]) == changed
        ramdisk.encode(new_fat, new_rd, *TOOLS)
        payload = new_rd.read_bytes()
        print(f"UNXNFAT1 bytes: {len(old)} -> {len(payload)}", flush=True)
        # The UNXNFAT1 table controls decoding. The existing slot may include trailing padding.
        if len(payload) > len(old):
            raise ValueError(f"compressed initrd needs {len(payload)-len(old)} extra bytes")
        data = payload.ljust(len(old), b"\0")
        draft = temp / "candidate.img"
        with draft.open("wb") as output:
            output.write(source[:start])
            output.write(data)
            output.write(source[stop:])
        readback = draft.read_bytes()
        assert readback[:start] == source[:start] and readback[stop:] == source[stop:]
        assert manifest.parse(bootimg.parse(readback)["kernel"]) == layout
        new_rd.write_bytes(readback[start:stop])
        verification_fat = temp / "verified.fat"
        ramdisk.decode(new_rd, verification_fat, *TOOLS)
        decoded = verification_fat.read_bytes()
        offset = fat.index(config) + config.index(b"\ntimeout = 1\n") + len(b"\ntimeout = ")
        assert decoded[:offset] == fat[:offset] and decoded[offset + 1:] == fat[offset + 1:]
        assert (fat[offset], decoded[offset]) == (ord("1"), ord("0"))
        with image.open("xb") as output:
            output.write(readback)
        assert sha(image.read_bytes()) == sha(readback)
    report = {
        "image": image.name, "size": len(readback), "sha256": sha(readback),
        "base_sha256": BASE, "initrd_sha256": sha(data),
        "outer_manifest_identical": True, "bytes_outside_initrd_identical": True,
        "decoded_fat_changed_byte_offset": offset, "inner_boot": settings["boot"],
        "unchanged_parts": {
            entry["name"]: sha(raw[entry["offset"]:entry["offset"] + entry["size"]])
            for entry in layout["entries"] if entry["name"] != "initrd"
        },
    }
    result = json.dumps(report, indent=2) + "\n"
    image.with_suffix(".verification.json").write_text(result, encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
