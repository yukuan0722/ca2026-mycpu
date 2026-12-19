# T4.Q2 — Store address hazard measurements

Student ID: Q36141210

The assigned sequence is `add a1,t1,t1; sw t1,4(a1)`. The prediction
and test program were committed and pushed as `e3615f6` before these
measurements. The original prediction remains in `notes/t4-q2.md`.

## Configuration and method

All runs use RV32IM_Zicsr, DIV_LATENCY=34, TICK_DIVISOR=1, I_WAIT=0,
D_WAIT=0 and no mutant. The program is `hazardaddr`, with 16 loop
iterations and 15 taken loop branches. Each run prints `check: PASS`.

The run stamps identify `head=e3615f6869c7+`. The plus sign indicates
uncommitted workspace changes; the prediction commit identifies the
prediction and program, rather than a clean commit of all hardware.

| PC | Instruction | Role |
| --- | --- | --- |
| 80000064 | addi t2,t2,-1 | Decrement loop counter (DEC in figures) |
| 80000068 | add a1,t1,t1 | Produce the store base address (ADD) |
| 8000006c | sw t1,4(a1) | Consume a1 as the address base (SW) |
| 80000070 | bnez t2,80000064 | Loop branch (BNE) |
| 80000074 | nop | First instruction after the loop |

The word stored is `40000e80`, the base in a1 is `80001d00`, and the
effective store address is `80001d04`. This checks an address dependency;
the stored data t1 is already available.

## Prediction versus measurement

| Metric | Stall | Forward | EarlyBranch |
| --- | ---: | ---: | ---: |
| Predicted / measured address stalls per store | 2 / 2 | 0 / 0 | 0 / 0 |
| Stores checked | 16 | 16 | 16 |
| Predicted / measured gap per taken branch | 2 / 2 | 2 / 2 | 1 / 1 |
| Taken branches checked | 15 | 15 | 15 |
| Total address stalls | 32 | 0 | 0 |
| Total taken-branch gaps | 30 | 30 | 15 |
| Predicted / measured loop interval | 126 / 126 | 94 / 94 | 79 / 79 |
| Whole-program cycles | 742 | 610 | 547 |
| Whole-program retired instructions | 391 | 391 | 391 |

Define L as the first retirement of PC 80000064 and A as the retirement
of the after-loop NOP at PC 80000074. The interval (L,A] contains 64
instructions: the remaining 63 loop instructions and the NOP. Therefore:

```text
Stall:       A - L = 206 - 80 = 64 + 16*2 + 15*2 = 126
Forward:     A - L = 156 - 62 = 64 + 16*0 + 15*2 =  94
EarlyBranch: A - L = 134 - 55 = 64 + 16*0 + 15*1 =  79
```

All local predictions match. Whole-program cycle differences also include
startup, function calls, checks and output, so they are not the isolated
cost of this loop. The final, untaken branch incurs no taken-branch gap.

## Waveform evidence: Exercise 4.2, address dependency

The figures below were extracted from the three uploaded VCD files.
They show actual stage valid/PC signals, the hazard stall signal, the
execute operand, the stored MEM result, flush signals and retire records.
A horizontal bus line without a label represents an invalid or masked
lane, not an instruction with a stale PC.

![Stall waveform](t4-q2-evidence/t4-q2-Stall-waveform.png)

In Stall, SW remains in ID with hazard stall asserted at cycles 80 and
81, while the producer moves through EX and MEM. At cycle 82, the stall
clears and WB has rd=11 (a1), value=80001d00. SW reaches EX at cycle 83
with that value and retires at 84. The ADD retires at 81, leaving two
cycles without a retire record between ADD and SW.

![Forward waveform](t4-q2-evidence/t4-q2-Forward-waveform.png)

In Forward, SW reaches EX at cycle 63 while ADD is in MEM. The latched
rs1 value is still zero, but the MEM forwarding input is valid for
rd=11 with value=80001d00; the forwarding output and execute rs1 both
equal 80001d00. SW therefore needs no dependency stall and retires at
64, immediately after the ADD at 63. This directly checks the data path,
rather than inferring forwarding from an absence of stalls alone.

![EarlyBranch waveform](t4-q2-evidence/t4-q2-EarlyBranch-waveform.png)

EarlyBranch uses the same MEM-to-EX address forwarding at cycle 56.
Its ADD and SW retire at 56 and 57 with no intervening gap.

## Waveform evidence: Exercise 4.3, branch flushes

In Stall, BNE is in EX at cycle 84; decode and EX flush are asserted.
BNE retires at 85, and the next iteration's DEC retires at 88, leaving
two cycles without retirement. Forward behaves similarly: both flush
signals assert at 64, BNE retires at 65, and the next DEC at 68.

In EarlyBranch, BNE is already resolved in ID at cycle 56. Decode flush
asserts while EX flush remains low, preserving the older SW in EX.
BNE retires at 58 and the next DEC at 60, leaving one cycle without
retirement. This is the measured one-cycle improvement per taken branch.
The counter decrement is separated from BNE sufficiently to avoid an
additional counter dependency stall in this sequence.

## Time alignment and signal limitations

The harness evaluates clock low, records retirement, then evaluates the
rising edge. Each plotted column is a settled clock-low sample before
that edge. Cycle 0 is the first such sample after reset. Successive
columns are separated by two VCD timestamp units. The VCD declares 1 ps,
but these simulator timestamps do not establish a physical CPU frequency.

Each figure's cycle numbers match the retire-log analysis. The VCDs also
contain 34 samples after the first exit signal while the harness drains
output. Those samples are excluded from program-cycle and retire counts.

`io_obs_pipe_forwardA` and `forwardB` are fixed-zero placeholders in the
probe wrapper. They cannot identify a forwarding source. Likewise the
probe's writeback PC is zero. These fields are not used to draw conclusions.
The forwarding checks use the actual `ex_rs1_f` inputs/output and execute
operand. Per-variant signal-path JSON files document every CSV column.

## Validation and reproduction

The existing golden-model replay reported:

```text
PASS hazardaddr: 391 records in 742 cycles (351 without a record), exit 0
PASS hazardaddr: 391 records in 610 cycles (219 without a record), exit 0
PASS hazardaddr: 391 records in 547 cycles (156 without a record), exit 0
```

These lines summarize the saved `build/t4-q2-cosim.log`; the original log
contains the full checker output. `build/t4-q2-analysis.log` records the
retire-log histogram checks. The VCD parser independently confirms 16
correct stores, 15 taken branches, the final untaken branch, 391 retire
records, no traps, all interval counts and the first forwarding event.
It does not replace the instruction-by-instruction golden-model replay.

From the repository root, with Python 3 and matplotlib installed:

```bash
python3 notes/t4-q2-evidence/t4-q2-waveforms.py \
  --input build --output notes/t4-q2-evidence
```

The original inputs are `build/t4-q2-{Stall,Forward,EarlyBranch}.vcd`.
The package includes PNG/SVG figures, complete per-cycle CSV exports,
source-file SHA-256 hashes, signal mappings and the reproduction script.
The CSVs retain raw values in invalid stages; use their validity columns
as the figures do. The original VCDs remain in build and are not included
in this package. Figure labels abbreviate instruction PCs using the table
above; the complete PC values remain in the CSVs.
