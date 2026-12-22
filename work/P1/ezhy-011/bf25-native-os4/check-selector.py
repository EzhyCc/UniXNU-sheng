"""Emulate both native selector branches using a bounded fake SPMI register bank."""
import struct
import sys
import zlib
from pathlib import Path

from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm64_const import UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2, UC_ARM64_REG_X3

BASE = 0x80000000
NATIVE = BASE + 0x02800000
MAC = BASE + 0x02D40000
CORE, OWNER, OBS, CHAN = 0x0C400000, 0x0C42D000, 0x0C440000, 0x0C500000
MARK = 0x594B4853
REGS = (UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2, UC_ARM64_REG_X3)
ARGS = (0x8F004000, 11, 22, 33)
SHIM = Path(__file__).with_name("NativeSelector.bin").read_bytes()
if len(sys.argv) == 2:
    image = Path(sys.argv[1]).read_bytes()
    stored_size = struct.unpack_from("<I", image, 8)[0]
    decoder = zlib.decompressobj(31)
    raw = decoder.decompress(image[4096:4096 + stored_size])
    assert decoder.eof
    SHIM = raw[:len(SHIM)]
    native_instruction = struct.unpack_from("<I", SHIM, 4)[0]
    assert native_instruction & 0xfc000000 == 0x14000000
    NATIVE = BASE + 4 + (native_instruction & 0x03ffffff) * 4
    MAC = BASE + struct.unpack_from("<Q", SHIM, 0x30)[0]



def run(marker, read_status, write_status, expected, clear_expected):
    emu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    emu.mem_map(BASE, 0x1000)
    emu.mem_map(NATIVE & ~0xfff, 0x1000)
    emu.mem_map(MAC & ~0xfff, 0x1000)
    emu.mem_map(CORE, 0x110000)
    shim = bytearray(SHIM)
    if len(sys.argv) == 1:
        struct.pack_into("<I", shim, 4, 0x14000000 | ((NATIVE - BASE - 4) // 4))
        struct.pack_into("<Q", shim, 0x30, MAC - BASE)
    emu.mem_write(BASE, bytes(shim))
    for target in (NATIVE, MAC):
        emu.mem_write(target, b"\x1f\x20\x03\xd5")
    for address, value in [
        (CORE, 0x70000001), (CORE + 4, 1), (CORE + 0x2000, 0x8500),
        (OWNER, 0), (OBS + 8, read_status), (OBS + 0x18, marker),
        (CHAN + 8, write_status),
    ]:
        emu.mem_write(address, struct.pack("<I", value))
    for reg, value in zip(REGS, ARGS):
        emu.reg_write(reg, value)
    reached, writes = [], []

    def reached_target(machine, address, size, data):
        if address in (NATIVE, MAC):
            reached.append(address)
            machine.emu_stop()

    def wrote_register(machine, access, address, size, value, data):
        writes.append((address, value))

    emu.hook_add(UC_HOOK_CODE, reached_target)
    emu.hook_add(UC_HOOK_MEM_WRITE, wrote_register, begin=CHAN, end=CHAN + 0xff)
    emu.emu_start(BASE, 0, count=1000)
    assert reached == [expected], reached
    assert tuple(emu.reg_read(index) for index in REGS) == ARGS
    assert ((CHAN + 0x10, 0) in writes) == clear_expected


run(0, 1, 1, MAC, False)
run(MARK, 1, 1, NATIVE, True)
run(MARK, 3, 1, MAC, False)
run(MARK, 1, 3, MAC, True)
print("PASS: normal, OS4 one-shot, read-error and write-error branches, ABL x0-x3 preserved")
