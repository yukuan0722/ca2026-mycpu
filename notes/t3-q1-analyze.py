# SPDX-License-Identifier: MIT
from pathlib import Path
from collections import Counter
import re

trace = Path("build/t3-q1-retire.log")
disassembly = Path(
    "build/t3-q1/sw/mycpu/rv32im_zicsr/irqdiv.dis"
)

def is_div(inst):
    return (
        (inst & 0x7f) == 0x33
        and (inst >> 25) == 1
        and ((inst >> 12) & 7) >= 4
    )

code = {}
pattern = re.compile(
    r"^\s*([0-9a-fA-F]{8}):\s+([0-9a-fA-F]{8})\s+(.+)$"
)
for line in disassembly.read_text().splitlines():
    match = pattern.match(line)
    if match:
        pc, inst, asm = match.groups()
        code[int(pc, 16)] = (int(inst, 16), asm.strip())

rows = []
cycle = 0
waiting = 0
ending = None

for raw in trace.read_text().splitlines():
    line = raw.strip()
    if line.startswith("idle "):
        count = int(line.split()[1])
        cycle += count
        waiting += count
    elif line.startswith("pc="):
        row = dict(item.split("=", 1) for item in line.split())
        row["cycle0"] = cycle
        row["wait"] = waiting
        row["line"] = line
        rows.append(row)
        cycle += 1
        waiting = 0
    elif line.startswith("end "):
        ending = dict(
            item.split("=", 1) for item in line.split()[1:]
        )

assert ending is not None, "Missing end line."
traps = sum(row["trap"] != "-" for row in rows)
retired = len(rows) - traps
assert cycle == int(ending["cycles"]), "Cycle count mismatch."
assert retired == int(ending["instret"]), "Retirement count mismatch."

cost = Counter()
div_waits = Counter()
checksum_divisions = 0

for row in rows:
    inst = int(row["inst"], 16)
    pc = int(row["pc"], 16)
    wait = row["wait"]

    if row["trap"] == "-" and is_div(inst):
        cost["completed division waits"] += wait
        div_waits[wait] += 1
        if pc == 0x8000024c:
            checksum_divisions += 1
    elif row["trap"] == "-" and inst == 0x10500073:
        cost["WFI waits"] += wait
    elif (
        row["trap"] != "-"
        and is_div(code.get(pc, (0, ""))[0])
    ):
        cost["canceled division waits"] += wait
    else:
        cost["other idle cycles"] += wait

cost["other idle cycles"] += waiting
cost["trap cycles"] = traps

print("Cycle numbers below are zero-based.")
print("Whole cycles:", cycle)
print("Whole instret:", retired)
print("Trap records:", traps)
print("Checksum divisions retired:", checksum_divisions)
print("Completed division wait histogram:", dict(sorted(div_waits.items())))
print()

for name in (
    "completed division waits",
    "canceled division waits",
    "WFI waits",
    "trap cycles",
    "other idle cycles",
):
    print(f"{name}: {cost[name]}")

accounted = sum(cost.values())
print("Accounted cycles - instret:", accounted)
print("Actual cycles - instret:", cycle - retired)
assert accounted == cycle - retired
print()

# With tickDivisor=1 and no mtime writes, calibrate mtime against
# the trace cycle numbers using actual low-half MMIO reads.
offsets = set()
for row in rows:
    mem = row["mem"]
    if mem == "-":
        continue
    kind, addr, size, data = mem.split(":")
    address = int(addr, 16)
    if kind == "w" and address in (0x0200bff8, 0x0200bffc):
        raise RuntimeError("mtime was written; a different model is needed.")
    if kind == "r" and address == 0x0200bff8:
        offsets.add(int(data, 16) - row["cycle0"])

assert len(offsets) == 1, f"Cannot calibrate mtime: {offsets}"
time_offset = next(iter(offsets))
print("Calibrated mtime - cycle0:", time_offset)
print()

compare = 0xffffffffffffffff
compare_write_cycle = -1
interrupt_number = 0

for index, row in enumerate(rows):
    mem = row["mem"]
    if mem != "-":
        kind, addr, size, data = mem.split(":")
        address = int(addr, 16)
        value = int(data, 16)
        if kind == "w" and address == 0x02004000:
            compare = (compare & 0xffffffff00000000) | value
            compare_write_cycle = row["cycle0"]
        elif kind == "w" and address == 0x02004004:
            compare = (value << 32) | (compare & 0xffffffff)
            compare_write_cycle = row["cycle0"]

    if row["trap"] == "-":
        continue
    cause = int(row["trap"].split(":")[0], 16)
    if cause != 0x80000007:
        continue

    interrupt_number += 1
    pc = int(row["pc"], 16)
    inst, asm = code.get(pc, (0, "unknown instruction"))
    due = max(compare - time_offset, compare_write_cycle + 1)
    now = row["cycle0"]

    print(f"Timer interrupt {interrupt_number}")
    print(f"  mtime reached mtimecmp: cycle0={due}")
    print(f"  interrupt record: cycle0={now}, delay={now - due}")
    print(f"  mtime at interrupt={now + time_offset}, mtimecmp={compare}")
    print(f"  interrupted PC={pc:08x}: {asm}")
    print(" ", row["line"])

    if is_div(inst) and row["wait"] > 0:
        lost = row["wait"]
        print(f"  canceled request cycle0={now - lost}")
        print(f"  lost division waiting cycles={lost}")

        return_index = next(
            (
                j for j in range(index + 1, len(rows))
                if rows[j]["trap"] == "-"
                and int(rows[j]["inst"], 16) == 0x30200073
            ),
            None,
        )
        if return_index is not None:
            retry = next(
                (
                    r for r in rows[return_index + 1:]
                    if r["trap"] == "-"
                    and int(r["pc"], 16) == pc
                ),
                None,
            )
            print(f"  mret cycle0={rows[return_index]['cycle0']}")
            if retry is not None:
                print(
                    "  restarted division: "
                    f"request cycle0={retry['cycle0'] - retry['wait']}, "
                    f"response cycle0={retry['cycle0']}, "
                    f"waiting cycles={retry['wait']}"
                )
    print()
