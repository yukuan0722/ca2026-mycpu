# T3 validation evidence

Hardware implementation commit: 5ace63146bed.

These files preserve actual test and measurement output.
The original full test run had 140 passing tests and one leaf lint failure.
The follow-up tests passed after the unused-signal issue was corrected.
Mutant failures are expected evidence that the tests detect injected bugs.
The Q3 relative-path comparison failed before checking either program;
t3-q3-cosim-fixed.log records both successful comparisons.
Full retire logs remain in build; analysis and results are in notes.
