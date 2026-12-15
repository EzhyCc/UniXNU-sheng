from pathlib import Path
import sys, hashlib, json, uuid
sys.path.insert(0, '/root/sheng/dsh-worktrees/EZHY-002-memory14/scripts')
from unixnu import boot_template
root = Path('/root/sheng/shared/work/P1/memory16/candidate14')
base = (root/'baseline-SILICIUM_UEFI-f9e43694.fd').read_bytes()
cand = (root/'SILICIUM_UEFI.fd').read_bytes()
assert len(base) == len(cand) == 0x300000
assert base != cand

def modules(fd):
    expanded = boot_template.compressed_volume(fd)[4]
    _, _, files = boot_template.fv_files(expanded, 8)
    return {guid: file for _, guid, file in files}

a, b = modules(base), modules(cand)
assert set(a) == set(b)
changed = [g for g in a if a[g] != b[g]]
print('module count', len(a))
print('changed modules', [(g, len(a[g]), len(b[g])) for g in changed])
print('baseline sha', hashlib.sha256(base).hexdigest())
print('candidate sha', hashlib.sha256(cand).hexdigest())
loader = '1b64af87-8415-4b57-9b16-680d70913b9f'
assert loader in changed
assert loader in changed
pe_base = boot_template.loader_pe(base, loader)
pe_cand = boot_template.loader_pe(cand, loader)
assert pe_base != pe_cand
(root/'DarwinBoot.baseline.efi').write_bytes(pe_base)
(root/'DarwinBoot.candidate.efi').write_bytes(pe_cand)
report = dict(module_count=len(a), changed_modules=changed, loader_guid=loader,
              baseline_fd_sha256=hashlib.sha256(base).hexdigest(), candidate_fd_sha256=hashlib.sha256(cand).hexdigest(),
              baseline_loader_bytes=len(pe_base), candidate_loader_bytes=len(pe_cand),
              baseline_loader_sha256=hashlib.sha256(pe_base).hexdigest(), candidate_loader_sha256=hashlib.sha256(pe_cand).hexdigest())
(root/'firmware-verification.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
