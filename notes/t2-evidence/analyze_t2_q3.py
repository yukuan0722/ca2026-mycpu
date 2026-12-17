# SPDX-License-Identifier: MIT
"""Read the submitted VCD and export low-phase samples and measured waveforms.

Run with Python 3. Plotting additionally needs matplotlib.
The input is the actual t2-q3-window.vcd, placed beside this script.
"""
from pathlib import Path
import csv
import hashlib
import json

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "t2-q3-window.vcd"
text = SOURCE.read_text(encoding="utf-8")
scope, declarations, frames = [], {}, []
values = {}
timestamp = None
header = True
for raw in text.splitlines():
    line = raw.strip()
    parts = line.split()
    if not parts:
        continue
    if header:
        if parts[0] == "$scope":
            scope.append(parts[2])
        elif parts[0] == "$upscope":
            scope.pop()
        elif parts[0] == "$var":
            declarations[".".join(scope + [parts[4]])] = parts[3]
        elif parts[0] == "$enddefinitions":
            header = False
    elif line.startswith("#"):
        if timestamp is not None:
            frames.append((timestamp, values.copy()))
        timestamp = int(line[1:])
    elif line[0] in "bB":
        values[parts[1]] = parts[0][1:]
    elif line[0] in "01xXzZ":
        values[line[1:]] = line[0]
if timestamp is not None:
    frames.append((timestamp, values.copy()))

paths = {
    "clock": "TOP.clock",
    "cycle": "TOP.SimTop.simctrl.cycle",
    "pc": "TOP.SimTop.cpu.fetch.pc",
    "state": "TOP.SimTop.cpu.execute.divider.state",
    "count": "TOP.SimTop.cpu.execute.divider.count",
    "quotient": "TOP.SimTop.cpu.execute.divider.quotient",
    "divisor": "TOP.SimTop.cpu.execute.divider.divisor",
    "remainder": "TOP.SimTop.cpu.execute.divider.remainder",
    "req_valid": "TOP.io_obs_div_reqValid",
    "req_ready": "TOP.io_obs_div_reqReady",
    "busy": "TOP.io_obs_div_busy",
    "resp_valid": "TOP.io_obs_div_respValid",
    "done": "TOP.SimTop.cpu.execute.io_done",
    "completes": "TOP.SimTop.cpu.completes",
    "wen": "TOP.SimTop.cpu.regs.io_wen",
    "rd": "TOP.SimTop.cpu.regs.io_rd",
    "wdata": "TOP.SimTop.cpu.regs.io_wdata",
    "dmem_valid": "TOP.SimTop.cpu.io_dmem_req_valid",
}
ids = {name: declarations[path] for name, path in paths.items()}
rows = []
for time, values in frames:
    if values.get(ids["clock"]) != "0":
        continue
    row = {name: int(values[code], 2) for name, code in ids.items()}
    row["time_ps"] = time
    rows.append(row)
by_cycle = {row["cycle"]: row for row in rows}
target = [by_cycle[cycle] for cycle in range(8602, 8637)]
assert all(row["pc"] == 0x80000DA4 for row in target)
assert target[0]["req_valid"] == target[0]["req_ready"] == 1
assert target[0]["busy"] == 0
assert all(row["busy"] == 1 for row in target[1:])
assert all(not row[key] for row in target[:-1]
           for key in ("resp_valid", "done", "completes", "wen"))
assert all(row["dmem_valid"] == 0 for row in target)
response = by_cycle[8636]
assert all(response[key] == 1 for key in ("resp_valid", "done", "completes", "wen"))
assert response["rd"] == 27 and response["wdata"] == 34
assert by_cycle[8637]["pc"] == 0x80000DA8
assert by_cycle[8604]["state"] == 2 and by_cycle[8604]["count"] == 0
assert by_cycle[8604]["quotient"] == 34
assert by_cycle[8605]["quotient"] == 68 and by_cycle[8605]["count"] == 1
assert by_cycle[8606]["quotient"] == 136 and by_cycle[8606]["count"] == 2
assert all(by_cycle[c]["remainder"] == 0 for c in (8604, 8605, 8606))
assert all(row["time_ps"] == 25456 + 2 * (row["cycle"] - 8597) for row in rows)

states = {0: "Idle", 1: "Setup", 2: "Iterate", 3: "Finish"}
fields = ["cycle", "time_ps", "pc", "state", "req_valid", "req_ready", "busy",
          "resp_valid", "done", "completes", "wen", "rd", "wdata", "count",
          "quotient", "divisor", "remainder", "dmem_valid"]
with (ROOT / "t2-q3-cycles.csv").open("w", newline="", encoding="utf-8") as out:
    writer = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        if 8600 <= row["cycle"] <= 8638:
            result = {key: row[key] for key in fields}
            result["state"] = states[row["state"]]
            for key in ("pc", "wdata", "quotient", "divisor", "remainder"):
                result[key] = f"0x{row[key]:08x}"
            writer.writerow(result)
(ROOT / "t2-q3-signal-paths.json").write_text(json.dumps(paths, indent=2) + "\n")
print("PASS: actual waveform matches the request, wait, response and first two iterations.")
print("Request cycle 8602, response cycle 8636, latency 34.")
print("Source bytes:", SOURCE.stat().st_size)
print("Source SHA-256:", hashlib.sha256(SOURCE.read_bytes()).hexdigest())

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError:
    print("CSV exported. Install matplotlib to regenerate the figures.")
    raise SystemExit(0)

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False})
selected = [row for row in rows if 8600 <= row["cycle"] <= 8638]
x = [row["cycle"] for row in selected] + [8639]
fig, axes = plt.subplots(3, 1, figsize=(13, 8), sharex=True,
                         gridspec_kw={"height_ratios": [6, 1.3, 1.3]})
ax = axes[0]
lanes = [("req_valid", "req.valid"), ("req_ready", "req.ready"),
         ("busy", "busy"), ("resp_valid", "resp.valid"),
         ("done", "execute.done"), ("completes", "CPU.completes"),
         ("wen", "register write enable")]
for index, (key, label) in enumerate(lanes):
    base = (len(lanes) - index - 1) * 1.5
    y = [base + row[key] * 0.8 for row in selected]
    ax.step(x, y + [y[-1]], where="post", color="#146c94", linewidth=1.8)
    ax.axhline(base, color="#e3e8ed", linewidth=0.6, zorder=0)
ax.set_yticks([(len(lanes)-i-1)*1.5+0.4 for i in range(len(lanes))],
             [label for _, label in lanes])
ax.set_ylim(-0.5, 11)
ax.set_title("Measured DIV 34 / 1 — request in cycle 8602, response in cycle 8636",
             loc="left", fontsize=14, fontweight="bold", pad=30)
for axis in axes:
    axis.axvline(8602, color="#b35b00", linestyle="--", linewidth=1)
    axis.axvline(8636, color="#218451", linestyle="--", linewidth=1)
    axis.set_xlim(8600, 8639)
    axis.grid(axis="x", color="#e8edf2", linewidth=0.6)
    axis.set_axisbelow(True)
ax.text(8602.3, 10.6, "Request accepted", color="#984a00", fontsize=9)
ax.text(8635.6, 10.6, "Result and write-back", color="#176b3c", ha="right", fontsize=9)
for start, end, label, color in [(8600,8603,"Idle","#dce6ef"),
                                (8603,8604,"Setup","#ffe4b6"),
                                (8604,8636,"Iterate (32 steps)","#cce5f2"),
                                (8636,8637,"Finish","#cdebd9"),
                                (8637,8639,"Idle","#dce6ef")]:
    axes[1].broken_barh([(start,end-start)], (0.15,0.7), facecolors=color, edgecolors="white")
    if end-start >= 2:
        axes[1].text((start+end)/2,0.5,label,ha="center",va="center",fontsize=9)
axes[1].annotate("Setup",xy=(8603.5,0.85),xytext=(8606,1.25),
                 arrowprops={"arrowstyle":"-","color":"#777"},ha="center",fontsize=9)
axes[1].annotate("Finish",xy=(8636.5,0.85),xytext=(8633.5,1.25),
                 arrowprops={"arrowstyle":"-","color":"#777"},ha="center",fontsize=9)
axes[1].set_ylim(0,1.6)
axes[1].set_yticks([0.5],["divider state"])
axes[2].broken_barh([(8602,35)], (0.15,0.7),facecolors="#dfebf6",edgecolors="white")
axes[2].text(8619.5,0.5,"PC = 0x80000da4 throughout cycles 8602–8636",ha="center",va="center")
axes[2].text(8637.1,1.05,"next PC 0x80000da8",ha="right",fontsize=9,color="#176b3c")
axes[2].set_ylim(0,1.5)
axes[2].set_yticks([0.5],["PC hold"])
axes[2].set_xticks([8600,8602,8604,8610,8620,8630,8636,8638])
axes[2].set_xlabel("Zero-based execution cycle, read directly from SimCtrl.cycle")
fig.text(0.015,0.015,"Actual VCD low-phase samples. Step lines connect samples; they do not show within-cycle transitions.\n"
         "Write-back in cycle 8636 selects x27 and value 0x00000022. Data-memory request remains invalid throughout the division.",fontsize=9,color="#46515d")
fig.tight_layout(rect=(0,0.065,1,0.97))
fig.savefig(ROOT / "t2-q3-waveform.png", dpi=200)
fig.savefig(ROOT / "t2-q3-waveform.svg")
plt.close(fig)

early = [by_cycle[c] for c in range(8603,8607)]
fig, axes = plt.subplots(3,1,figsize=(10,6.2),sharex=True)
for ax, key, label, color in zip(axes,["quotient","count","remainder"],
                               ["quotient (hex)","count","remainder"],
                               ["#146c94","#7a4da0","#218451"]):
    xx=[r["cycle"] for r in early]+[8607]
    yy=[r[key] for r in early]
    ax.step(xx,yy+[yy[-1]],where="post",linewidth=2,color=color)
    ax.plot(xx[:-1],yy,"o",color=color,markersize=4)
    for r in early:
        value=f"0x{r[key]:08x}" if key=="quotient" else str(r[key])
        ax.annotate(value,(r["cycle"],r[key]),xytext=(5,10),textcoords="offset points",fontsize=10)
    ax.set_ylabel(label)
    ax.grid(color="#e6ebef",linewidth=0.7)
    if key=="quotient":
        ax.set_ylim(0,190)
        ax.set_yticks([34,68,136],["0x22","0x44","0x88"])
    elif key=="count":
        ax.set_ylim(-0.3,2.8)
        ax.set_yticks([0,1,2])
    else:
        ax.set_ylim(-0.5,0.8)
        ax.set_yticks([0])
axes[0].set_title("Measured register values after setup and the first two iterations",loc="left",fontweight="bold",pad=15)
axes[-1].set_xticks([8603,8604,8605,8606],
                  ["8603\nSetup", "8604\nAfter setup", "8605\nAfter iteration 1", "8606\nAfter iteration 2"])
axes[-1].set_xlim(8602.8,8607)
fig.text(0.015,0.015,"Low-phase samples after the preceding rising edge. Divisor = 1. The first two incoming bits are 0, so trial remainder = 0.",fontsize=9)
fig.tight_layout(rect=(0,0.065,1,1))
fig.savefig(ROOT / "t2-q3-iterations.png",dpi=200)
fig.savefig(ROOT / "t2-q3-iterations.svg")
plt.close(fig)
