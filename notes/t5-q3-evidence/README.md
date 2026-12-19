# T5.Q3 evidence

Derived from the original `build/t5-q3.vcd` supplied after the prediction
commit 4f24d30. Keep that file; it is not duplicated in this directory.

- `t5-q3-results.md`: English results; copy to `notes/` for its image links.
- `t5-q3-waveforms.py`: standalone Python 3 + matplotlib reproduction script.
- `t5-q3-cycles.csv`: 1543 clock-low samples, with raw integer signal values.
- `t5-q3-kernel-writes.csv`: 256 kernel writes; address/data/PC columns are hexadecimal.
- `t5-q3-device-handshake.csv`: first device-store cycles 381..384, including both interface sides.
- `t5-q3-signal-paths.json`: exact signal paths and aliases observed in the VCD.
- `t5-q3-summary.json`: provenance, measurement boundaries, checked timing and event totals.
- `t5-q3-{ram,vga}-waveform.{png,svg}`: actual RAM and device timing plots.

There are 128 stores per kernel, four batches of 32. Their store PCs exclude
runtime initialization and console writes. The same RAM word also receives
one zero-initialization write before the RAM kernel; it is excluded by PC.
Raw payload fields require VALID; an idle READY is not a transfer.

The original prediction's C+2 READY values match the slave, not the
data-master pins. The results explain this correction without changing
the original prediction. A timestamped request pulse is counted even when
the stored color is unchanged, so repeated equal colors are not mistaken
for missing writes.

Reproduce from the repository root with Python 3 and matplotlib:

```bash
python3 notes/t5-q3-evidence/t5-q3-waveforms.py \
  --input build/t5-q3.vcd --output build/t5-q3-reproduced
```

The script checks the exact original input digest, clocks, master/checker
aliases, retirement counts, both kernels, all device request pulses,
response timing, classifier-event sums and the idle-READY correction.
The SoC golden-model PASS was provided separately in `build/t5-q3-cosim.log`;
this parser does not replace the ISA golden checker.

Text uses LF line endings. Declare the PNG plots binary in `.gitattributes`.
