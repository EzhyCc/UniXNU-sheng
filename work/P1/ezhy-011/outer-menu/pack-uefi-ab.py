"""Offline A/B: keep the dual-boot path and transplant only bf25's UEFI FD."""
import hashlib
import json
from pathlib import Path
import sys
import zlib

out = Path(__file__).resolve().parent
sys.path.insert(0, str(out / "source/packer"))
import bootimg
import manifest

def sha(data):
    return hashlib.sha256(data).hexdigest()

base = (out / "ezhy-011-v4-huanmeng-menu-xnu-direct.img").read_bytes()
donor = (out.parent / "cards/ezhy-011-bf25d70f535b-offline.img").read_bytes()
assert sha(base) == "f155bbb872dd47eef0406f26b42823b8ba4be48061b8bcdb3bf8c3d9c1eb5009"
assert sha(donor) == "bf25d70f535b6c97e7297b695fd2e9148b49c03b2b89f1f8c764fa37d032e8df"
donor_boot = bootimg.parse(donor)
decompressor = zlib.decompressobj(31)
donor_body = decompressor.decompress(donor_boot["kernel"])
assert decompressor.eof and donor_body[3146064:3146072] == b"UNXNFAT1"
donor_fd = donor_body[336:3146064]
assert len(donor_fd) == 3145728 and donor_fd[40:44] == b"_FVH"
assert sha(donor_fd) == "da7704c575d4b29d85ceecc2c0ab15a2c9d48ef955d96daf5f0a976659c24962"

boot = bootimg.parse(base)
layout = manifest.parse(boot["kernel"])
assert boot["version"] == 4 and boot["signature_size"] == 0
entry = next(e for e in layout["entries"] if e["name"] == "macOS")
assert entry["size"] == 3146064
start = boot["kernel_offset"] + entry["offset"] + 336
end = start + len(donor_fd)
baseline_fd = base[start:end]
assert baseline_fd[40:44] == b"_FVH" and baseline_fd != donor_fd
new = base[:start] + donor_fd + base[end:]
path = out / "ezhy-011-v4-huanmeng-menu-uefi-ab.img"
with path.open("xb") as file:
    file.write(new)
actual = path.read_bytes()
assert actual[:start] == base[:start] and actual[end:] == base[end:]
assert actual[start:end] == donor_fd
assert manifest.parse(bootimg.parse(actual)["kernel"]) == layout
report = {
    "image": path.name, "size": len(actual), "sha256": sha(actual),
    "base_sha256": sha(base), "donor_sha256": sha(donor),
    "baseline_fd_sha256": sha(baseline_fd), "donor_fd_sha256": sha(donor_fd),
    "replaced_byte_range": [start, end],
    "manifest_identical": True, "outside_range_identical": True,
}
result = json.dumps(report, indent=2) + "\n"
path.with_suffix(".verification.json").write_text(result, encoding="utf-8")
print(result)
