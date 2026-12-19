# SPDX-License-Identifier: MIT
from collections import Counter
from pathlib import Path
import csv

trace = Path("build/t4-forward/cosim/dhrystone.log")
windows = []
window = None

with trace.open() as f:
    for raw in f:
        line = raw.strip()

        if line.startswith("idle "):
            if window is not None:
                window["cycles"] += int(line.split()[1])
            continue

        if not line.startswith("pc="):
            continue

        fields = dict(item.split("=", 1) for item in line.split())
        csr = fields["csr"]
        inhibit = None
        if csr != "-":
            addr, value = csr.split(":")
            if int(addr, 16) == 0x320:
                inhibit = int(value, 16) & 0x7fd

        if window is not None:
            window["cycles"] += 1
            if fields["trap"] == "-":
                window["instret"] += 1
                inst = int(fields["inst"], 16)
                pc = int(fields["pc"], 16)
                next_pc = int(fields["next"], 16)
                opcode = inst & 0x7f
                if opcode in (0x6f, 0x67) or (
                    opcode == 0x63 and next_pc != ((pc + 4) & 0xffffffff)
                ):
                    window["taken_transfers"] += 1

                mem = fields["mem"]
                if mem != "-":
                    operation, addr, *_ = mem.split(":")
                    if 0x80000000 <= int(addr, 16) < 0x80400000:
                        window["ram_loads" if operation == "r" else "ram_stores"] += 1

            if inhibit is not None and inhibit != 0:
                windows.append(window)
                window = None
        elif inhibit == 0:
            window = Counter()

with Path("build/bench/t4.csv").open() as f:
    baseline = next(
        row for row in csv.DictReader(f)
        if row["variant"] == "Forward"
        and row["arch"] == "rv32im_zicsr"
        and row["benchmark"] == "dhrystone"
    )

matches = [
    w for w in windows
    if w["instret"] == int(baseline["hpm_instret"])
]
assert len(matches) == 1, f"Unexpected counter windows: {windows}"
w = matches[0]
assert w["cycles"] == int(baseline["hpm_cycles"])
assert w["taken_transfers"] == int(baseline["hpm2"])

for key in ("cycles", "instret", "taken_transfers", "ram_loads", "ram_stores"):
    print(f"{key}: {w[key]}")

accesses = w["ram_loads"] + w["ram_stores"]
print("RAM accesses:", accesses)
print("Predicted hpm7 with D_WAIT=4:", 4 * accesses)
