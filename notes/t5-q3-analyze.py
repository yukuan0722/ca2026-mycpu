# SPDX-License-Identifier: MIT
"""Check the private T5.Q3 store-loop retire log; run only after prediction push."""
from collections import Counter
from pathlib import Path
import re

dis = Path('build/t5-q3/sw/mycpu/rv32im_zicsr/palstore.dis').read_text()
labels = {name: int(addr, 16) for addr, name in
          re.findall(r'^\s*([0-9a-fA-F]+) <([^>]+)>:', dis, re.M)}
records, cycle, ended = [], 0, False
for line in Path('build/t5-q3-retire.log').read_text().splitlines():
    if line.startswith('idle '):
        cycle += int(line.split()[1])
    elif line.startswith('pc='):
        fields = dict(part.split('=', 1) for part in line.split())
        records.append((cycle, fields))
        cycle += 1
    elif line.startswith('end '):
        fields = dict(part.split('=', 1) for part in line.split()[1:])
        assert int(fields['cycles']) == cycle
        assert fields.get('exit') == '0', fields
        ended = True
assert ended, 'Missing normal end-of-run record'

print(f'Whole program: {cycle} cycles, {len(records)} retire records')
for tag, expected_spacing in [('ram', 2), ('vga', 3)]:
    prefix = f't5q3_{tag}'
    first, last, after = (labels[prefix + suffix] for suffix in ('_first', '_last', '_after'))
    assert last - first == 31 * 4
    stores = [(c, f) for c, f in records if first <= int(f['pc'], 16) <= last]
    assert len(stores) == 128, (tag, len(stores))
    batches = [stores[k:k+32] for k in range(0, 128, 32)]
    addresses = set()
    for batch in batches:
        assert [int(f['pc'], 16) for _, f in batch] == list(range(first, last+1, 4))
        for _, f in batch:
            mem = f['mem'].split(':')
            assert len(mem) == 4 and mem[0] == 'w' and mem[2] == '4', f
            assert int(mem[3], 16) == 0x00123456, f
            addresses.add(int(mem[1], 16))
    assert len(addresses) == 1
    address = next(iter(addresses))
    assert address == 0x20000040 if tag == 'vga' else 0x80000000 <= address < 0x80400000
    gaps = [b[0] - a[0] for batch in batches for a, b in zip(batch, batch[1:])]
    spans = [batch[-1][0] - batch[0][0] for batch in batches]
    boundaries = [batches[i+1][0][0] - batches[i][-1][0] for i in range(3)]
    end_cycle = next(c for c, f in records if int(f['pc'], 16) == after)
    window = [(c, f) for c, f in records if stores[0][0] < c <= end_cycle]
    print(f'\n{tag}: address=0x{address:08x}, stores={len(stores)}')
    print('Within-batch store-spacing histogram:', dict(sorted(Counter(gaps).items())))
    print('Batch first-to-last spans:', spans)
    print(f'Spacing sum={sum(gaps)}, intervals={len(gaps)}, cycles/store={sum(gaps)/len(gaps):.6f}')
    print('Last-store to next-batch first-store gaps:', boundaries)
    print(f'Full interval (first store, after]: {end_cycle-stores[0][0]} cycles, {len(window)} instructions')
    print('Prediction comparison:', 'PASS' if set(gaps) == {expected_spacing} else 'DIFFERS; explain in results')
