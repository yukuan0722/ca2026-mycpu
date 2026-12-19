# T4.Q3 — Counter read serialization measurements

Student ID: Q36141210. Assigned counter: mhpmcounter3.

## Prediction and measurement chronology

The derivation was written before the simulation in this working session,
but notes/t4-q3.md and the program had not been committed or pushed when
the first measurements were made. The subsequent git check showed HEAD
e3615f6 and no commit history for notes/t4-q3.md. The run stamps identify
head=e3615f6869c7+ (a dirty workspace), which is the earlier Q2 prediction
commit. Therefore this experiment does not satisfy the requirement to
push the Q3 prediction before measurement. A later commit or repeat run
cannot change this chronology. Preserve the original prediction and logs.

## Configuration and program

Program: csrloop; RV32IM_Zicsr; DIV_LATENCY=34; TICK_DIVISOR=1;
I_WAIT=0; D_WAIT=0; no mutant. All three variants were measured.
The loop reads mhpmcounter3 on every one of 16 iterations. The counter
selects divider busy and starts at 7; no division occurs in the loop.

| PC | Instruction |
| --- | --- |
| 8000006c | csrr t0,mhpmcounter3 |
| 80000070 | add a0,a0,t0 |
| 80000074 | addi t2,t2,-1 |
| 80000078 | nop |
| 8000007c | nop |
| 80000080 | bnez t2,8000006c |
| 80000084 | nop (after loop) |

Every counter read returned 7, giving a sum of 112. All runs printed
check: PASS. The NOPs separate the decrement from the branch, avoiding
an additional branch-operand hazard.

## Numerical comparison

Define L as retirement of the first CSRR and A as retirement of the
after-loop NOP. The interval (L,A] has 96 retired instructions: the
remaining 95 loop instructions and the after-loop NOP.

| Metric | Stall | Forward | EarlyBranch |
| --- | ---: | ---: | ---: |
| Whole-program cycles | 883 | 740 | 694 |
| Whole-program instret | 476 | 476 | 476 |
| L, cycle0 | 77 | 65 | 61 |
| A, cycle0 | 235 | 223 | 219 |
| Predicted / measured A-L | 158 / 158 | 158 / 158 | 158 / 158 |
| Instructions in (L,A] | 96 | 96 | 96 |
| Finite-window CPI | 1.645833 | 1.645833 | 1.645833 |
| Successive CSRR spacing, all 15 pairs | 10 | 10 | 10 |
| CSRR-to-ADD idle gap, all 16 pairs | 2 | 2 | 2 |

Steady-state CPI is 10/6 = 1.666667 for all variants. The finite window
ends after an untaken branch rather than recovering to another CSRR,
so its CPI differs. Whole-program CPI includes startup and output and
is not the isolated loop CPI.

## Measured event classification

These counts are sums of the classifier event wires in the uploaded
VCDs, sampled over exactly (L,A]. They are not inferred solely from
idle gaps, nor are they additional counter-register reads by the program.

| Event | Stall | Forward | EarlyBranch |
| --- | ---: | ---: | ---: |
| 1, divider busy | 0 | 0 | 0 |
| 2, taken transfer | 15 | 15 | 15 |
| 3, trap taken | 0 | 0 | 0 |
| 4, load-use stall | 0 | 0 | 0 |
| 5, flush bubble | 30 | 30 | 15 |
| 6, instruction wait | 0 | 0 | 0 |
| 7, data wait | 0 | 0 | 0 |
| 8, other | 32 | 32 | 47 |

The exact partition is 158 - 96 = 62 lost cycles:
32 + 30 for Stall/Forward, and 47 + 15 for EarlyBranch. Event 2 is
an occurrence count and is excluded from this sum. All event counts
match the derivation. The parser also verifies the partition on every
program cycle through the first exit signal.

## Cycle-by-cycle explanation, Exercise 4.4

![Stall serialization waveform](t4-q3-evidence/t4-q3-Stall-waveform.png)

Stall holds ADD in ID while CSRR occupies EX at cycle 76 and MEM at 77.
The behind_serial signal is asserted. The result reaches WB at 78;
ADD can then issue using write-through, reaches EX at 79 and retires
at 80. MEM counts the two resulting other bubbles at 78 and 79.
The raw hazard request also asserts during serialization, but its
event is suppressed: event 4 remains zero.

![Forward serialization waveform](t4-q3-evidence/t4-q3-Forward-waveform.png)

Forward similarly holds ADD while CSRR occupies EX at 64 and MEM at 65.
ADD issues at 66, executes at 67 and retires at 68. The other event
pulses at 66 and 67. Forwarding cannot bypass the ordering rule that
blocks every younger instruction until the CSR has committed.

![EarlyBranch serialization waveform](t4-q3-evidence/t4-q3-EarlyBranch-waveform.png)

EarlyBranch holds ADD behind CSRR through its retirement at 61.
Other pulses at 62 and 63, and ADD retires at 64. Its branch retires
at 68. The next CSRR is already in ID at 68, but serial_wait is high
because the branch still occupies MEM. CSRR issues at 69 and retires
at 71. The intervening lost MEM cycles are flush at 69 and other at 70.

Stall/Forward have two branch flush bubbles before the next CSRR and
no extra entry drain cycle there. EarlyBranch replaces one of these
flush bubbles with an entry serialization bubble. Thus each taken
iteration still takes 6 + 2 + 2 = 10 cycles on Stall/Forward, and
6 + 3 + 1 = 10 on EarlyBranch. The additional entry wait occurs for
15 taken branches, so EarlyBranch has 16*2 + 15 = 47 other cycles.

This is not a load-use stall: serialization blocks even an independent
younger instruction. The ID control signals and the event pulses in MEM
refer to different cycles, because the inserted bubbles move through
the pipeline before being classified at retirement.

## Validation and provenance

The saved golden-model replay reported agreement for every record:

| Variant | Records | Cycles | Cycles without a record | Exit |
| --- | ---: | ---: | ---: | ---: |
| Stall | 476 | 883 | 407 | 0 |
| Forward | 476 | 740 | 264 | 0 |
| EarlyBranch | 476 | 694 | 218 | 0 |

Original outputs: build/t4-q3-cosim.log, build/t4-q3-analysis.log and
build/t4-q3-{Stall,Forward,EarlyBranch}.log. The waveform parser is an
independent timing/event check; it does not replace golden-model replay.

Figures show settled clock-low samples before rising edges, as the
harness records retirement. Adjacent cycle0 columns are separated by
two VCD timestamp units. These timestamps do not establish a physical
clock frequency. Invalid stage PCs are masked in the figures; CSVs
retain raw decimal values with separate validity columns. The parser
excludes samples after the first exit signal, including output draining.

The package contains source hashes, full per-cycle CSVs, exact signal
paths, PNG/SVG figures and a Python reproduction script. Original VCDs
remain in build and are not duplicated in the package.

From the repository root, using Python 3 and matplotlib:

```bash
python3 notes/t4-q3-evidence/t4-q3-waveforms.py \
  --input build --output notes/t4-q3-evidence
```
