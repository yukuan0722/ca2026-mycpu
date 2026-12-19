# T4.Q1 — Measurement results

Student ID: Q36141210

Prediction commit: 19a8d43, pushed before measurement.

## Configuration

Forward pipeline, RV32IM_Zicsr, DIV_LATENCY=34,
TICK_DIVISOR=1, I_WAIT=4, D_WAIT=4, fetch depth 4.
Normal model, without a mutant.

The run printed the prediction guard for commit 19a8d43884.
The generated model also passed lint without warnings.

## Dhrystone counters

| Measurement | Baseline, waits 0/0 | Assigned waits 4/4 |
| --- | ---: | ---: |
| HPM cycles | 341587 | 909138 |
| HPM instret | 243041 | 243041 |
| Event 1 | 0 | 0 |
| Event 2 | 43509 | 43509 |
| Event 3 | 0 | 0 |
| Event 4 | 11500 | 11500 |
| Event 5 | 87018 | 87018 |
| Event 6 | 0 | 181539 |
| Event 7 | 0 | 386012 |
| Event 8 | 28 | 28 |

## Data-side prediction

The baseline trace contained 58000 RAM loads and 38503 RAM stores
inside the frozen counter window.

96503 accesses * 4 wait cycles = 386012.

Measured hpm7 is exactly 386012, matching the prediction.

## Instruction-side prediction and fetch depth

The nominal redirect estimate was:

4 * 43509 = 174036.

Measured hpm6 is 181539, exceeding that estimate by 7503 cycles.

The prediction already identified the fetch-capacity limitation:
a request in cycle 0 responds in cycle 4, reaches ID in cycle 5,
and releases its capacity for reuse in cycle 6.
Sustained one-request-per-cycle operation therefore needs depth 6.
The actual depth is 4.

The excess instruction waits are consistent with the limited capacity
and refill behavior. Aggregate counters alone do not identify the
cycle-by-cycle contribution of each source of those 7503 cycles.

## Exact cycle partition

909138 - 243041
= 11500 + 87018 + 181539 + 386012 + 28
= 666097.

Compared with baseline:

909138 - 341587 = 181539 + 386012 = 567551.

The instruction count and events 1, 2, 3, 4, 5 and 8 are unchanged.

## CPI and prediction error

The initial estimate was 901635 HPM cycles, or CPI 3.709806.
The measurement is 909138 HPM cycles, or CPI 3.740677.

The entire 7503-cycle estimate error equals the excess of measured
hpm6 over the nominal redirect estimate. In this run the assumed
baseline values of events 4 and 8 remained correct.

The original prediction is preserved without editing.

## Separately sampled program timing

The program reported 909064 cycles and 243020 instructions,
giving CPI 3.740696, displayed as 3.741.

These differ from the frozen HPM window because their boundaries
differ. The exact partition above uses only frozen HPM fields.

## Evidence

- build/t4-q1-baseline-counts.log
- notes/t4-q1-baseline-analyze.py
- build/t4-q1-run.log
- build/t4-q1-lint.log
- build/t4-q1.csv
- build/bench/t4.csv
