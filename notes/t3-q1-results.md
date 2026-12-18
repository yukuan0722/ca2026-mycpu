# T3.Q1 — Measurement results

Student ID: Q36141210

Prediction commit: f7fb8f9, pushed before measurement.

## Configuration

Program irqdiv, PERIOD=1009, TICK_DIVISOR=1,
DIV_LATENCY=34, RV32IM_Zicsr, normal model.

## Results and comparison

The checksum 759b1499 matches the expected value.
All 3000 checksum divisions retired successfully.

All six interrupts during computation interrupted DIVU at 0x8000024c.
The first canceled attempt lost 30 waiting cycles; the next five lost
34 each. Every restart after MRET required the full 34-cycle latency.

The first three timer deadlines and interrupt cycles were respectively
1064, 2112 and 3160. Each interrupt was accepted without delay.
Their complete records and restart times appear in the analysis below.

The trace contains no mtime writes. Actual mtime reads establish
mtime = cycle0. The deadline cycles are reconstructed from mtimecmp
writes, rather than assumed equal to the interrupt cycles.

Consecutive computation interrupts were 1048 cycles apart.
The handler schedules each deadline from a later mtime reading plus
1009 ticks, so the spacing also includes handler execution.

The last two interrupts followed timer deadlines by two cycles.
MIE was clear during WFI: WFI retired when awakened, the following
instruction enabled MIE, and the interrupt preceded the next instruction.

## Exact cycle accounting

| Category | Cycles |
| --- | ---: |
| Completed division waits: 3030 × 34 | 103020 |
| Canceled division waits: 30 + 5 × 34 | 200 |
| WFI waits | 1968 |
| Trap cycles | 8 |
| Other idle cycles | 0 |

142746 - 37550 = 103020 + 200 + 1968 + 8 = 105196.

There were 3000 completed checksum divisions and 30 completed division
or remainder operations elsewhere. No special one-cycle operation
was observed. The measured behavior agrees with the prediction.

## Original run output

```text
make: Entering directory '/home/lin/ca2026/ca2026-mycpu/3-csr-trap'
/home/lin/ca2026/ca2026-mycpu/build/t3/Vsim +elf=../build/t3-q1/sw/mycpu/rv32im_zicsr/irqdiv.elf +max-cycles=500000000 +stamp='id=Q36141210 email=linmusic2017@gmail.com head=f7fb8f961905+ nonce=ef7fa5c6a46f' +retire-log=../build/t3-q1-retire.log
checksum: 759b1499
ticks: 6
wfi: 2 more ticks, woken at least twice
mie: 00000000, mip.MTIP: 1, bad causes: 0
perf: 6 of 8 ticks landed in the checksum
cycles=142746 instret=37550
make: Leaving directory '/home/lin/ca2026/ca2026-mycpu/3-csr-trap'
```

## Complete trace analysis

```text
Cycle numbers below are zero-based.
Whole cycles: 142746
Whole instret: 37550
Trap records: 8
Checksum divisions retired: 3000
Completed division wait histogram: {34: 3030}

completed division waits: 103020
canceled division waits: 200
WFI waits: 1968
trap cycles: 8
other idle cycles: 0
Accounted cycles - instret: 105196
Actual cycles - instret: 105196

Calibrated mtime - cycle0: 0

Timer interrupt 1
  mtime reached mtimecmp: cycle0=1064
  interrupt record: cycle0=1064, delay=0
  mtime at interrupt=1064, mtimecmp=1064
  interrupted PC=8000024c: divu	a4,a4,a3
  pc=8000024c inst=00000000 next=80000044 rd=0 val=00000000 mem=- csr=- trap=80000007:00000000 halt=0 mip=00000080
  canceled request cycle0=1034
  lost division waiting cycles=30
  mret cycle0=1132
  restarted division: request cycle0=1133, response cycle0=1167, waiting cycles=34

Timer interrupt 2
  mtime reached mtimecmp: cycle0=2112
  interrupt record: cycle0=2112, delay=0
  mtime at interrupt=2112, mtimecmp=2112
  interrupted PC=8000024c: divu	a4,a4,a3
  pc=8000024c inst=00000000 next=80000044 rd=0 val=00000000 mem=- csr=- trap=80000007:00000000 halt=0 mip=00000080
  canceled request cycle0=2078
  lost division waiting cycles=34
  mret cycle0=2180
  restarted division: request cycle0=2181, response cycle0=2215, waiting cycles=34

Timer interrupt 3
  mtime reached mtimecmp: cycle0=3160
  interrupt record: cycle0=3160, delay=0
  mtime at interrupt=3160, mtimecmp=3160
  interrupted PC=8000024c: divu	a4,a4,a3
  pc=8000024c inst=00000000 next=80000044 rd=0 val=00000000 mem=- csr=- trap=80000007:00000000 halt=0 mip=00000080
  canceled request cycle0=3126
  lost division waiting cycles=34
  mret cycle0=3228
  restarted division: request cycle0=3229, response cycle0=3263, waiting cycles=34

Timer interrupt 4
  mtime reached mtimecmp: cycle0=4208
  interrupt record: cycle0=4208, delay=0
  mtime at interrupt=4208, mtimecmp=4208
  interrupted PC=8000024c: divu	a4,a4,a3
  pc=8000024c inst=00000000 next=80000044 rd=0 val=00000000 mem=- csr=- trap=80000007:00000000 halt=0 mip=00000080
  canceled request cycle0=4174
  lost division waiting cycles=34
  mret cycle0=4276
  restarted division: request cycle0=4277, response cycle0=4311, waiting cycles=34

Timer interrupt 5
  mtime reached mtimecmp: cycle0=5256
  interrupt record: cycle0=5256, delay=0
  mtime at interrupt=5256, mtimecmp=5256
  interrupted PC=8000024c: divu	a4,a4,a3
  pc=8000024c inst=00000000 next=80000044 rd=0 val=00000000 mem=- csr=- trap=80000007:00000000 halt=0 mip=00000080
  canceled request cycle0=5222
  lost division waiting cycles=34
  mret cycle0=5324
  restarted division: request cycle0=5325, response cycle0=5359, waiting cycles=34

Timer interrupt 6
  mtime reached mtimecmp: cycle0=6304
  interrupt record: cycle0=6304, delay=0
  mtime at interrupt=6304, mtimecmp=6304
  interrupted PC=8000024c: divu	a4,a4,a3
  pc=8000024c inst=00000000 next=80000044 rd=0 val=00000000 mem=- csr=- trap=80000007:00000000 halt=0 mip=00000080
  canceled request cycle0=6270
  lost division waiting cycles=34
  mret cycle0=6363
  restarted division: request cycle0=6364, response cycle0=6398, waiting cycles=34

Timer interrupt 7
  mtime reached mtimecmp: cycle0=138187
  interrupt record: cycle0=138189, delay=2
  mtime at interrupt=138189, mtimecmp=138187
  interrupted PC=800002e8: csrc	mstatus,a3
  pc=800002e8 inst=00000000 next=80000044 rd=0 val=00000000 mem=- csr=- trap=80000007:00000000 halt=0 mip=00000080

Timer interrupt 8
  mtime reached mtimecmp: cycle0=139234
  interrupt record: cycle0=139236, delay=2
  mtime at interrupt=139236, mtimecmp=139234
  interrupted PC=800002e8: csrc	mstatus,a3
  pc=800002e8 inst=00000000 next=80000044 rd=0 val=00000000 mem=- csr=- trap=80000007:00000000 halt=0 mip=00000080
```
