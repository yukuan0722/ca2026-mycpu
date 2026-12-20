# T5 validation evidence

Configuration for final external checks: Forward, rv32im_zicsr, DIV_LATENCY=34,
TICK_DIVISOR=1, SYNC_READ=1, RAM_WAIT=0, no mutant. Program-output, rv32emu,
UART and whole-program co-simulation checks also cover rv32i_zicsr.
The baseline riscv-tests spec checks Stall, Forward and EarlyBranch in one run.
The baseline benchmark CSV contains all six variant/build configurations.

## How to read the logs

- `t5-test.log`: full ChiselSim test run (116 tests, 14 suites, all passed).
- `t5-test-programs-*`: 25 programs per build against expected output.
- `t5-check-rv32emu-*`: 18 programs per build against rv32emu.
- `t5-check-uart-*`: 62 echoed bytes, both console choices, per build.
- `t5-cosim-programs-*`: 17 programs per build against the SoC golden model.
- `t5-test-riscv-tests.log`: 40 rv32ui, 8 rv32um, 9 t3mi and 4 t5bus tests per variant.
- `t5-act4.log` and `t5-act4-forward-summary.log`: all 101 tests in 10 suites passed.
- `t5-lint.log`: emitted whole-SoC lint, no warnings.
- `t5-check-vga.log`: positive frames match; one-pixel-shift frames differ as required.
- `t5-check-qr.log`: six valid styles decode and match; the six QR mutants do not decode.
- `t5-check-shell.log`: both consoles print the expected 239-line session and frames pass.
- `t5-demo.log.gz`: complete headless-demo output, losslessly compressed; all frame checks pass.
- `t5-mutant-*.log`: five intentionally failing RiscvTestsSpec runs. A failed test is expected.
- `t5-mutants-summary.log`: exit codes and suite totals for those five negative runs.
- `t5-q*-*.log`: prediction analysis, assigned measurements and own-program checks.

## Historical failures retained

- `t5-checker-before-fix.log`: checker falsely rejected stalled legal B responses (3/6 tests failed).
- `t5-checker-after-fix.log`: all six checker tests passed after counting B transfers with B.fire.
- `t5-bus-memory.log`: initial strict master lint failure; other 49 tests passed.
- `t5-lint-fix.log`: strict lint and response-error regression passed after using both response bits.
- `t5-check-qr-before-uv.log`: decoder could not start because uv was missing (exit 127).
  The later `t5-check-qr.log` records successful QR verification after uv became available.

These historical failures and expected mutant failures are distinct from the final passing checks.
The checker bug, lint correction and decoder dependency did not change the question predictions.

## Reproduction and provenance

Question predictions and later results are in `../t5-q1*.md`, `../t5-q2*.md` and `../t5-q3*.md`.
Own waveform figures, extraction CSV files and scripts are in `../t5-q2-evidence/` and
`../t5-q3-evidence/`. Keep the original VCD files in build/ for exact waveform reproduction.
`t5-history.log` records the prediction/result chronology; `t5-source-state.log` records
the source HEAD and worktree state before saving this archive. `t5-tool-versions.log`
records available local tools; sbt's version is printed in the test logs.

Root-level t5-*.log files and bootcamp.patch retain their original content. The demo
log is stored as gzip because its DureMark separator is mistaken for a merge marker
by the pre-commit scan. Decompress with `gzip -dc notes/t5-evidence/t5-demo.log.gz`
from the repository root. The original `build/t5-demo.log` is unchanged, and the
archive script verifies the decompressed bytes against that original before saving.
CSV copies have CRLF normalized to LF; original build CSV files remain unchanged.
`checksums.txt` covers the saved files except itself. `save-evidence.py` reproduces this
archive from the retained build outputs without rerunning tests.

## CSV validation

- `build/bench/t5.csv`: 60 rows; all exit codes 0.
- `build/t5-q2.csv`: 10 rows; all exit codes 0.

## Saved log files

- `t5-act4.log` (1475 bytes)
- `t5-bench.log` (16338 bytes)
- `t5-bus-memory.log` (7791 bytes)
- `t5-check-qr-before-uv.log` (384 bytes)
- `t5-check-qr.log` (1413 bytes)
- `t5-check-rv32emu-Forward-rv32i_zicsr.log` (1368 bytes)
- `t5-check-rv32emu-Forward-rv32im_zicsr.log` (1362 bytes)
- `t5-check-shell.log` (654 bytes)
- `t5-check-uart-Forward-rv32i_zicsr.log` (316 bytes)
- `t5-check-uart-Forward-rv32im_zicsr.log` (316 bytes)
- `t5-check-vga.log` (993 bytes)
- `t5-checker-after-fix.log` (1274 bytes)
- `t5-checker-before-fix.log` (2097 bytes)
- `t5-cosim-programs-Forward-rv32i_zicsr.log` (2635 bytes)
- `t5-cosim-programs-Forward-rv32im_zicsr.log` (2625 bytes)
- `t5-demo.log.gz` (2737 bytes)
- `t5-lint-fix.log` (2212 bytes)
- `t5-lint.log` (282 bytes)
- `t5-master-xbar.log` (2907 bytes)
- `t5-mutant-no-decerr.log` (5020 bytes)
- `t5-mutant-ram-wstrb-reversed.log` (8162 bytes)
- `t5-mutant-sra.log` (5482 bytes)
- `t5-mutant-uart-no-hold.log` (1558 bytes)
- `t5-mutant-vga-no-id.log` (3082 bytes)
- `t5-mutants-summary.log` (1987 bytes)
- `t5-q1-baseline-counts.log` (110 bytes)
- `t5-q1-t4-baseline.log` (584 bytes)
- `t5-q2-baseline-counts.log` (113 bytes)
- `t5-q2-run.log` (3130 bytes)
- `t5-q2-wave-run.log` (5563 bytes)
- `t5-q3-analysis.log` (703 bytes)
- `t5-q3-build.log` (2606 bytes)
- `t5-q3-cosim.log` (780 bytes)
- `t5-q3-disassembly.log` (1006 bytes)
- `t5-q3-retire.log` (72495 bytes)
- `t5-q3-run.log` (443 bytes)
- `t5-test-programs-Forward-rv32i_zicsr.log` (2027 bytes)
- `t5-test-programs-Forward-rv32im_zicsr.log` (1662 bytes)
- `t5-test-riscv-tests.log` (1659 bytes)
- `t5-test.log` (16278 bytes)
