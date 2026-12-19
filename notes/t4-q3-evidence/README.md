# T4.Q3 evidence package

Extract into notes/t4-q3-evidence, then copy t4-q3-results.md into
notes/t4-q3-results.md so its image links resolve.

The figures are extracted from actual uploaded VCDs. The script checks
records, loop timing, counter values and the per-cycle event partition.
It requires Python 3 and matplotlib. Original VCD inputs stay in build.

The English note explicitly records that the Q3 prediction was not
committed or pushed before the first measurements. Preserve this
chronology and the original logs when committing the results.
