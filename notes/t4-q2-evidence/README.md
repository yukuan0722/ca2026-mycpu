# T4.Q2 waveform evidence

This package contains figures extracted from the three original VCDs,
per-cycle CSVs, signal mappings, source hashes, a Python reproduction
script and an English results note. No simulation rerun is required.

Unzip this package to `notes/t4-q2-evidence` in the repository. Copy
`t4-q2-results.md` one directory up to `notes/t4-q2-results.md` so its
relative image links resolve. The original prediction stays unchanged.

```bash
python3 -m zipfile -e build/t4-q2-waveforms.zip notes/t4-q2-evidence
cp notes/t4-q2-evidence/t4-q2-results.md notes/t4-q2-results.md
git diff --check
```

Review the English note and figures before committing them. Preserve
the original run, analysis and golden-model logs when archiving evidence.
The ZIP contains no credentials, signed transfer URLs or helper receipts.

For reproduction, install matplotlib if needed, then run from repo root:

```bash
python3 notes/t4-q2-evidence/t4-q2-waveforms.py \
  --input build --output notes/t4-q2-evidence
```

The three original VCDs must be in build. The parser excludes 34 drain
cycles after the first exit signal. CSV values for PC and data are hex;
cycle numbers, booleans, register numbers and timestamps are decimal.
