"""Assemble and round-trip the bf25 card menu with a stock OS4 boot selector."""
import gzip
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import tomllib
import zlib

OUT = Path(__file__).resolve().parent
BUILD = Path("/root/sheng/ezhy-010")
sys.path[:0] = [str(OUT.parent / "hyperos"), str(BUILD / "UniXNU/scripts"),
                str(OUT.parent / "outer-menu/source/packer")]
import bootimg
import patch_dualboot as selector
from unixnu import ramdisk

ROOTS = (BUILD / "uefi-sheng",
         BUILD / "UniXNU/out/sheng/macos-27.3-26C5035r/sheng_macos/tree")
MENU = "::/EFI/UniXNU/unixnu.toml"
KERNEL = "::/EFI/UniXNU/Payloads/kernel.macho"
FD_OFFSET = 336
RD_OFFSET = FD_OFFSET + 3 * 1024 * 1024
BUDGET = 176 * 1024 * 1024
OLD_SHA = "bf25d70f535b6c97e7297b695fd2e9148b49c03b2b89f1f8c764fa37d032e8df"
STOCK_SHA = "e6aa3b8fce9fa2c3090e98892091e63e59ac91190cc7d0a1ff75e5ae056126ae"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def split_gzip(data):
    decoder = zlib.decompressobj(31)
    inflated = decoder.decompress(data)
    assert decoder.eof
    return inflated, decoder.unused_data


def mtype(fat, path):
    return subprocess.check_output(["mtype", "-i", str(fat), path])


def branch_target(instruction, location):
    assert instruction & 0xfc000000 == 0x14000000
    immediate = instruction & 0x03ffffff
    if immediate & 0x02000000:
        immediate -= 0x04000000
    return location + 4 * immediate


def main():
    donor_image = (OUT.parent / "cards/ezhy-011-bf25d70f535b-offline.img").read_bytes()
    stock_image = Path("/mnt/c/SGL/kshimc-build/os4-stock-boot.img").read_bytes()
    assert sha(donor_image) == OLD_SHA and sha(stock_image) == STOCK_SHA
    donor, stock = bootimg.parse(donor_image), bootimg.parse(stock_image)
    assert donor["version"] == stock["version"] == 4 and stock["ramdisk_size"] == 0
    donor_raw, dtb = split_gzip(donor["kernel"])
    assert donor_raw[RD_OFFSET:RD_OFFSET + 8] == b"UNXNFAT1" and dtb[:4] == b"\xd0\x0d\xfe\xed"
    assert struct.unpack_from(">I", dtb, 4)[0] == len(dtb)
    fd = (OUT / "SILICIUM_UEFI.fd").read_bytes()
    assert len(fd) == RD_OFFSET - FD_OFFSET and fd[40:44] == b"_FVH"
    shim = (OUT / "NativeSelector.bin").read_bytes()
    # ADR x4, _Head at 0x154 must already be resolved in the flat binary.
    address = struct.unpack_from("<I", shim, 0x154)[0]
    immediate = (((address >> 5) & 0x7ffff) << 2) | ((address >> 29) & 3)
    if immediate & 0x100000:
        immediate -= 0x200000
    assert address & 0x9f00001f == 0x10000004 and 0x154 + immediate == 0

    with tempfile.TemporaryDirectory(prefix="ezhy011-bf25-native-") as area:
        tmp = Path(area)
        packed, fat = tmp / "donor.rd", tmp / "donor.fat"
        encoded, checked = tmp / "edited.rd", tmp / "verified.fat"
        packed.write_bytes(donor_raw[RD_OFFSET:])
        ramdisk.decode(packed, fat, *ROOTS)
        original_config = mtype(fat, MENU)
        original = tomllib.loads(original_config.decode())
        android_entry = b'type = "linux"\npath = "Payloads/android.efi"\ndtb = "firmware"'
        assert original_config.count(android_entry) == 1
        target_entry = b'type = "action"\naction = "native-hyperos"'
        new_config = original_config.replace(android_entry, target_entry, 1)
        header, *entries = new_config.split(b"[[entry]]")
        assert len(entries) == 4
        assert header.count(b'default = "android"') == 1
        header = header.replace(b'default = "android"', b'default = "xnu"')
        new_config = b"[[entry]]".join([header, entries[1], entries[0], *entries[2:]])
        changed = tomllib.loads(new_config.decode())
        assert changed["boot"] == {"timeout": 15, "default": "xnu"}
        assert [item["id"] for item in changed["entry"]] == ["xnu", "android", "reset", "shutdown"]
        assert original["entry"][1] == changed["entry"][0] and original["entry"][2:] == changed["entry"][2:]
        fat_before = fat.read_bytes()
        # Keep the file size and FAT metadata. Spaces after the last line
        # are valid TOML and let the OS4 action be the only changed FAT region.
        new_config = new_config.ljust(len(original_config), b" ")
        assert len(new_config) == len(original_config) and fat_before.count(original_config) == 1
        fat.write_bytes(fat_before.replace(original_config, new_config, 1))
        assert mtype(fat, MENU) == new_config
        assert sha(mtype(fat, KERNEL)) == "92bb45cc585d9e7fbc5e677eda455b76129539d2c86a47b975f11def1de5fe1f"
        ramdisk.encode(fat, encoded, *ROOTS)
        old_header = bytearray(donor_raw[:FD_OFFSET])
        combined_macos = old_header + fd + encoded.read_bytes()
        combined_macos += b"\0" * (-len(combined_macos) % 4096)
        struct.pack_into("<Q", combined_macos, 16, len(combined_macos))

        scaffold, update = selector.patch_boot_bytes(stock_image, shim, fd, part_bytes=BUDGET)
        assert not update
        anchor = struct.unpack_from("<Q", scaffold, 4096 + 0x30)[0]
        assert anchor == selector.align_up(len(stock["kernel"]), 4096)
        raw = bytearray(scaffold[4096:4096 + anchor])
        assert raw[len(shim):len(stock["kernel"])] == stock["kernel"][len(shim):]
        raw += combined_macos
        raw += b"\0" * (-len(raw) % (2 * 1024 * 1024))
        assert len(raw) + 4096 < BUDGET
        struct.pack_into("<Q", raw, 16, len(raw))
        stock_entry = branch_target(struct.unpack_from("<I", stock["kernel"], 4)[0], 4)
        assert branch_target(struct.unpack_from("<I", raw, 4)[0], 4) == stock_entry
        assert len(shim) <= stock_entry < len(stock["kernel"])

        stream = gzip.compress(raw, compresslevel=3, mtime=0) + dtb
        header = bytearray(scaffold[:4096])
        struct.pack_into("<I", header, 8, len(stream))
        result = bytes(header) + stream + b"\0" * (-len(stream) % 4096)
        assert len(result) <= BUDGET
        out_image = OUT / "ezhy-011-cherry-blossom.img"
        with out_image.open("xb") as output:
            output.write(result)
        check = bootimg.parse(out_image.read_bytes())
        restored, tail = split_gzip(check["kernel"])
        assert restored == raw and tail == dtb
        assert check["version"] == 4 and check["ramdisk_size"] == check["signature_size"] == 0
        assert restored[anchor:anchor + 16] == donor_raw[:16]
        assert restored[anchor + 24:anchor + FD_OFFSET] == donor_raw[24:FD_OFFSET]
        assert restored[anchor + FD_OFFSET:anchor + RD_OFFSET] == fd
        encoded.write_bytes(restored[anchor + RD_OFFSET:anchor + len(combined_macos)])
        ramdisk.decode(encoded, checked, *ROOTS)
        assert checked.read_bytes() == fat.read_bytes()
        assert mtype(checked, MENU) == new_config
        report = {
            "file": out_image.name, "size": len(result), "sha256": sha(result),
            "donor_sha256": OLD_SHA, "stock_sha256": STOCK_SHA,
            "firmware_sha256": sha(fd), "stock_entry_offset": stock_entry,
            "embedded_macos_offset": anchor, "selector_size": len(shim),
            "expanded_kernel_size": len(raw), "donor_dtb_sha256": sha(dtb),
            "stock_body_after_selector_identical": True,
            "xnu_entry_and_utilities_preserved": True,
            "macos_payload_fat_changes_only_in_menu_config": True,
            "hardware_tested": False,
        }
        summary = json.dumps(report, indent=2) + "\n"
        out_image.with_suffix(".verification.json").write_text(summary)
        print(summary)


if __name__ == "__main__":
    main()


