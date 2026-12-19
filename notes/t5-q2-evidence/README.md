# T5.Q2 waveform evidence

These figures and CSV files were extracted from the supplied
`t5-q2-tail.vcd`. The VCD remains in `build/` and is not duplicated here.
Its SHA-256 and the simulation stamp are recorded in `t5-q2-summary.json`.

- `t5-q2-results.md`: English result section; copy to `notes/` so its image links resolve.
- `t5-q2-waveforms.py`: standalone Python 3 parser and matplotlib plotter.
- `t5-q2-cycles.csv`: all 1094 clock-low samples; payload columns are raw integer values.
- `t5-q2-read-transactions.csv`: 381 complete reads; addresses/data are hexadecimal.
- `t5-q2-signal-paths.json`: exact hierarchical signal names.
- `t5-q2-summary.json`: provenance, cycle origin, transaction counts and selected examples.
- `t5-q2-comparison.csv`: benchmark baseline, prediction and measurement transcribed from the run output.
- `t5-q2-{fetch,load}-waveform.{png,svg}`: actual fetch/load signal excerpts.

VALID qualifies payloads; raw CSV payloads may contain stale values while
VALID is low. The figures mask irrelevant payloads with `--`. The wait
counter is only meaningful for an outstanding read. At the response cycle,
a new instruction AR can start another transaction.

The program tail validates latency under the measured memory configuration;
it does not provide the Q-region HPM event totals. Benchmark values came
from `build/t5-q2-run.log` / `build/t5-q2.csv` supplied separately.

Reproduce from the repository root (Python 3 and matplotlib required):

```bash
python3 notes/t5-q2-evidence/t5-q2-waveforms.py \
  --input build/t5-q2-tail.vcd --output build/t5-q2-reproduced
```

Text files use LF line endings. Declare `*-waveform.png` files binary in
the repository's `.gitattributes` before committing them.
