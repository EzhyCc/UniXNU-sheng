from pathlib import Path
import sys
out = Path(sys.argv[1])
source = (out.parent / "hyperos/BootShim.Dualboot.S").read_text()
start = source.index("_CopyUEFI:\n")
magic = source.index("_Magic32:", start)
# The default route enters the already working original BootShim at its own
# header. That BootShim, not this selector, owns the UEFI and FAT mailbox.
prefix = source[:start].replace("_Head:\n", "_Head:\n.LSelectorBase:\n", 1)
prefix = prefix.replace("    tbnz    w9, #0, _BootHyperOs\n    subs", "    tbnz    w9, #0, _WrDone\n    subs", 1)
prefix = prefix.replace("    b.ne    _WaitWr\n_BootHyperOs:", "    b.ne    _WaitWr\n    b       _CopyUEFI\n_WrDone:\n    tst     w9, #0xE\n    b.ne    _CopyUEFI\n_BootHyperOs:")
assert "_WrDone:" in prefix
body = """_CopyUEFI:
    adr     x4, .LSelectorBase
    ldr     x5, _KernelSize
    add     x4, x4, x5
    br      x4

    .balign 4
"""
(out / "NativeSelector.S").write_text(prefix + body + source[magic:])
