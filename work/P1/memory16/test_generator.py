import sys, struct
root = '/root/sheng/dsh-worktrees/EZHY-002-memory14'
sys.path.insert(0, root + '/scripts')
from unixnu import devicetree
assert devicetree.memory_size({'owned_memory_size':'0x380000000'}) == [('darwinboot-memory-size', struct.pack('<Q',0x380000000))]
assert devicetree.memory_floor({'owned_memory_size':'0x380000000','owned_memory_excluded_ranges':64,'owned_memory_floor':'0x880000000'}) == [('darwinboot-memory-floor', struct.pack('<Q',0x880000000))]
for value in ('0x0','0x10000000','0x240200000','0x380000000','0x400000000'):
    try:
        devicetree.memory_size({'owned_memory_size':value})
        print(value, 'accepted')
    except Exception as e:
        print(value, 'rejected', type(e).__name__, str(e))
for value in ('0x400200000','0x400000002'):
    try:
        devicetree.memory_size({'owned_memory_size':value})
        raise SystemExit('unexpectedly accepted '+value)
    except Exception as e:
        print(value, 'rejected as expected')
