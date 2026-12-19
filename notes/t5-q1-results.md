# T5.Q1 — Bus cost measurements

Student ID: Q36141210

Prediction commit: 2864809, pushed before the benchmark run.
Workload: qrcode-table-M, rv32im_zicsr.
Variants: Forward and EarlyBranch.
DIV_LATENCY=34, TICK_DIVISOR=1, SYNC_READ=1, RAM_WAIT=0.
No mutant.

## Prediction versus measurement

All figures below use the frozen HPM window, with 637732
retired instructions on both variants and both tasks.

| Metric | Forward | EarlyBranch |
| --- | ---: | ---: |
| T4 cycles | 941079 | 920487 |
| Predicted T5 cycles | 1158528 | 1137936 |
| Measured T5 cycles | 1158528 | 1130140 |
| Measured minus predicted | 0 | -7796 |
| Predicted CPI | 1.816638 | 1.784348 |
| Measured CPI | 1.816638 | 1.772124 |

## Event comparison

| Event | Forward predicted | Forward measured | EarlyBranch predicted | EarlyBranch measured |
| --- | ---: | ---: | ---: | ---: |
| 1 divider busy | 92548 | 92548 | 92548 | 92548 |
| 2 taken transfer | 83770 | 83770 | 83770 | 83770 |
| 3 trap | 0 | 0 | 0 | 0 |
| 4 dependency stall | 43225 | 43225 | 106402 | 106402 |
| 5 flush bubble | 167540 | 167540 | 83770 | 75975 |
| 6 instruction wait | 83770 | 83770 | 83770 | 83770 |
| 7 data wait | 133679 | 133679 | 133679 | 133679 |
| 8 other | 34 | 34 | 35 | 34 |

The data-side prediction matches exactly:
98639 RAM loads + 35040 RAM stores = 133679 waits.

The nominal one-cycle-per-redirect instruction-wait estimate
also matches: event 6 equals 83770 on both variants.

## Exact cycle accounting

Forward:
1158528 - 637732
= 92548 + 43225 + 167540 + 83770 + 133679 + 34
= 520796.

EarlyBranch:
1130140 - 637732
= 92548 + 106402 + 75975 + 83770 + 133679 + 34
= 492408.

Relative to T4:
Forward adds 83770 + 133679 = 217449 cycles.
EarlyBranch adds 83770 + 133679 - 7795 - 1 = 209653 cycles.

## Explanation of the prediction error

Forward matches every predicted event count.

EarlyBranch has 7795 fewer flush cycles and one fewer other
cycle than predicted. These account for the entire 7796-cycle
difference; instruction count and all other events match.

Event 5 counts flush-tagged bubbles that reach MEM, not a fixed
charge attached to every taken branch. In EarlyBranch, a redirect
can occur while an older memory instruction is in EX. In the
next cycle that access can hold MEM, holding the branch in EX
and absorbing a would-be flush bubble. This mechanism explains
why retaining the T4 flush count was not generally valid.

This explanation follows the pipeline control logic. Aggregate
counters establish the total reduction, but do not identify
each individual absorbed bubble. The one-cycle reduction in
other is likewise not localized to a specific cycle here;
other includes pipeline filling and serialization.

The original prediction remains unchanged. Boot instructions
are outside this benchmark region. Program timing fields have
different boundaries and are not mixed with this HPM partition.

## Evidence

- notes/t5-q1.md
- notes/t5-q1-baseline-analyze.py
- build/t5-q1-t4-baseline.log
- build/t5-q1-baseline-counts.log
- build/t5-bench.log
- build/bench/t4.csv
- build/bench/t5.csv

The complete T5 benchmark report contains 60 rows across six
configurations. All rows exited successfully.
