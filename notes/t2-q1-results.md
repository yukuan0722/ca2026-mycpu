# T2.Q1 — Measurement results

Student ID Q36141210

QR text `MYCPU Q36141210 411`

The prediction was committed and pushed as 5cf6cc4 before measurement.

## Special-case calibration

The directed program tested division and remainder by zero, and signed
division and remainder of INT_MIN by -1.

Both divider configurations produced the specified results.
Each special operation had one idle cycle before its retire record.
Both runs ended with cycles=14 and instret=10.

## Whole-program measurements

| Divider latency | cycles | instret | cycles - instret |
| --- | ---: | ---: | ---: |
| 34 | 2324681 | 2060569 | 264112 |
| 66 | 2573257 | 2060569 | 512688 |

Assuming the same ordinary and special division counts in both runs,
let N denote ordinary divisions and S denote special divisions.

    34N + S = 264112
    66N + S = 512688

Therefore,

    N = (512688 - 264112) / 32 = 7768
    S = 264112 - 34 * 7768 = 0

## Retire-log verification

| Instruction | Count |
| --- | ---: |
| DIV | 1131 |
| DIVU | 48 |
| REM | 6541 |
| REMU | 48 |
| Total | 7768 |

All 7768 division instructions had exactly 34 idle cycles before
retirement. No idle cycles occurred before other instructions,
and there were no trailing idle cycles.

    7768 * 34 = 264112

The trace confirms the counts inferred from the whole-run counters.
Instret was identical between the two configurations for this text.
Unlike cases where printed counter values change the formatting path,
these two runs had no difference in their total instruction count.

## Local evidence

- notes/t2-q1-special.S
- build/t2-q1-special34-retire.log
- build/t2-q1-special66-retire.log
- build/t2-q1-build.log
- build/t2-q1-34.log
- build/t2-q1-66.log
- build/t2-q1-34-retire.log
- build/t2-q1-counts.log
