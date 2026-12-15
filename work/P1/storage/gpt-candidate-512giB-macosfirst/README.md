# 512 GiB macOS GPT candidate — macos-first order

This is the install-order candidate used for the 1 TB tablet. It keeps the
same 512 GiB `macos` / remaining `userdata` sizes as the earlier candidate,
but puts `macos` at the start of the existing `userdata` partition so the
16.27 GiB root image can be written with the current Fastboot `userdata`
partition before the new GPT is installed.

Assumed current LUN0 geometry (from Fastboot `partition-size:userdata`, still
to be read from the live GPT by the installer kernel before writing):

- 4096-byte sectors
- current userdata first LBA: 3,094,592
- current userdata sectors: 254,651,323
- last usable LBA: 257,745,914
- backup header: 257,745,919
- total sectors: 257,745,920

Target layout:

- `macos`: 3,094,592 .. 137,312,319 (134,217,728 sectors, 512 GiB)
- `userdata`: 137,312,320 .. 257,745,914 (120,433,595 sectors, 459.4177 GiB)
- `macos` type: `7C3457EF-0000-11AA-AA11-00306543ECAC`
- `macos` unique: `0793600e-a625-5abe-a1bb-f47ea48e4874`
- Original `userdata` type/unique/name/attributes are preserved.

Files:

- `gpt_main0.bin` — protective MBR (zeroed; LBA0 is preserved on the device)
  plus primary GPT header and entries in sectors 1..5
- `gpt_backup0.bin` — backup entries + header in 5 sectors
- `gpt_both0.bin` — concatenation of both files
- `sgdisk-validation.txt` — validation on a 4096-byte-sector loop device

SHA256:

- primary: `197b4ac3127430281c72ab103f4b0453cba6cb427b08b9efe9d1124e45994f93`
- backup: `96b03e8c7a6ee9929fe9de06f8ecee0c24e96779a33609d18cbf0763d340e82a`
- both: `baaa9b7fc64f5ede3d0691f2de60852863b8a0bbb18b940317fc3814015be736`

The self-installing kernel only writes sectors 1..5 and the backup range; it
does not write LBA0. It verifies the live primary GPT's geometry against this
candidate and restores the previous sectors if a write or read-back fails.
The earlier `gpt-candidate-512giB` (userdata-first) and rollback candidate are
left untouched.
