#!/usr/bin/env bash
set -e
cd /root/sheng/shared/work/P1/memory16/candidate14
{
  echo 'Candidate DarwinBoot bound check (local baseline -> 0x400000000ULL = 16 GiB)'
  llvm-objdump -d --start-address=0x43ac --stop-address=0x43dc DarwinBoot.candidate.efi
  echo
  echo 'Baseline DarwinBoot bound check (0x240000000ULL = 9 GiB)'
  llvm-objdump -d --start-address=0x43ac --stop-address=0x43e4 DarwinBoot.baseline.efi
} > loader-bound-disassembly.txt
cat loader-bound-disassembly.txt
