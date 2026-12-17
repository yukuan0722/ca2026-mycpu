# T2.Q2 — Results

Student ID Q36141210

LOOPS=1800, divider latency 34, normal model.
The prediction was committed as 680eb84 before measurement.

| Architecture | Timed cycles | Timed instret | Whole cycles | Whole instret |
| --- | ---: | ---: | ---: | ---: |
| RV32I | 880283 | 880282 | 913023 | 913023 |
| RV32IM | 874883 | 874882 | 904071 | 902507 |

Both runs passed their result checks.

The timed interval improves by 5400 cycles, or 3 cycles per loop.
Its improvement is approximately 0.61%. The timed loop executes no
division, as described in the benchmark documentation.

The RV32IM trace contains 46 division instructions. Its total waiting
time is 904071 - 902507 = 1564 = 46 * 34 cycles.

## An actual software division comparison

For the operands 8 and 10, the RV32IM run executes DIVU at PC 800012a0.
One occurrence returns its result in zero-based cycle 900497.

The RV32I run calls __udivsi3 with the same operands. One occurrence
enters in zero-based cycle 908061. The function executes 12 instructions,
including its return, or 13 instructions including the caller's call.

Disassembly shows that 10 >= 8 branches from 8000228c to 800022a0,
skipping the divisor-alignment loop. The comparison at 800022a4 skips
subtraction. The mask then becomes zero and the function returns zero.

The software operation costs 13 cycles including the call. The ordinary
hardware instruction occupies 35 cycles, including 34 waiting cycles
and one retirement cycle. Argument preparation is excluded on both sides.

For this case, software uses 22 fewer cycles. Operand sizes determine
how much work the software routine performs, while ordinary hardware
division has fixed latency.

Evidence includes t2-q2-matches.log and t2-q2-udiv-dis.log in build/.
