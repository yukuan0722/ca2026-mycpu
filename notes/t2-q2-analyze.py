# SPDX-License-Identifier: MIT
from pathlib import Path
import re

def records(path):
    regs = [None] * 32
    regs[0] = 0
    cycle = 0

    with open(path) as f:
        for raw in f:
            line = raw.strip()
            if line.startswith("idle "):
                cycle += int(line.split()[1])
            elif line.startswith("pc="):
                fields = dict(x.split("=", 1) for x in line.split())
                inst = int(fields["inst"], 16)
                yield fields, inst, regs, cycle
                rd = int(fields["rd"])
                if rd:
                    regs[rd] = int(fields["val"], 16)
                cycle += 1

hardware = []
for fields, inst, regs, cycle in records(
    "build/t2-q2-rv32im-retire.log"
):
    f3 = (inst >> 12) & 7
    if (inst & 0xfe00007f) == 0x02000033 and f3 >= 4:
        name = ("div", "divu", "rem", "remu")[f3 - 4]
        a = regs[(inst >> 15) & 31]
        b = regs[(inst >> 20) & 31]
        hardware.append((name, a, b, fields["pc"], cycle))

names = ("__divsi3", "__udivsi3", "__modsi3", "__umodsi3")
entries = {}
dis = Path("build/t2-q2/sw/mycpu/rv32i/dhrystone.dis")
for line in dis.read_text().splitlines():
    match = re.match(r"^\s*([0-9a-fA-F]+) <([^>]+)>:", line)
    if match:
        for name in names:
            if name in match[2]:
                entries[int(match[1], 16)] = name

software = []
active = None

for fields, inst, regs, cycle in records(
    "build/t2-q2-rv32i-retire.log"
):
    pc = int(fields["pc"], 16)

    if active is None and pc in entries:
        active = {
            "name": entries[pc],
            "a": regs[10],
            "b": regs[11],
            "return": regs[1],
            "count": 0,
            "cycle": cycle,
        }

    if active is not None:
        active["count"] += 1
        if int(fields["next"], 16) == active["return"]:
            software.append(active)
            active = None

function = {
    "div": "__divsi3",
    "divu": "__udivsi3",
    "rem": "__modsi3",
    "remu": "__umodsi3",
}

matches = []
for op, a, b, pc, cycle in hardware:
    for call in software:
        if (call["name"], call["a"], call["b"]) == (function[op], a, b):
            matches.append((call["count"], op, a, b, pc, cycle, call))

print("Hardware division instructions:", len(hardware))
print("Software division calls:", len(software))
print("Matching pairs:", len(matches))

for count, op, a, b, pc, cycle, call in sorted(
    matches, key=lambda x: x[0]
)[:6]:
    print()
    print(f"{op}: a=0x{a:08x}, b=0x{b:08x}")
    print(f"Hardware: pc={pc}, response cycle0={cycle}")
    print(f"Software: {call['name']}, entry cycle0={call['cycle']}")
    print(f"Function instructions including return: {count}")
    print(f"Including caller's call instruction: {count + 1}")

if not matches:
    print("Software entry points:", entries)
    print("First hardware divisions:", hardware[:6])
    print("First software calls:", software[:6])
