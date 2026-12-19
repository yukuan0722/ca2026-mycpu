# T4 validation evidence

Student ID: Q36141210

Implementation commits:
- 4ad7213: delayed memory response fixes.
- 5a082f5: three pipeline variants.

Logs and benchmark data are copied byte for byte from build.
Original failures remain alongside successful follow-up checks.
The validation runs preceded the implementation commits and used
the working-tree implementation.

Question results and waveform evidence are in the adjacent
t4-q1-results.md, t4-q2-results.md and t4-q3-results.md files.
Q3's results explicitly record the missing pre-measurement push.

## Files

- bootcamp.patch: 6305 bytes
- t4-act4-EarlyBranch.log: 1513 bytes
- t4-act4-Forward.log: 1485 bytes
- t4-act4-Stall.log: 1471 bytes
- t4-act4-earlybranch-summary.log: 11509 bytes
- t4-act4-forward-summary.log: 11509 bytes
- t4-act4-stall-summary.log: 11509 bytes
- t4-bench.log: 15010 bytes
- t4-core-before-fix.log: 8408 bytes
- t4-core.log: 8408 bytes
- t4-cosim-EarlyBranch-rv32i_zicsr.log: 2483 bytes
- t4-cosim-EarlyBranch-rv32im_zicsr.log: 2478 bytes
- t4-cosim-Forward-rv32i_zicsr.log: 2489 bytes
- t4-cosim-Forward-rv32im_zicsr.log: 2482 bytes
- t4-cosim-Stall-rv32i_zicsr.log: 2495 bytes
- t4-cosim-Stall-rv32im_zicsr.log: 2487 bytes
- t4-data-wait-fix.log: 1708 bytes
- t4-hazard.log: 1205 bytes
- t4-latency-after.log: 6543 bytes
- t4-lint-EarlyBranch.log: 300 bytes
- t4-lint-Forward.log: 292 bytes
- t4-lint-Stall.log: 288 bytes
- t4-mutant-EarlyBranch-mtip-bit5.log: 2983 bytes
- t4-mutant-EarlyBranch-no-forward-mem.log: 2280 bytes
- t4-mutant-EarlyBranch-sra.log: 5463 bytes
- t4-mutant-Forward-mtip-bit5.log: 2979 bytes
- t4-mutant-Forward-no-flush.log: 90372 bytes
- t4-mutant-Forward-no-forward-mem.log: 66690 bytes
- t4-mutant-Forward-sra.log: 5459 bytes
- t4-mutant-Stall-mtip-bit5.log: 2977 bytes
- t4-mutant-Stall-no-flush.log: 89920 bytes
- t4-mutant-Stall-sra.log: 5457 bytes
- t4-mutants-summary.log: 8966 bytes
- t4-programs-EarlyBranch-rv32i_zicsr.log: 1873 bytes
- t4-programs-EarlyBranch-rv32im_zicsr.log: 1558 bytes
- t4-programs-Forward-rv32i_zicsr.log: 1863 bytes
- t4-programs-Forward-rv32im_zicsr.log: 1559 bytes
- t4-programs-Stall-rv32i_zicsr.log: 1862 bytes
- t4-programs-Stall-rv32im_zicsr.log: 1561 bytes
- t4-q1-baseline-counts.log: 146 bytes
- t4-q1-baseline.log: 287 bytes
- t4-q1-lint.log: 304 bytes
- t4-q1-run.log: 3133 bytes
- t4-q2-EarlyBranch.log: 482 bytes
- t4-q2-Forward.log: 470 bytes
- t4-q2-Stall.log: 464 bytes
- t4-q2-analysis.log: 2677 bytes
- t4-q2-build.log: 2622 bytes
- t4-q2-commit.log: 2684 bytes
- t4-q2-cosim.log: 1234 bytes
- t4-q2-disassembly.log: 976 bytes
- t4-q3-EarlyBranch.log: 479 bytes
- t4-q3-Forward.log: 467 bytes
- t4-q3-Stall.log: 461 bytes
- t4-q3-analysis.log: 2000 bytes
- t4-q3-build.log: 2598 bytes
- t4-q3-cosim.log: 1216 bytes
- t4-q3-disassembly.log: 833 bytes
- t4-quiz-EarlyBranch.log: 2880 bytes
- t4-quiz-Forward.log: 2876 bytes
- t4-quiz-Stall.log: 2957 bytes
- t4-rv32emu-uart-EarlyBranch-rv32i_zicsr.log: 1501 bytes
- t4-rv32emu-uart-EarlyBranch-rv32im_zicsr.log: 1499 bytes
- t4-rv32emu-uart-Forward-rv32i_zicsr.log: 1503 bytes
- t4-rv32emu-uart-Forward-rv32im_zicsr.log: 1500 bytes
- t4-rv32emu-uart-Stall-rv32i_zicsr.log: 1505 bytes
- t4-rv32emu-uart-Stall-rv32im_zicsr.log: 1501 bytes
- t4-stage.log: 2038 bytes
- t4-staged-check.log: 807439 bytes
- t4-test-riscv-tests-EarlyBranch.log: 1519 bytes
- t4-test-riscv-tests-Forward.log: 1519 bytes
- t4-test-riscv-tests-Stall.log: 1519 bytes
- t4-test.log: 17034 bytes
- t4.csv: 8555 bytes
- t4-q1.csv: 1730 bytes
