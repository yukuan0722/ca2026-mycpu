# SPDX-License-Identifier: MIT
from pathlib import Path
from collections import Counter

LOOP = 0x80000064
PRODUCER = 0x80000068
CONSUMER = 0x8000006c
BRANCH = 0x80000070
AFTER = 0x80000074

predictions = {
    "Stall": (2, 2, 126),
    "Forward": (0, 2, 94),
    "EarlyBranch": (0, 1, 79),
}

for variant, (stall, flush, span) in predictions.items():
    rows = []
    cycle = 0
    path = Path(f"build/t4-q2-{variant}-retire.log")

    with path.open() as f:
        for raw in f:
            line = raw.strip()
            if line.startswith("idle "):
                cycle += int(line.split()[1])
            elif line.startswith("pc="):
                fields = dict(x.split("=", 1) for x in line.split())
                rows.append((cycle, fields, line))
                cycle += 1

    def pc(row):
        return int(row[1]["pc"], 16)

    assert all(row[1]["trap"] == "-" for row in rows)
    stores = [i for i, row in enumerate(rows) if pc(row) == CONSUMER]
    assert len(stores) == 16

    store_gaps = Counter()
    for i in stores:
        assert pc(rows[i - 1]) == PRODUCER
        assert rows[i][1]["mem"] == "w:80001d04:4:40000e80"
        store_gaps[rows[i][0] - rows[i - 1][0] - 1] += 1

    branches = [i for i, row in enumerate(rows) if pc(row) == BRANCH]
    assert len(branches) == 16
    branch_gaps = Counter()
    for i in branches:
        if int(rows[i][1]["next"], 16) == LOOP:
            assert pc(rows[i + 1]) == LOOP
            branch_gaps[rows[i + 1][0] - rows[i][0] - 1] += 1

    start = next(row[0] for row in rows if pc(row) == LOOP)
    finish = next(row[0] for row in rows if pc(row) == AFTER)
    instructions = sum(start < row[0] <= finish for row in rows)

    print(f"\n{variant}; cycle numbers are zero-based")
    print(f"Whole cycles={cycle}, instret={len(rows)}")
    print("Store wait histogram:", dict(store_gaps))
    print("Taken-branch gap histogram:", dict(branch_gaps))
    print(f"Loop interval: {start} -> {finish}, difference={finish-start}")
    print("Instructions in (start, finish]:", instructions)

    assert store_gaps == Counter({stall: 16}), store_gaps
    assert branch_gaps == Counter({flush: 15}), branch_gaps
    assert finish - start == span, finish - start
    assert instructions == 64

    print("First iteration excerpt:")
    previous = None
    for c, fields, line in rows[stores[0] - 2:stores[0] + 4]:
        if previous is not None and c > previous + 1:
            print(f"idle {c - previous - 1}")
        print(f"cycle0={c} {line}")
        previous = c

    print("Prediction checks: PASS")
