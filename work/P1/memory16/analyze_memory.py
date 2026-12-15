#!/usr/bin/env python3
"""Decode the 2026-12-14 tablet memory report and summarize the 16 GB candidate space.

Inputs are the raw user-provided read-only output, not a live device query.
"""
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / "dsh-device-readonly-20261214.txt"
text = RAW.read_text()


def prop(name):
    match = re.search(rf'"{re.escape(name)}" = <([0-9a-f]+)>', text)
    if not match:
        raise SystemExit(f"missing property: {name}")
    return bytes.fromhex(match.group(1))


def u64s(data):
    if len(data) % 16:
        raise SystemExit(f"property is not (base,size) pairs: {len(data)} bytes")
    return [(int.from_bytes(data[i:i+8], "little"),
             int.from_bytes(data[i+8:i+16], "little"))
            for i in range(0, len(data), 16)]


def overlap(a_start, a_size, b_start, b_size):
    start = max(a_start, b_start)
    end = min(a_start + a_size, b_start + b_size)
    return max(0, end - start)


memsize = int(re.search(r"^hw\.memsize:\s*(\d+)", text, re.M).group(1))
window = re.search(r"window (0x[0-9a-f]+)\+(0x[0-9a-f]+) usable (0x[0-9a-f]+)", text)
window_base = int(window.group(1), 16)
window_size = int(window.group(2), 16)
window_usable = int(window.group(3), 16)
window_end = window_base + window_size
floor = int.from_bytes(prop("darwinboot-memory-floor"), "little")
size_prop = int.from_bytes(prop("darwinboot-memory-size"), "little")
outside = u64s(prop("darwinboot-memory-outside"))
kept = u64s(prop("darwinboot-memory-outside-kept"))
excluded_hex_match = re.search(r'"darwinboot-memory-excluded" = <([0-9a-f]+)>', text)
excluded_hex = excluded_hex_match.group(1) if excluded_hex_match else ""
try:
    excluded = bytes.fromhex(excluded_hex)
    excluded_note = f"{len(excluded)} B ({len(excluded) // 16} slots)"
except ValueError:
    excluded = b""
    excluded_note = f"provided hex length {len(excluded_hex)} is odd; all supplied characters are zero"

# The checked-out sheng.dts describes the low DRAM bank as this range.
DRAM_BASE = 0x80000000
DRAM_SIZE = 0x80000000

print("=== device evidence ===")
print(f"hw.memsize                 : {memsize} B = {memsize / 2**30:.6f} GiB")
print(f"window base / size / usable: {window_base:#x} / {window_size:#x} ({window_size / 2**30:.3f} GiB) / {window_usable:#x}")
print(f"window end                 : {window_end:#x}")
print(f"memory-size / floor        : {size_prop:#x} / {floor:#x}")
print(f"outside-kept ranges         : " + ", ".join(f"{b:#x}+{s:#x}" for b, s in kept))
print(f"excluded table             : {excluded_note}, nonzero={any(excluded)}")

print("\n=== outside table, 16 (base,size) pairs ===")
print("idx  base          size          end           GiB       class")
for i, (base, size) in enumerate(outside):
    if base < 0x100000000:
        cls = "low-32bit"
    elif base < window_base:
        cls = "bank1-below-floor"
    elif base >= window_end:
        cls = "above-window"
    else:
        cls = "inside-window"
    print(f"{i:>2}   {base:#011x}  {size:#011x}  {base + size:#011x}  {size / 2**30:8.4f}  {cls}")

total_outside = sum(s for _, s in outside)
low = [(b, s) for b, s in outside if b < 0x100000000]
bank1 = [(b, s) for b, s in outside if window_base > b >= 0x100000000]
above = [(b, s) for b, s in outside if b >= window_end]
kept_bytes = sum(s for _, s in kept)
kept_in_outside = sum(overlap(b, s, kb, ks) for b, s in outside for kb, ks in kept)

adoptable_low = 0
for base, size in low:
    lo = max(base, DRAM_BASE)
    hi = min(base + size, DRAM_BASE + DRAM_SIZE, window_base)
    if lo >= hi:
        continue
    pieces = [(lo, hi - lo)]
    for kb, ks in kept:
        new = []
        for pb, ps in pieces:
            if overlap(pb, ps, kb, ks) == 0:
                new.append((pb, ps))
                continue
            left = (pb, max(0, min(pb + ps, kb) - pb))
            right_start = max(pb, kb + ks)
            right = (right_start, max(0, pb + ps - right_start))
            if left[1]:
                new.append(left)
            if right[1]:
                new.append(right)
        pieces = new
    adoptable_low += sum(s for _, s in pieces)

print("\n=== totals ===")
print(f"outside total              : {total_outside} B = {total_outside / 2**30:.6f} GiB")
print(f"  low-32bit total          : {sum(s for _, s in low)} B = {sum(s for _, s in low) / 2**30:.6f} GiB")
print(f"  bank1 below floor total  : {sum(s for _, s in bank1)} B = {sum(s for _, s in bank1) / 2**30:.6f} GiB")
print(f"  above window total       : {sum(s for _, s in above)} B = {sum(s for _, s in above) / 2**30:.6f} GiB")
print(f"outside-kept total         : {kept_bytes} B = {kept_bytes / 2**30:.6f} GiB")
print(f"kept overlaps outside table: {kept_in_outside} B = {kept_in_outside / 2**30:.6f} GiB")
print(f"low DRAM adoptable         : {adoptable_low} B = {adoptable_low / 2**30:.6f} GiB")
print(f"hw.memsize - window        : {memsize - window_size} B = {(memsize - window_size) / 2**30:.6f} GiB")
print(f"match observed extra       : {adoptable_low == memsize - window_size}")

print("\n=== integration candidate: 14 GiB window, floor 0x880000000 (not built) ===")
integration_floor = 0x880000000
integration_window = 0x380000000
integration_window_usable_known = window_size + sum(s for _, s in bank1) + sum(s for _, s in above)
print(f"window span                 : {integration_floor:#x}..{integration_floor + integration_window:#x} ({integration_window / 2**30:.3f} GiB)")
print(f"known free inside window    : {integration_window_usable_known / 2**30:.6f} GiB")
print(f"plus low-bank outside       : {(integration_window_usable_known + adoptable_low) / 2**30:.6f} GiB")
print(f"covers bank1 and high ranges: {integration_floor <= 0x880000000 and integration_floor + integration_window >= above[-1][0] + above[-1][1]}")

print("\n=== legacy 13 GiB window arithmetic (withdrawn) ===")
candidate_window = 0x340000000  # 13 GiB
print(f"13 GiB window from floor   : {floor:#x}..{floor + candidate_window:#x}")
print(f"13 GiB window end covers high run: {floor + candidate_window >= above[0][0] + above[0][1] if above else False}")
print(f"candidate window theoretical usable: 9 GiB + above window free = {(window_size + sum(s for _, s in above)) / 2**30:.6f} GiB")
print(f"add low bank outside adoption: {(window_size + sum(s for _, s in above) + adoptable_low) / 2**30:.6f} GiB")
print(f"all outside including bank1: {(window_size + total_outside) / 2**30:.6f} GiB")
print(f"gap from all outside total : {(window_size + total_outside - memsize) / 2**30:.6f} GiB")
print("notes: 13 GiB is superseded by the 14 GiB candidate above; both still require loader and hardware validation")
