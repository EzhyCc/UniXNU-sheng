# 1 TB LUN0 GPT candidate — 512 GiB macos

Status: 2026-12-15, **offline only, not flashed**.

Generated from the Pad6SPro downgrade package's `gpt_main0.bin`, resized to the current 1 TB `userdata` and split into:

- `userdata`: 3,094,592..123,528,186 (459.417706 GiB)
- `macos`: 123,528,187..257,745,914 (512.000000 GiB), Apple APFS type GUID `7C3457EF-0000-11AA-AA11-00306543ECAC`
- `macos` unique GUID: `0793600e-a625-5abe-a1bb-f47ea48e4874`
- `macos` table slot: 29 (preserving the existing slots 0..28 and all fixed partitions)
- Original `userdata` unique GUID and every fixed partition entry are preserved.

## Why the geometry uses these values

- Stock package: LUN0 entry array is 32 entries at LBA 2 with 4 reserved sectors; backup entries start at `last_usable + 1` and the backup header is at `last_usable + 5`. `rawprogram0.xml` writes the backup GPT at `NUM_DISK_SECTORS - 5`, so the header is the final sector.
- Fastboot reports current `userdata` size `0xF2DABBB000` B = 254,651,323 4 KiB sectors.
- With userdata starting at 3,094,592, the provisional last usable LBA is 257,745,914 and the implied total LUN0 sector count is 257,745,920. The actual device GPT has still not been read directly; this is an inference with strong consistency against the stock layout. It must be rechecked before any write.

## Files

| File | Bytes | SHA256 |
|---|---:|---|
| `gpt_main0.bin` | 24,576 | `234ae3731e97afdffc6dc8b558c62913efa221837b634b57adcd365af974b681` |
| `gpt_backup0.bin` | 20,480 | `57d107081acbec118a8c3d5603ff8dc3c7c28e6dc673dbd288075afcedd6204d` |
| `gpt_both0.bin` | 45,056 | `835822b3e3873b7b71b4a797c8af5339c23d40ca07c74c3ab66a5a57eac80ae9` |

Entries CRC32: `0xfec8f924`. Both GPT headers and both copies of the partition array were CRC-checked by `make_gpt_candidates.py`. The primary and backup arrays match.

Independent `sgdisk` validation on a 4096-byte-sector loop device sees 30 partitions, `userdata` 459.4 GiB and `macos` 512.0 GiB with no overlap; see `sgdisk-validation.txt`. It warns about the OEM protective MBR, the 3-sector reserved gaps, and the 32-entry table size. These match the vendor GPT layout. When writing, **do not overwrite LBA0/MBR blindly**: preserve the device's current protective MBR and write only the GPT header/entry areas (LBA1..5 and the backup area at the last five sectors), unless the chosen flashing tool is proven to use the stock MBR.

## Rollback table

`../gpt-rollback-userdata/` contains a GPT that restores the original one-partition layout (971.418 GiB `userdata`, no `macos`):

- `gpt_main0.bin` SHA256 `91d9faa206bd94906b42b532287f7a31a3025bcca98708697cc5ab0544e4ebc7`
- `gpt_backup0.bin` SHA256 `c841efa61fcbf2eac473b046b8bb6ef53a4ade45005c88d6d425b3b065dc520b`
- `gpt_both0.bin` SHA256 `1a311cf96b7480f2e8d9839776300b94b62c6d52969f08624493a6297b0435d8`

This rollback table restores the GPT layout; since the old Data is intentionally not preserved, the subsequent state would still need a clean macOS Data rebuild.

## Still open before writing

1. Actual current GPT/backup-LBA confirmation (the earlier XNU `native-ufs-probe=9` diagnostic did not take effect; it booted macOS instead).
2. Build a new XNU kernel with `drivers/ShengUfs/RootLayout.h`: `wanted = "macos"`.
3. Build a 455 GiB Data seed using the current Data volume UUID, and a 512 GiB-capacity root-window image.
4. Decide and validate the raw GPT write method (fastboot has no raw LBA command; likely EDL/Firehose or a proven temporary Linux boot).
