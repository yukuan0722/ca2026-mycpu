# T5.Q3 — RAM and VGA palette stores

Student ID: Q36141210. Assigned device: **a VGA palette entry**.
Forward, RV32IM + Zicsr, DIV_LATENCY=34, TICK_DIVISOR=1,
SYNC_READ=1, **RAM_WAIT=0**, no mutant, PUTC console.

The [prediction and program](https://github.com/yukuan0722/ca2026-mycpu/tree/4f24d30)
were committed and pushed as **4f24d30 before the first simulation**.
The [original prediction](https://github.com/yukuan0722/ca2026-mycpu/blob/4f24d30/notes/t5-q3.md)
remains unchanged. Store timing matches it; an idle-READY prediction
requires the correction explained below.

## Program and measurement

`palstore` runs the same assembly pattern twice: four batches of 32
consecutive `sw` instructions, followed by `addi` and `bnez` loop control.
The targets are RAM word **0x80001e58** and VGA **PALETTE[0], 0x20000040**.
Each receives 128 kernel stores of **0x00123456**, with WSTRB=0xf.
Readback of both words succeeds; the program prints `check: PASS`.

| Measurement | RAM prediction | RAM measured | Palette prediction | Palette measured |
| --- | ---: | ---: | ---: | ---: |
| AW/W-to-B latency | 1 cycle | **1** | 2 cycles | **2** |
| Adjacent stores within a batch | 2 cycles/store | **2** | 3 cycles/store | **3** |
| First-to-last span, each 32-store batch | 62 cycles | **62, 62, 62, 62** | 93 cycles | **93, 93, 93, 93** |
| Sum of 124 adjacent-store intervals | 248 cycles | **248** | 372 cycles | **372** |

Four batches have `4 * 31 = 124` adjacent-store intervals. The spacing
histograms are `{2: 124}` for RAM and `{3: 124}` for the palette. Dividing
the spacing sums by 124 gives the predicted 2 and 3 cycles/store exactly.
The three last-store-to-next-batch-first-store gaps are 7 cycles for RAM
and 8 for the palette; they include loop control and the next store's wait.

The labeled store ranges are RAM **0x8000005c..0x800000d8** and palette
**0x8000010c..0x80000188**. Filtering by these instruction PCs excludes
startup's zero-initialization write to the same RAM word.

## Whole-loop cost and measurement boundaries

The retire-log analyzer reports intervals **(first store retirement, after-label
retirement]**: RAM `88 -> 360 = 272` cycles and palette `383 -> 782 = 399`.
Each contains 136 retired instructions and excludes the first store itself.
These values must not be divided by 128 as complete loop costs.

The waveform also identifies each first AW/W request, allowing an inclusive
window from its MEM request cycle through the after-label retirement:

| Inclusive window | RAM | Palette |
| --- | ---: | ---: |
| First AW/W cycle .. after-label retirement | 87..360 | 381..782 |
| Cycles, end − start + 1 | **274** | **402** |
| Retired instructions | 137 | 137 |
| Stores | 128 | 128 |
| Cycles/store including control and final NOP | **2.140625** | **3.140625** |

Both windows contain 128 stores, eight loop-control instructions and the
final NOP. Summing actual classifier output pulses over these windows
gives the following events; these are waveform sums, not new CSR readings:

| Event | RAM | Palette |
| --- | ---: | ---: |
| 2: taken transfers (not a lost-cycle event) | 3 | 3 |
| 5: flush bubbles | 6 | 6 |
| 6: instruction wait | 3 | 3 |
| 7: data wait | **128** | **256** |
| 1, 3, 4, 8 | 0 | 0 |

The partitions check: `274 - 137 = 6 + 3 + 128` and
`402 - 137 = 6 + 3 + 256`. Equivalently, complete loop costs are
`128 * 2 + 18 = 274` and `128 * 3 + 18 = 402`.
The extra **128 cycles** are exactly one extra data-wait cycle per
palette store. The common 18 cycles include eight control instructions,
nine lost redirect cycles and the final NOP.

## Why the device costs one extra cycle

The crossbar decodes and routes these requests without adding a pipeline
stage. Instruction fetch uses the RAM's independent instruction port;
it does not arbitrate with RAM data stores or the separate VGA slave.

For RAM, AW and W transfer in cycle **87**, B transfers with OKAY in
**88**, and that store retires in 88. The next store issues in **89**.
Thus the response latency is one cycle and steady spacing is two.

![RAM stores on the data master](t5-q3-evidence/t5-q3-ram-waveform.png)

For the palette, `MemPortSlave` buffers AW/W at **381**. The registered
device request reaches the VGA at **382**, where the VGA takes and answers
it immediately. The shell registers that answer, so B and retirement
occur at **383**; the next store issues at **384**. The palette register's
new value is visible in the clock-low sample of cycle 383, after the
update edge of cycle 382. The shell's response latency is two cycles;
the core's steady store spacing is three.

![Palette stores, master pins and device-side requests](t5-q3-evidence/t5-q3-vga-waveform.png)

## Actual VALID and READY for one palette store

Cycle numbers are zero-based harness cycles, checked against SimCtrl's
cycle signal. Each figure column is a clock-low sample before the accepting
edge. D denotes the data-master interface; VGA denotes the slave interface
after the crossbar. A transfer requires both VALID and READY.

| Cycle | D AWVALID | D AWREADY | D WVALID | D WREADY | D BVALID | D BREADY | VGA AWREADY | VGA WREADY |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 381, AW/W | 1 | 1 | 1 | 1 | 0 | 1 | 1 | 1 |
| 382, device update | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| 383, B/retirement | 0 | **0** | 0 | **0** | 1 | 1 | **1** | **1** |
| 384, next AW/W | 1 | 1 | 1 | 1 | 0 | 1 | 1 | 1 |

On the data master throughout these four cycles, ARVALID=0, RVALID=0
and RREADY=1. ARREADY=0 in all four samples. There is no data-side read
transfer. Independent instruction AR/R traffic may continue.

| Cycle | Device req.valid | Device req.ready | Device resp.valid |
| --- | ---: | ---: | ---: |
| 381 | 0 | 1 | 0 |
| 382 | **1** | **1** | **1** |
| 383 | 0 | 1 | 0 |
| 384 | 0 | 1 | 0 |

At the write handshakes, AWADDR=0x20000040, WDATA=0x00123456 and WSTRB=0xf.
BRESP is OKAY when BVALID is high. The trace contains exactly **128
device request handshakes for these 128 palette stores**, each one cycle
after AW/W. The shell shows no duplicate request while waiting to return B.

**Correction to the original prediction:** it listed AWREADY/WREADY=1 at
C+2 without distinguishing the slave from the data master. That is true
of the slave pins but false of the master pins in this run. At cycle 383,
the now-free VGA write arbiter selects its idle low/I path (`w_low=1`)
because D has no new AWVALID. Its ready signal is therefore not routed to
D. Also, the data decoder's `w_known=0` gates D WREADY without a new AW.
Both D VALID signals are 0 then, so this idle-READY difference changes
no transfer, response latency or store-spacing prediction.

## Validation and reproduction

The program completes with **1509 cycles, 683 retire records, exit 0**.
The SoC golden checker, including boot ROM and VGA palette behavior,
reports **PASS** for 683 records in 1509 cycles, including 826 cycles
without a record, exit 0. This checks architectural behavior; the timing
and event assertions above independently check this pipeline's spacing.

The original collection commands, already completed from the repository root, were:

```bash
make -C 5-soc sim VARIANT=Forward ARCH=rv32im_zicsr \
  DIV_LATENCY=34 TICK_DIVISOR=1 SYNC_READ=1 RAM_WAIT=0 MUTANT= \
  ELF=../build/t5-q3/sw/mycpu/rv32im_zicsr/palstore.elf \
  SIM_ARGS="+retire-log=../build/t5-q3-retire.log +trace=../build/t5-q3.fst"
python3 notes/t5-q3-analyze.py
fst2vcd -f build/t5-q3.fst -o build/t5-q3.vcd
```

To reproduce extraction from the preserved original VCD:

```bash
python3 notes/t5-q3-evidence/t5-q3-waveforms.py \
  --input build/t5-q3.vcd --output build/t5-q3-reproduced
```

Python 3 and matplotlib reproduce the figures and CSV files. The figure
script checks the exact original VCD digest; a fresh simulation has a new
stamp and digest, so retain the original VCD for exact reproduction.
The golden check used `soc/Test/runMain mycpu.soc.RetireLogCheck --tick=1
--stalls --boot=<root>/build/sw/boot/boot.bin <elf> <retire-log>`.

The original VCD is **3716887 bytes**, SHA-256:
`6da82c98b572bf346a1b5dceff29f2e65271ac2b69c668aeaf164006261c3f00`.
Its stamp is HEAD **4f24d3045a8a+**, nonce **9c53eaee6858**.
The `+` records local modifications; HEAD alone does not identify all
simulated source. The file contains 1509 program cycles and 34 drain cycles;
kernel windows exclude the latter. Raw VCD timestamps advance two units
per cycle; no physical frequency is inferred from its 1 ps declaration.
