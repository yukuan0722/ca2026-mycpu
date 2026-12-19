# T5.Q2 — Two RAM wait states

Student: Q36141210. Workload: **qrcode-table-Q**.
Forward, RV32IM + Zicsr, DIV_LATENCY=34, TICK_DIVISOR=1,
SYNC_READ=1, RAM_WAIT=2, no mutant.

The [original prediction](https://github.com/yukuan0722/ca2026-mycpu/blob/b7c8175/notes/t5-q2.md)
was committed and pushed as **b7c8175 before measurement**.
The run printed `PREDICT T5.Q2: notes/t5-q2.md at b7c817509c, pushed`.
That prediction remains unchanged; this file records the subsequent results.

## Prediction and measurement

The baseline trace counted 825502 retired instructions, 127552 RAM loads
and 44420 RAM stores. The RAM_WAIT=0 T5 baseline used 1513668 HPM cycles.

The data estimate was `hpm7 = 3 * (127552 + 44420) = 515916`.
The first-order instruction estimate was `hpm6 = 108706 + 2 * 825502 = 1759710`.
Retaining the other baseline events gave 3508616 cycles and CPI 4.250282.
This estimate explicitly assumed that the added waits were exposed.

| Field | T5 baseline, wait=0 | Prediction, wait=2 | Measured, wait=2 | Measured − predicted |
| --- | ---: | ---: | ---: | ---: |
| hpm_cycles | 1513668 | 3508616 | **3018943** | **−489673** |
| hpm_instret | 825502 | 825502 | 825502 | 0 |
| hpm1 | 133824 | 133824 | 133824 | 0 |
| hpm2 | 108706 | 108706 | 108706 | 0 |
| hpm3 | 0 | 0 | 0 | 0 |
| hpm4 | 56218 | 56218 | 56218 | 0 |
| hpm5 | 217412 | 217412 | 217412 | 0 |
| hpm6 | 108706 | 1759710 | **1270071** | **−489639** |
| hpm7 | 171972 | 515916 | **515916** | **0** |
| hpm8 | 34 | 34 | **0** | **−34** |
| HPM CPI | 1.833633 | 4.250282 | **3.657100** | −0.593182 |

These measurements come from the Q row of `build/t5-q2.csv`, also printed
in `build/t5-q2-run.log`. The HPM window differs from the program's nested
cycle/instret reads: those reported 3018913 cycles and 825486 instructions.
The complete four-level QR program reported 11793860 cycles and 3217141
instructions. Those whole-program counts are not the Q-region CPI.

## Why the prediction differs

The data prediction matches exactly: each of the 171972 RAM data accesses
contributes three waiting cycles, including stores waiting for B.
Compared with wait=0, hpm7 increases by `2 * 171972 = 343944`.

The instruction prediction overestimates hpm6 by 489639. Retired
instructions are not a count of exposed fetch stalls: fetches may run
ahead, wrong-path requests may be discarded, and instruction latency
can overlap divider, dependency and data waits. Adding two exposed
cycles per retired instruction therefore overcounts the measured event.
This is an explanation of the aggregate error, not a reconstruction of
every overlap from the short tail trace.

The complete error is accounted for by the event differences:

```text
3018943 - 3508616 = (1270071 - 1759710) + (0 - 34)
                  = -489639 - 34 = -489673.
```

Event 8 contributes 34 fewer cycles; the counter totals alone do not
identify which individual bubbles were absorbed or reclassified.
The lost-cycle partition also checks exactly:

```text
3018943 - 825502 = 2193441
133824 + 0 + 56218 + 217412 + 1270071 + 515916 + 0 = 2193441.
```

Event 2 counts taken transfers and is not added to that lost-cycle partition.
Relative to the wait=0 baseline, the extra 1505275 cycles are
`1161365` instruction-wait cycles plus `343944` data-wait cycles minus
`34` other cycles.

## Actual fetch and load waveforms

The VCD captures the **program tail after the benchmark regions** under
the same configuration. It validates transaction latency; it is not the
Q-region trace used to obtain the benchmark counters.

Cycle numbers below are zero-based harness cycles, independently checked
against `TOP.SimTop.simctrl.cycle`. Each plotted column is a clock-low
sample before its accepting edge. Handshakes require VALID and READY.
The VCD declares 1 ps units and advances two raw units per cycle; the
figures use cycle counts and make no physical clock-frequency claim.

| Transaction | AR cycle | RAM address | R cycle | RDATA | RRESP | R − AR |
| --- | ---: | --- | ---: | --- | --- | ---: |
| Instruction fetch | 11792825 | 0x80001e3c | 11792828 | 0x0007c783 | OKAY | **3** |
| Data load | 11792831 | 0x80002ffc | 11792834 | 0x33323130 | OKAY | **3** |

![Fetch with two added RAM wait states](t5-q2-evidence/t5-q2-fetch-waveform.png)

The fetched instruction is `lbu a5, 0(a5)`. At AR+1 the synchronous RAM
produces 0x0007c783 with `fresh=1` and wait counter 2. At AR+2 the saved
word holds it with counter 1. At AR+3 the counter is 0 and RVALID/RREADY
transfer the saved word. Directly using the one-cycle RAM output would
lose it before this delayed response; the saved word supplies RDATA.
The next AR is accepted in the same cycle as this R, demonstrating
one word per three cycles for this sequence of accepted requests.

![Load with two added RAM wait states](t5-q2-evidence/t5-q2-load-waveform.png)

For the load, RREADY stays high and RVALID arrives three cycles after AR.
The architectural byte address is **0x80002ffe**; the bus reads its aligned
word at **0x80002ffc**. Little-endian word 0x33323130 supplies byte 0x32
at offset 2. The instruction at PC 0x80001e3c retires at cycle 11792834,
writing **a5 = 0x32**, matching the observed response and byte selection.
Other instruction fetches can proceed through the RAM's independent
instruction port while this data read is outstanding.

All **381 complete reads** in the captured file have latency 3 and OKAY
responses: 312 instruction reads and 69 data reads. Of these, 300 instruction
reads and all 69 data reads complete before program end. Twelve instruction
reads complete during the harness's drain period; one final AR has no R
inside the captured file and is excluded from complete-transaction counts.

## Evidence and reproduction

The source VCD is `build/t5-q2-tail.vcd`, 1799185 bytes, SHA-256:
`ef6bb477d654a1f78e454387acfd5c172e052084edd1e9cb2224629e5a211b4d`.
Its stamp identifies HEAD `b7c817509c82+`, nonce `ac25e96745cf`,
and prediction `T5.Q2@b7c817509c`. The `+` records local modifications;
HEAD alone is not a complete snapshot of the simulated implementation.

The evidence directory contains the parser/plot script, exact signal paths,
per-cycle values, read transactions, counter comparison, summary and
PNG/SVG figures. Run from the repository root with Python 3 and matplotlib:

```bash
python3 notes/t5-q2-evidence/t5-q2-waveforms.py \
  --input build/t5-q2-tail.vcd \
  --output build/t5-q2-reproduced
```

The script checks the input digest, cycle origin, both master/checker aliases,
transaction latency, responses, load retirement and counter arithmetic.
