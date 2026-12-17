# T2 — RV32IM processor with a multiplier and an iterative divider

Student ID Q36141210
Repository [yukuan0722/ca2026-mycpu](https://github.com/yukuan0722/ca2026-mycpu)
Implementation [82c3fe6f4714](https://github.com/yukuan0722/ca2026-mycpu/commit/82c3fe6f4714e3b6871cb26ea4ad0f3678b76ca2)

This report covers the local implementation, debugging, validation and assigned
experiments for T2. The four implementation files and their Git review have
been pushed. The final publication still needs the evidence directory uploaded,
the HackMD page checked for public reading, and a successful CI run confirmed.

## 1. Implementation and development

T2 reuses T1's fetch, memory access, write-back and device bus. It adds the
eight M instructions and selects the execute result from the ALU, multiplier
or divider. Multiplication is combinational. Ordinary division responds
34 cycles after request acceptance, or 66 in the two-cycle-per-bit version.
Division by zero and signed overflow respond after one cycle in both versions.

| Exercise | Implementation decision | Pinned source |
| --- | --- | --- |
| 2.1 | Preserve the bootcamp ALU controls when translating instruction kinds. Add exact M patterns and distinguish ALU, multiplication and division results. | [Decode.scala](https://github.com/yukuan0722/ca2026-mycpu/blob/82c3fe6f4714/2-rv32im/src/main/scala/mycpu/rv32im/Decode.scala) |
| 2.2 | Extend each operand to 33 bits and share one signed multiplier. Return the low or high 32-bit half. | [Multiplier.scala](https://github.com/yukuan0722/ca2026-mycpu/blob/82c3fe6f4714/2-rv32im/src/main/scala/mycpu/rv32im/Multiplier.scala) |
| 2.3 | Form a 33-bit trial remainder, compare and subtract, then shift the next quotient bit into the quotient register. | [Divider.scala](https://github.com/yukuan0722/ca2026-mycpu/blob/82c3fe6f4714/2-rv32im/src/main/scala/mycpu/rv32im/Divider.scala) |
| 2.4 | Handle the specified special results, divide operand magnitudes, and restore the quotient or remainder sign. | Same divider source |
| 2.5 | Use Idle, Setup, Iterate and Finish. Gate request readiness and response validity with kill. | Same divider source |
| 2.6 | Report a division as done only when its response is valid. | [Execute.scala](https://github.com/yukuan0722/ca2026-mycpu/blob/82c3fe6f4714/2-rv32im/src/main/scala/mycpu/rv32im/Execute.scala) |

During compilation I corrected Scala comments written with `#` instead of
`//`, misspellings such as `cpoy`, a missing argument comma, and identifier
capitalization. These failures occurred before functional testing.

The multiplier, divider and model tests then passed. The first execute/core
stall test batch ran 16 tests, with 3 passing and 13 failing. The first
T2CpuSpec failure showed retirement in division cycle 0, when retirement was
expected to remain false. The initial completion expression incorrectly used
the divider's request readiness. After changing it to response validity,
the same three suites passed. Sections 6 and 7 give the cycle evidence.

### Important datapath choices

For MULH both operands are signed. For MULHSU only a is signed. For MULHU
both are unsigned. The implementation zero-extends both operands for MUL,
which preserves the low 32 product bits regardless of signed interpretation.

```scala
val aSigned = (io.op === MulOp.Mulh) || (io.op === MulOp.Mulhsu)
val bSigned = io.op === MulOp.Mulh
val aExt = Cat(aSigned && io.a(31), io.a).asSInt
val bExt = Cat(bSigned && io.b(31), io.b).asSInt
val fullProduct = (aExt * bExt).asUInt
val product = fullProduct(63, 0)
io.result := Mux(io.op === MulOp.Mul, product(31, 0), product(63, 32))
```

The extra bit preserves negative signed values while representing every
32-bit unsigned value as a nonnegative signed value. The output selection
returns high bits for MULH, MULHSU and MULHU. One existing Chinese inline
comment in the source is imprecise; the expression above defines the behavior.

In the divider, the trial remainder retains the carry from shifting before
comparison. The two-cycle version saves the trial comparison and difference
in its first cycle, then commits them in the second. `commit_phase` therefore
separates the two cycles of each iteration. Setup clears this phase register.

## 2. Validation

All normal tests used an empty MUTANT setting. The full `make test` command
returned success after 782 seconds. The table records the observed outcomes
without substituting reference output for the actual logs.

| Check | Actual result | Evidence file |
| --- | --- | --- |
| MulSpec, DivSpec, IssMSpec | Command succeeded | t2-unit.log |
| T2ExecuteSpec, T2CpuSpec, StallSpec after correction | All tests passed | t2-stall-after.log |
| Full task test | Command succeeded | t2-test.log |
| RV32UI baseline | 40/40 passed | t2-riscv-tests-baseline.log |
| RV32UM baseline | 8/8 passed | Same baseline log |
| Expected program outputs | 16 programs passed | t2-programs.log |
| rv32emu comparison | 16 programs passed | t2-rv32emu.log |
| UART echo | 62 bytes in order in both console modes | t2-uart.log |
| Retire co-simulation | 13 programs agreed with the golden model | t2-cosim.log |
| Lint | No warnings for both divider configurations | t2-lint.log, t2-lint66.log |
| Assembly quiz | All 21 routines correct, combined score 75.9/100 | t2-quiz.log |
| Benchmark | 30 rows in three configurations, all exit 0 | t2.csv, t2-bench.log |

UART console mode took 16731 cycles and retired 16595 instructions.
PUTC console mode took 11768 cycles and retired 11632 instructions.
JIT intentionally returned 42 and was accepted by the program and model checks.

### Whole RV32IM runs with the 34-cycle divider

| Program | cycles | instret | cycles without retirement |
| --- | ---: | ---: | ---: |
| add | 570 | 570 | 0 |
| lw | 355 | 355 | 0 |
| beq | 211 | 211 | 0 |
| fibonacci | 2552640 | 2552640 | 0 |
| quicksort | 26150 | 25606 | 544 |
| sb | 14661 | 10037 | 4624 |
| strings | 13602 | 8570 | 5032 |
| muldiv | 176920 | 92354 | 84566 |
| jit | 792 | 792 | 0 |
| qrcode | 3704176 | 3205294 | 498882 |
| dhrystone | 272217 | 270653 | 1564 |
| duremark | 941560 | 938432 | 3128 |
| quiz-arith | 5267497 | 4987201 | 280296 |
| quiz-sine | 5311234 | 5308106 | 3128 |
| quiz-nn | 4228481 | 4220457 | 8024 |
| quiz-enc | 4426477 | 4422737 | 3740 |

Co-simulation checked every retire record of the 13 nontrivial programs,
including their waiting cycles. This checks the architectural result and
the cycle in which the instruction completes.

### Negative tests

The task Makefile lists four mutants. Each failed because of a functional
mismatch, and the baseline passed both instruction suites.

| Mutant | RV32UI passed | RV32UM passed | Example mismatch |
| --- | ---: | ---: | --- |
| sra | 37/40 | 8/8 | SRAI wrote 7ffff800 instead of fffff800 at PC 80000018. |
| no-sign-fix | 40/40 | 6/8 | DIV wrote 3 instead of -3 at PC 80000024. |
| mulh-unsigned | 40/40 | 7/8 | MULH wrote 7fffc000 instead of 00004000 at PC 80000084. |
| no-div-stall | 40/40 | 4/8 | DIV wrote 0 instead of 3 at PC 8000000c. |

All four make commands returned 2 because the tests rejected the injected
faults. Logs are named `t2-riscv-tests-<mutant>.log`; their summary is
`t2-mutants-summary.log`.

## 3. Benchmark and quiz costs

The benchmark command was

```bash
make -C 2-rv32im bench MUTANT= \
  BENCH_CONFIGS="34/rv32i 34/rv32im 66/rv32im"
```

The table gives the timed interval's cycles / instret. The complete CSV
also records whole-run counters, CPI, score and exit status.

| Workload | 34 / RV32I | 34 / RV32IM | 66 / RV32IM |
| --- | ---: | ---: | ---: |
| dhrystone | 244583 / 244582 | 243083 / 243082 | 243083 / 243082 |
| duremark | 1909742 / 1909844 | 921043 / 921145 | 921043 / 921145 |
| qrcode-table-L | 1071315 / 1071306 | 722306 / 630123 | 809058 / 630123 |
| qrcode-table-M | 1061134 / 1061125 | 730274 / 637717 | 817378 / 637717 |
| qrcode-table-Q | 1455952 / 1455943 | 959320 / 825487 | 1085272 / 825487 |
| qrcode-table-H | 1881639 / 1881630 | 1200144 / 1023199 | 1366672 / 1023199 |
| qrcode-bitwise-L | 1136205 / 1136196 | 787187 / 695004 | 873939 / 695004 |
| qrcode-bitwise-M | 1170105 / 1170096 | 839236 / 746679 | 926340 / 746679 |
| qrcode-bitwise-Q | 1576484 / 1576475 | 1079847 / 946014 | 1205799 / 946014 |
| qrcode-bitwise-H | 1972512 / 1972503 | 1291021 / 1114076 | 1457549 / 1114076 |

DureMark's timed interval improves by about 2.07 times with M. Its score
changes from 10472 to 21714 DureMark/MHz * 1000. Dhrystone improves only
slightly, from 1163 to 1170 DMIPS/MHz * 1000. Slower division increases
the QR computation cost while leaving these timed Dhrystone and DureMark
intervals unchanged. Their whole runs still include divisions outside
the timed interval.

For the default table-based QR run, whole-run instret changes from 3205294
to 3205316 on the slow divider. Printing changed performance values can
change the formatting path. Q1 therefore checks equality of instruction
counts for the assigned text instead of assuming it.

### Assembly quiz

The existing RV32I assembly routines were reused. The combined quiz score
was 75.9/100. This is the quiz score, rather than the grade for all of T2.
Each routine's measured cycle count equaled its instruction count.

| Routine | My cycles | Classification | Base / best / compiled targets |
| --- | ---: | --- | --- |
| mulu | 33543 | correct | 17497 / 12649 / 34119 |
| qmul15 | 17338 | base | 19045 / 12946 / 60887 |
| udivmod | 54482 | correct | 32964 / 18993 / 51132 |
| isqrt | 34306 | correct | 17446 / 12040 / 28798 |
| smin | 858 | correct, correctness-only | 1150 / 474 / 474 |
| clz5 | 16663 | correct | 3395 / 2295 / 32254 |
| mk_i | 1917 | correct, correctness-only | 2109 / 1917 / 1917 |
| mk_s | 2685 | correct, correctness-only | 3069 / 2493 / 2493 |
| mk_b | 3837 | correct | 4413 / 3645 / 3837 |
| mk_j | 3453 | correct | 3837 / 2685 / 3261 |
| mk_u | 1149 | correct, correctness-only | 1341 / 1149 / 1149 |
| rank | 1534 | best | 3262 / 1534 / 14398 |
| slot | 1342 | best | 1726 / 1342 / 10558 |
| state_copy | 33982 | base | 38398 / 15358 / 53566 |
| mul16 | 7344 | base | 21694 / 6521 / 34134 |
| net | 345867 | base | 572352 / 253997 / 450075 |
| dfs | 52762 | best | 80776 / 52762 / 57111 |
| f32_to_bf16 | 1532 | best | 1532 / 1532 / 2888 |
| fold | 2012 | correct, correctness-only | 2301 / 2111 / 2204 |
| mulq15 | 8976 | base | 12788 / 6391 / 22306 |
| sinq | 63322 | base | 79538 / 28492 / 142935 |

Correctness-only entries are marked with an asterisk in the original output.
Compiled C already reaches the reference for these entries, so correctness
earns half a share. The simple bit-by-bit division and leading-zero routines
remain slower than their base targets.

## 4. Q1 — Inferring division counts

The assigned text was `MYCPU Q36141210 411`. The prediction was committed
and pushed as [5cf6cc4](https://github.com/yukuan0722/ca2026-mycpu/commit/5cf6cc4)
before measurement. The prediction allowed for a possible instruction-count
change caused by printing different performance values.

First, a directed program measured DIVU and REMU with 13 and 0, and DIV
and REM with INT_MIN and -1. Both models produced the specified results,
each after one idle cycle. Both runs had cycles=14 and instret=10.

The assigned QR program was built once and run on both models.

```bash
make -C software qrcode ARCH=rv32im \
  QR_TEXT='MYCPU Q36141210 411' BUILD=../build/t2-q1
make -C 2-rv32im sim DIV_LATENCY=34 MUTANT= \
  ELF=../build/t2-q1/sw/mycpu/rv32im/qrcode.elf \
  SIM_ARGS=+retire-log=../build/t2-q1-34-retire.log
make -C 2-rv32im sim DIV_LATENCY=66 MUTANT= \
  ELF=../build/t2-q1/sw/mycpu/rv32im/qrcode.elf
```

| Latency | Whole cycles | Whole instret | Waiting cycles |
| --- | ---: | ---: | ---: |
| 34 | 2324681 | 2060569 | 264112 |
| 66 | 2573257 | 2060569 | 512688 |

Assuming shared ordinary and special division counts N and S gives

```text
34N + S = 264112
66N + S = 512688
N = (512688 - 264112) / 32 = 7768
S = 264112 - 34 * 7768 = 0
```

The 34-cycle trace independently confirms 1131 DIV, 48 DIVU, 6541 REM
and 48 REMU instructions, totaling 7768. Every one has 34 idle cycles.
There are no waits before other instructions and no trailing waits.
Thus the inferred ordinary and special counts agree with the trace.

Both whole runs have identical instret for this text. The equal total
alone does not prove every control-flow detail is identical. The divider
does not change architectural arithmetic results, and the measured trace
counts provide the independent check of the inference used here.

Results were committed as [680eb84](https://github.com/yukuan0722/ca2026-mycpu/commit/680eb84).

## 5. Q2 — When software division is faster

The assigned loop count was 1800. The prediction was committed and pushed
as [680eb84](https://github.com/yukuan0722/ca2026-mycpu/commit/680eb84).

```bash
for arch in rv32i rv32im; do
  make -C software dhrystone LOOPS=1800 ARCH="$arch" CONSOLE_UART=0 \
    BUILD=../build/t2-q2
  make -C 2-rv32im sim DIV_LATENCY=34 ARCH="$arch" MUTANT= \
    UART_DIVIDER=16 RAM_BYTES=4194304 \
    ELF="../build/t2-q2/sw/mycpu/${arch}/dhrystone.elf" \
    SIM_ARGS="+retire-log=../build/t2-q2-${arch}-retire.log"
done
```

| Architecture | Timed cycles | Timed instret | Whole cycles | Whole instret |
| --- | ---: | ---: | ---: | ---: |
| RV32I | 880283 | 880282 | 913023 | 913023 |
| RV32IM | 874883 | 874882 | 904071 | 902507 |

Both runs printed check PASS. The timed interval saves 5400 cycles,
or three cycles per loop, about 0.61%. The timed Dhrystone loop executes
no division according to the benchmark's documented analysis. Startup,
checking and output are included in the whole-run counters. The RV32IM
trace contains 46 division instructions and its total wait is
`904071 - 902507 = 1564 = 46 * 34` cycles.

### An operand pair from the actual traces

A DIVU at PC `0x800012a0` divides 8 by 10, returning in cycle 900497.
The RV32I trace includes `__udivsi3` with these same operands, entering
in cycle 908061. Tracing its execution counts 12 function instructions,
including return. Adding the caller's call gives 13 instructions and cycles.

The actual disassembly labels this entry `__hidden___udivsi3`.

| Executed address | Action for operands 8 and 10 |
| --- | --- |
| 80002278 | Copy divisor 10 to a2. |
| 8000227c | Copy dividend 8 to a1. |
| 80002280 | Prepare the all-ones quotient for division by zero. |
| 80002284 | Divisor is nonzero, so continue. |
| 80002288 | Set quotient mask a3 to 1. |
| 8000228c | 10 >= 8, so jump to 800022a0 and skip alignment. |
| 800022a0 | Set quotient a0 to zero. |
| 800022a4 | 8 < 10, so skip subtraction. |
| 800022b0 | Shift mask to zero. |
| 800022b4 | Shift divisor. |
| 800022b8 | Zero mask ends the loop. |
| 800022bc | Return zero. |

The hardware instruction occupies 35 cycles including its 34 wait cycles
and retirement. The software operation including call costs 13, saving
22 cycles for this case. Operand preparation is excluded on both sides.
Software skips the alignment loop and executes only one quotient-bit test
when the dividend is smaller than the divisor. The software cost depends
on the operand sizes, while the ordinary hardware latency is fixed.

The analyzer reported 30 matching pairs because repeated identical operands
can pair with more than one occurrence. That figure is not a unique division
count. Results and the Q3 prediction were committed as
[eedb246](https://github.com/yukuan0722/ca2026-mycpu/commit/eedb246).

## 6. Q3 and detailed exercise evidence

The following sections give measured waveform evidence for the iteration,
handshake and core completion exercises. Source links are pinned to the
implementation commit in Section 1.

### Run and instruction selection

The selected instruction is the second division of the Q1 QR run.

| Item | Measured value |
| --- | --- |
| Program text | `MYCPU Q36141210 411` |
| Divider configuration | 34-cycle, normal model |
| PC | `0x80000da4` |
| Instruction word | `0x031dcdb3` |
| Instruction | `div s11, s11, a7` |
| Dividend | 34 |
| Divisor | 1 |
| Destination | x27, also called s11 |
| Request acceptance | Cycle 8602 |
| Response | Cycle 8636 |
| Result | `0x00000022`, or 34 |
| Following PC | `0x80000da8` in cycle 8637 |

```bash
make -C 2-rv32im sim \
  DIV_LATENCY=34 ARCH=rv32im MUTANT= \
  UART_DIVIDER=16 RAM_BYTES=4194304 \
  ELF=../build/t2-q1/sw/mycpu/rv32im/qrcode.elf \
  SIM_ARGS="+trace=../build/t2-q3.fst +trace-start=8597"
```

The full run again ended with `cycles=2324681 instret=2060569`, matching Q1.
The extracted VCD contains 160 timestamp groups and 80 low-phase samples.
Its first timestamp is 25456 ps and its last is 25615 ps.

Cycle numbers are read directly from `TOP.SimTop.simctrl.cycle` in the waveform.
The low-phase samples also satisfy `time_ps = 25456 + 2 * (cycle - 8597)`.
The VCD timescale is 1 ps. These simulator timestamps are not a measured
physical CPU frequency.

### Request, waiting and response

![Measured request, wait and response](t2-q3-waveform.png)

The table below reports actual low-phase samples. PC remains `0x80000da4`
in every row from cycle 8602 through 8636.

| Cycle | State | req.valid | req.ready | busy | resp.valid | done | completes | Register write enable |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8602 | Idle | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 8603 | Setup | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| 8604 | Iterate | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| 8605 | Iterate | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| 8606 | Iterate | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| 8607–8635 | Iterate | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| 8636 | Finish | 1 | 0 | 1 | 1 | 1 | 1 | 1 |
| 8637 | Idle, following instruction | 0 | 1 | 0 | 0 | 1 | 1 | 0 |

In cycle 8602, both request valid and ready are high. The rising edge accepts
the operands and enters Setup. Although the request is accepted, `done` and
`completes` remain low and the PC does not advance.

In cycles 8603 through 8635 the divider is busy. Request valid stays high
because the core still holds the same instruction. Request ready stays low,
preventing the request from being accepted again. The data-memory request
is invalid throughout cycles 8602 through 8636.

Cycle 8636 presents the valid response. The register write enable is high,
the destination is x27 and the write data is `0x00000022`. The next rising
edge writes the result and advances the PC. Cycle 8637 therefore shows
`0x80000da8` and an idle divider.

There are 34 waiting cycles, 8602 through 8635 inclusive, followed by the
retirement cycle 8636. The request-to-response latency is `8636 - 8602 = 34`.
The full instruction occupies 35 cycles including its retirement cycle.

### Setup and the first two iterations

![Measured divider registers](t2-q3-iterations.png)

Both operands are positive, so setup preserves their magnitudes.

| Cycle | Point observed | count | quotient | divisor | remainder |
| --- | --- | ---: | --- | --- | --- |
| 8604 | After setup | 0 | `0x00000022` | `0x00000001` | `0x00000000` |
| 8605 | After iteration 1 | 1 | `0x00000044` | `0x00000001` | `0x00000000` |
| 8606 | After iteration 2 | 2 | `0x00000088` | `0x00000001` | `0x00000000` |

For iteration 1, bit 31 of `0x00000022` is zero. The trial remainder is
`(0 << 1) | 0 = 0`. Since `0 < 1`, subtraction is not taken. The new quotient
bit is zero, giving `(0x00000022 << 1) | 0 = 0x00000044`.

For iteration 2, bit 31 of `0x00000044` is also zero. The same comparison
leaves the remainder at zero and produces quotient `0x00000088`.

The intermediate quotient register combines unprocessed dividend bits and
quotient bits already found. It is not yet the completed mathematical quotient.
After 32 iterations the result is `0x00000022` and the remainder is zero.

### Exercise 2.3 — Iteration design decision

The trial remainder is formed as `Cat(remainder, quotient(31))`, retaining
33 bits for the shift before comparison. The comparison decides whether
the divisor can be subtracted and supplies the next quotient bit. Keeping
the extra bit avoids losing a carry before the unsigned comparison.
The measured first two iterations above match the hand calculation.

### Exercises 2.5 and 2.6 — Handshake and core stall

Request readiness and response validity serve different purposes. In the
original Execute implementation, the completion expression was

```scala
io.done := !io.m.div || divider.io.req.ready
```

The recorded pre-fix T2CpuSpec failure showed `retire=true` when false was
expected in the first division cycle, cycle 3 of that test run. The pre-fix
batch had 13 failed tests out of 16. StallSpec also showed `1000 / 7`
writing zero instead of `0x8e`.

The corrected expression is

```scala
io.done := !io.m.div || divider.io.resp.valid
```

The same three suites passed after the correction. The present waveform
directly confirms that completion stays low until the response cycle.
The original failure log is `build/t2-stall-before.log`; the successful
rerun is `build/t2-stall-after.log`.

If CPU `completes` ignored execute-stage `done`, the first division cycle
could retire before any response. The most direct failing spec would be
T2CpuSpec's check that PC, register writes and retirement remain held during
the division. Its first division is checked from cycle 3 of its test run.
T2ExecuteSpec alone could still pass if Execute remained correct and only
the CPU completion expression were changed. This is a counterfactual
analysis; that additional CPU edit was not made for this waveform.

### Reproduction and provenance

`analyze_t2_q3.py` parses the actual input, checks the observations with
assertions, exports `t2-q3-cycles.csv` and records the exact signal paths in
`t2-q3-signal-paths.json`. With matplotlib installed it regenerates both
PNG and SVG figures. Place the original VCD beside the script and run

```bash
python3 analyze_t2_q3.py
```

The source waveform contains a run stamp naming `eedb246df2ea+`, recording
local modifications during the run. The implementation was subsequently
formatted and committed as `82c3fe6f4714`, with its Git review pushed. The
waveform is from the tested tree before that source commit. No post-commit
waveform run is claimed here.
The run guard's `T1.Q2` stamp comes from the explicit RAM parameter. The
separate Q3 prediction is identified by commit `eedb246` above.

The figures are derived waveforms, rather than screenshots of GTKWave.
The VCD and numeric samples remain the measurement evidence.

The parsed input is 101681 bytes. Its SHA-256 is
`ac31f76e109e5024027b06bf16ec3df5b813c335d57f83dd94b11e6c9d723e23`.


## 7. Evidence and publication

The [implementation commit](https://github.com/yukuan0722/ca2026-mycpu/commit/82c3fe6f4714)
contains Decode.scala, Multiplier.scala, Divider.scala and Execute.scala.
The remote review note was confirmed after the push.

The intended public evidence directory is
[notes/t2-evidence](https://github.com/yukuan0722/ca2026-mycpu/tree/main/notes/t2-evidence).
It becomes accessible after the evidence files are committed and pushed.
The report uses files in that directory, including the original output logs,
benchmark CSV, bootcamp patch, selected VCD and derived figures.

The bootcamp patch is reused from the completed bootcamp work. ACT4 is not
part of this T2 validation; it starts at T3. Full large retire logs remain
local, while compact trace evidence and numeric samples accompany the report.

At draft preparation, GitHub returned no Actions runs for main. Local Git
hooks passing does not establish a successful remote CI run. The workflow
and the public HackMD reading permission must be checked before submission.
Whole-assignment video and form requirements are separate from the local
T2 implementation and experiment results documented here.

### Recorded validation commands

Run from the repository root. Each command's output is retained separately.
The four mutant commands are expected to return a test failure.

```bash
make -C 2-rv32im test
make -C 2-rv32im verilator DIV_LATENCY=34 MUTANT=
make -C 2-rv32im test-programs DIV_LATENCY=34 ARCH=rv32im MUTANT=
make -C 2-rv32im check-rv32emu DIV_LATENCY=34 ARCH=rv32im MUTANT=
make -C 2-rv32im check-uart DIV_LATENCY=34 ARCH=rv32im MUTANT=
make -C 2-rv32im cosim-programs DIV_LATENCY=34 ARCH=rv32im MUTANT=
make -C 2-rv32im lint DIV_LATENCY=34 MUTANT=
make -C 2-rv32im lint DIV_LATENCY=66 MUTANT=
make -C 2-rv32im test-riscv-tests DIV_LATENCY=34 MUTANT=
make -C 2-rv32im test-riscv-tests DIV_LATENCY=34 MUTANT=sra
make -C 2-rv32im test-riscv-tests DIV_LATENCY=34 MUTANT=no-sign-fix
make -C 2-rv32im test-riscv-tests DIV_LATENCY=34 MUTANT=mulh-unsigned
make -C 2-rv32im test-riscv-tests DIV_LATENCY=34 MUTANT=no-div-stall
make -C 2-rv32im quiz DIV_LATENCY=34 MUTANT=
```
