# T3.Q2 — Measurement results

Student ID: Q36141210

Prediction commit: 5cc21ed, pushed before measurement.

## Configuration

Original irqtrap and perf programs, RV32IM_Zicsr.
DIV_LATENCY=34, TICK_DIVISOR=1 and 57, normal models.
The same ELF was used for both timer configurations.

## Whole-run comparison

| Program | Divisor | Cycles | Instret |
| --- | ---: | ---: | ---: |
| irqtrap | 1 | 35528 | 31550 |
| irqtrap | 57 | 687969 | 516032 |
| perf | 1 | 17028 | 12846 |
| perf | 57 | 17028 | 12846 |

The prediction was approximately 690000 cycles.
The measured irqtrap count is 2031 lower, an error of about 0.3%.

## Timer placement and output

The checksum remains 88080046. Both runs report six initial ticks,
two additional ticks, final mie=0, mip.MTIP=1 and no bad causes.

The computation-interrupt count changes from 6 to 0.
At divisor 57, the first interrupt occurs in cycle 85500, after the
checksum has completed. The first six interrupts occur at multiples
of 85500 and interrupt the busy-wait loop at PC 0x80000268.

The observed mtime reads match floor(cycle0 / TICK_DIVISOR).

## WFI waits

| WFI | Divisor 1 | Divisor 57 |
| --- | ---: | ---: |
| First | 1485 | 85482 |
| Second | 1465 | 85427 |
| Total | 2950 | 170909 |

One nominal period is 1500 cycles at divisor 1 and 85500 at divisor 57.
WFI starts after the timer is armed. Handler execution and the phase of
the divided clock affect how much of the period remains.

The nominal increase for two periods is 168000 cycles.
The measured WFI increase is 167959, 41 cycles less.

For divisor 57, WFI retires in cycles 598956 and 684456.
The corresponding interrupts follow in cycles 598958 and 684458:
WFI wakes with MIE clear, then the following instruction enables MIE.

## Exact whole-run accounting

Divisor 1:
35528 - 31550 = 1020 + 2950 + 8 = 3978.

Divisor 57:
687969 - 516032 = 1020 + 170909 + 8 = 171937.

Both traces contain 30 completed division or remainder operations,
each with 34 waiting cycles. Both have eight traps and no other idle cycles.

The total increase is:
687969 - 35528 = 652441
= (516032 - 31550) + (170909 - 2950)
= 484482 + 167959.

The instruction increase is primarily busy-wait loop execution while
waiting for the first six interrupts. Handler paths also change because
the interrupts no longer occur during computation.

## Why perf is unchanged

All perf output and whole-run counts are unchanged.

Its measured window has mcycle=3552, minstret=1410,
event 1=2142 and event 2=128. Events 3 through 8 are zero.

3552 - 1410 = 2142 = 63*34.

Changing the CLINT tick rate changes neither CPU instruction timing nor
divider latency. This program uses no timer interrupts or WFI.

## Golden-model comparison

All 16 selected programs passed co-simulation at divisor 57.

The replay samples hardware counter values and pending-interrupt timing,
checks their constraints, and independently applies the instruction,
CSR and trap rules. It does not require one timer tick per retired
instruction. The changed interrupt placement therefore still agrees.

Exact tick timing is additionally supported by the CLINT tests and
the observed mtime readings in this experiment.

## Recorded output: t3-q2-irqtrap-tick1.log

```text
make: Entering directory '/home/lin/ca2026/ca2026-mycpu/3-csr-trap'
/home/lin/ca2026/ca2026-mycpu/build/t3/Vsim +elf=../build/sw/mycpu/rv32im_zicsr/irqtrap.elf +max-cycles=500000000 +stamp='id=Q36141210 email=linmusic2017@gmail.com head=5cc21ed961f5+ nonce=eab8d050e093' +retire-log=../build/t3-q2-irqtrap-tick1-retire.log
checksum: 88080046
ticks: 6
wfi: 2 more ticks, woken at least twice
mie: 00000000, mip.MTIP: 1, bad causes: 0
perf: 6 of 8 ticks landed in the checksum
cycles=35528 instret=31550
make: Leaving directory '/home/lin/ca2026/ca2026-mycpu/3-csr-trap'
```

## Recorded output: t3-q2-perf-tick1.log

```text
make: Entering directory '/home/lin/ca2026/ca2026-mycpu/3-csr-trap'
/home/lin/ca2026/ca2026-mycpu/build/t3/Vsim +elf=../build/sw/mycpu/rv32im_zicsr/perf.elf +max-cycles=500000000 +stamp='id=Q36141210 email=linmusic2017@gmail.com head=5cc21ed961f5+ nonce=0c29eb040ba8' +retire-log=../build/t3-q2-perf-tick1-retire.log
work: 50cc2483
perf: mcycle 3552
perf: minstret 1410
perf: event 1 (divider busy) 2142
perf: event 2 (taken branch or jump) 128
perf: event 3 (trap taken) 0
perf: event 4 (load-use stall) 0
perf: event 5 (flush bubble) 0
perf: event 6 (I-side wait) 0
perf: event 7 (D-side wait) 0
perf: event 8 (other) 0
partition: mcycle - minstret equals the sum of events 1, 4, 5, 6, 7, 8
traps in the loop: 0
taken branches counted: yes
cycles=17028 instret=12846
make: Leaving directory '/home/lin/ca2026/ca2026-mycpu/3-csr-trap'
```

## Recorded output: t3-q2-irqtrap-tick57.log

```text
make: Entering directory '/home/lin/ca2026/ca2026-mycpu/3-csr-trap'
  PREDICT T3.Q2: notes/t3-q2.md at 5cc21ed961, pushed
/home/lin/ca2026/ca2026-mycpu/build/t3-tick57/Vsim +elf=../build/sw/mycpu/rv32im_zicsr/irqtrap.elf +max-cycles=500000000 +stamp='id=Q36141210 email=linmusic2017@gmail.com head=5cc21ed961f5+ nonce=045e2a7c6b4d pred=T3.Q2@5cc21ed961' +retire-log=../build/t3-q2-irqtrap-tick57-retire.log
checksum: 88080046
ticks: 6
wfi: 2 more ticks, woken at least twice
mie: 00000000, mip.MTIP: 1, bad causes: 0
perf: 0 of 8 ticks landed in the checksum
cycles=687969 instret=516032
make: Leaving directory '/home/lin/ca2026/ca2026-mycpu/3-csr-trap'
```

## Recorded output: t3-q2-perf-tick57.log

```text
make: Entering directory '/home/lin/ca2026/ca2026-mycpu/3-csr-trap'
  PREDICT T3.Q2: notes/t3-q2.md at 5cc21ed961, pushed
/home/lin/ca2026/ca2026-mycpu/build/t3-tick57/Vsim +elf=../build/sw/mycpu/rv32im_zicsr/perf.elf +max-cycles=500000000 +stamp='id=Q36141210 email=linmusic2017@gmail.com head=5cc21ed961f5+ nonce=6609afbe97f3 pred=T3.Q2@5cc21ed961' +retire-log=../build/t3-q2-perf-tick57-retire.log
work: 50cc2483
perf: mcycle 3552
perf: minstret 1410
perf: event 1 (divider busy) 2142
perf: event 2 (taken branch or jump) 128
perf: event 3 (trap taken) 0
perf: event 4 (load-use stall) 0
perf: event 5 (flush bubble) 0
perf: event 6 (I-side wait) 0
perf: event 7 (D-side wait) 0
perf: event 8 (other) 0
partition: mcycle - minstret equals the sum of events 1, 4, 5, 6, 7, 8
traps in the loop: 0
taken branches counted: yes
cycles=17028 instret=12846
make: Leaving directory '/home/lin/ca2026/ca2026-mycpu/3-csr-trap'
```

## Recorded output: t3-q2-analysis.log

```text

TICK_DIVISOR=1; cycle numbers are zero-based
cycles=35528, instret=31550, difference=3978
Division wait histogram: {34: 30}
completed division waits: 1020
WFI waits: 2950
trap cycles: 8
other idle cycles: 0
Verified mtime = cycle0 // TICK_DIVISOR
Interrupts (cycle0, PC, cause:tval): [(1555, '8000024c', '80000007:00000000'), (3094, '80000234', '80000007:00000000'), (4633, '80000240', '80000007:00000000'), (6172, '8000024c', '80000007:00000000'), (7711, '80000234', '80000007:00000000'), (9250, '80000240', '80000007:00000000'), (30479, '800002e0', '80000007:00000000'), (32017, '800002e0', '80000007:00000000')]
WFI 1: first cycle0=28992, retirement cycle0=30477, waiting cycles=1485
pc=800002d8 inst=10500073 next=800002dc rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
WFI 2: first cycle0=30550, retirement cycle0=32015, waiting cycles=1465
pc=800002d8 inst=10500073 next=800002dc rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-

TICK_DIVISOR=57; cycle numbers are zero-based
cycles=687969, instret=516032, difference=171937
Division wait histogram: {34: 30}
completed division waits: 1020
WFI waits: 170909
trap cycles: 8
other idle cycles: 0
Verified mtime = cycle0 // TICK_DIVISOR
Interrupts (cycle0, PC, cause:tval): [(85500, '80000268', '80000007:00000000'), (171000, '80000268', '80000007:00000000'), (256500, '80000268', '80000007:00000000'), (342000, '80000268', '80000007:00000000'), (427500, '80000268', '80000007:00000000'), (513000, '80000268', '80000007:00000000'), (598958, '800002e0', '80000007:00000000'), (684458, '800002e0', '80000007:00000000')]
WFI 1: first cycle0=513474, retirement cycle0=598956, waiting cycles=85482
pc=800002d8 inst=10500073 next=800002dc rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
WFI 2: first cycle0=599029, retirement cycle0=684456, waiting cycles=85427
pc=800002d8 inst=10500073 next=800002dc rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
```

## Recorded output: t3-q2-cosim57.log

```text
make: Entering directory '/home/lin/ca2026/ca2026-mycpu/3-csr-trap'
  PREDICT T3.Q2: notes/t3-q2.md at 5cc21ed961, pushed
  RUN      quicksort (+retire-log)
  RUN      sb (+retire-log)
  RUN      strings (+retire-log)
  RUN      muldiv (+retire-log)
  RUN      qrcode (+retire-log)
  RUN      dhrystone (+retire-log)
  RUN      duremark (+retire-log)
  RUN      ecall (+retire-log)
  RUN      perf (+retire-log)
  RUN      irqtrap (+retire-log)
  RUN      quiz-arith (+retire-log)
  RUN      quiz-sine (+retire-log)
  RUN      quiz-nn (+retire-log)
  RUN      quiz-enc (+retire-log)
[info] PASS quicksort: 25609 records in 26153 cycles (544 without a record) agree with the golden model, exit 0
[info] PASS sb: 10040 records in 14664 cycles (4624 without a record) agree with the golden model, exit 0
[info] PASS strings: 8573 records in 13605 cycles (5032 without a record) agree with the golden model, exit 0
[info] PASS muldiv: 92357 records in 176923 cycles (84566 without a record) agree with the golden model, exit 0
[info] PASS qrcode: 3215286 records in 3722192 cycles (506906 without a record) agree with the golden model, exit 0
[info] PASS dhrystone: 272951 records in 276147 cycles (3196 without a record) agree with the golden model, exit 0
[info] PASS duremark: 940863 records in 945691 cycles (4828 without a record) agree with the golden model, exit 0
[info] PASS ecall: 4753 records in 4889 cycles (136 without a record) agree with the golden model, exit 0
[info] PASS perf: 12846 records in 17028 cycles (4182 without a record) agree with the golden model, exit 0
[info] PASS irqtrap: 516040 records in 687969 cycles (171929 without a record) agree with the golden model, exit 0
[info] PASS quiz-arith: 4987130 records in 5267426 cycles (280296 without a record) agree with the golden model, exit 0
[info] PASS quiz-sine: 5308083 records in 5311211 cycles (3128 without a record) agree with the golden model, exit 0
[info] PASS quiz-nn: 4220418 records in 4228442 cycles (8024 without a record) agree with the golden model, exit 0
[info] PASS quiz-enc: 4422705 records in 4426445 cycles (3740 without a record) agree with the golden model, exit 0
  RUN      fibonacci (+retire-log)
  RUN      jit (+retire-log)
[info] PASS fibonacci: 2552643 records in 2552643 cycles (0 without a record) agree with the golden model, exit 0
[info] PASS jit: 795 records in 795 cycles (0 without a record) agree with the golden model, exit 42
make: Leaving directory '/home/lin/ca2026/ca2026-mycpu/3-csr-trap'
```
