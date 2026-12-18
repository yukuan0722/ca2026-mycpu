# SPDX-License-Identifier: MIT
from pathlib import Path
from collections import Counter

def is_div(inst):
    return (
        (inst & 0x7f) == 0x33
        and (inst >> 25) == 1
        and ((inst >> 12) & 7) >= 4
    )

for tick in (1, 57):
    path = Path(f"build/t3-q2-irqtrap-tick{tick}-retire.log")
    cycle = waiting = retired = 0
    cost = Counter()
    div_waits = Counter()
    interrupts = []
    wfis = []
    time_offsets = set()
    ending = None

    with path.open() as stream:
        for raw in stream:
            line = raw.strip()

            if line.startswith("idle "):
                count = int(line.split()[1])
                cycle += count
                waiting += count

            elif line.startswith("pc="):
                row = dict(x.split("=", 1) for x in line.split())
                inst = int(row["inst"], 16)

                if row["mem"] != "-":
                    kind, addr, size, data = row["mem"].split(":")
                    if kind == "r" and int(addr, 16) == 0x0200bff8:
                        time_offsets.add(int(data, 16) - cycle // tick)

                if row["trap"] != "-":
                    cost["trap cycles"] += 1
                    cost["other idle cycles"] += waiting
                    interrupts.append((cycle, row["pc"], row["trap"]))
                else:
                    retired += 1
                    if is_div(inst):
                        cost["completed division waits"] += waiting
                        div_waits[waiting] += 1
                    elif inst == 0x10500073:
                        cost["WFI waits"] += waiting
                        wfis.append((cycle - waiting, cycle, waiting, line))
                    else:
                        cost["other idle cycles"] += waiting

                cycle += 1
                waiting = 0

            elif line.startswith("end "):
                ending = dict(
                    x.split("=", 1) for x in line.split()[1:]
                )

    cost["other idle cycles"] += waiting
    assert ending is not None
    assert cycle == int(ending["cycles"])
    assert retired == int(ending["instret"])
    assert sum(cost.values()) == cycle - retired
    assert time_offsets == {0}, time_offsets

    print(f"\nTICK_DIVISOR={tick}; cycle numbers are zero-based")
    print(f"cycles={cycle}, instret={retired}, difference={cycle-retired}")
    print("Division wait histogram:", dict(sorted(div_waits.items())))
    for name in (
        "completed division waits",
        "WFI waits",
        "trap cycles",
        "other idle cycles",
    ):
        print(f"{name}: {cost[name]}")
    print("Verified mtime = cycle0 // TICK_DIVISOR")
    print("Interrupts (cycle0, PC, cause:tval):", interrupts)
    for number, (start, finish, count, record) in enumerate(wfis, 1):
        print(
            f"WFI {number}: first cycle0={start}, "
            f"retirement cycle0={finish}, waiting cycles={count}"
        )
        print(record)
